"""Smart Heating Control: heating schedules by presence, zones, windows and weather."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import (
    config_validation as cv,
)
from homeassistant.helpers import (
    device_registry as dr,
)
from homeassistant.helpers import (
    entity_registry as er,
)
from homeassistant.helpers.storage import Store
from homeassistant.helpers.typing import ConfigType

from .const import (
    CONF_BOILER_ENTITY,
    CONF_CIRCUIT,
    CONF_CIRCUITS,
    CONF_PROFILE_DAYS,
    CONF_SCHEDULE,
    CONF_SCHEDULE_SOURCE,
    CONF_SECONDARY_SOURCE,
    DEFAULT_SCHEDULE,
    DISPLAY_KEYS,
    DOMAIN,
    SCHEDULE_INTERNAL,
    STORAGE_VERSION,
    SUBENTRY_ROOM,
)
from .frontend import (
    async_register_card,
    async_register_panel,
    async_remove_lovelace_resource,
    async_remove_panel,
)
from .house import House
from .scenarios import check as check_scenarios
from .scenarios import remove_issues as remove_scenario_issues
from .services import async_setup_services
from .setup_checks import check as check_setup
from .setup_checks import remove_issues as remove_setup_issues
from .websocket import async_setup_websocket

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.DATETIME,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type AdvancedClimateConfigEntry = ConfigEntry[House]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the integration (services and the Lovelace card)."""
    async_setup_services(hass)
    async_setup_websocket(hass)
    await async_register_card(hass)
    return True


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Bring a house of an older version up to date."""
    if entry.version > 1:
        return False  # saved by a newer version
    if entry.minor_version < 2:
        # Before 2.6.5 the circuit relays worked only with a heat source: those
        # kept after the heat source was removed did nothing. Now they would be
        # switched (zone valves without a heat source), so they are cleared.
        options = dict(entry.options)
        if not options.get(CONF_BOILER_ENTITY) and options.get(CONF_CIRCUITS):
            options.pop(CONF_CIRCUITS)
            for subentry in list(entry.subentries.values()):
                if subentry.subentry_type == SUBENTRY_ROOM and CONF_CIRCUIT in subentry.data:
                    data = {k: v for k, v in subentry.data.items() if k != CONF_CIRCUIT}
                    hass.config_entries.async_update_subentry(entry, subentry, data=data)
            _LOGGER.info(
                "%s: circuit relays left from a removed heat source were cleared", entry.title
            )
        hass.config_entries.async_update_entry(entry, options=options, minor_version=2)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: AdvancedClimateConfigEntry) -> bool:
    """Set up a house from a config entry."""
    # A whole-house zone named like the house gets its own name, so the house
    # and the zone are not two devices with the same name.
    for subentry in list(entry.subentries.values()):
        if subentry.unique_id == "whole_house" and subentry.title == entry.title:
            hass.config_entries.async_update_subentry(entry, subentry, title="Whole house")
    await async_register_panel(hass)
    house = House(hass, entry)
    await house.async_setup()
    entry.runtime_data = house
    # The house device exists before the rooms, which are linked to it.
    house.device_id = (
        dr.async_get(hass)
        .async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Smart Heating Control",
            model="House",
            entry_type=dr.DeviceEntryType.SERVICE,
        )
        .id
    )
    house.config_snapshot = _snapshot(entry)
    try:
        _remove_old_entities(hass, entry)
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    except Exception:
        # The house listens to its entities already: stop it, then fail.
        await house.async_unload()
        raise
    check_scenarios(house)
    check_setup(house)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


def _remove_old_entities(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Remove entities of earlier versions.

    The profile select of the rooms (2.2), the two reset buttons of the
    learning (2.6: one *Reset learning* button now); and the schedule profile
    select of a room that now follows a schedule helper (no profiles of its own);
    the heat source select of a house without a secondary heat source.
    """
    registry = er.async_get(hass)
    rooms = {sid for sid, sub in entry.subentries.items() if sub.subentry_type == SUBENTRY_ROOM}
    old = {("select", f"{rid}_{key}") for rid in rooms for key in ("profile",)} | {
        ("button", f"{rid}_{key}")
        for rid in rooms
        for key in ("reset_heating_learning", "reset_cooling_learning")
    }
    old |= {
        ("select", f"{sid}_schedule_profile")
        for sid, sub in entry.subentries.items()
        if sub.subentry_type == SUBENTRY_ROOM
        and sub.data.get(CONF_SCHEDULE_SOURCE, SCHEDULE_INTERNAL) != SCHEDULE_INTERNAL
    }
    opts = {**entry.data, **entry.options}
    if not (opts.get(CONF_BOILER_ENTITY) and opts.get(CONF_SECONDARY_SOURCE)):
        old.add(("select", f"{entry.entry_id}_heat_source"))
    for item in er.async_entries_for_config_entry(registry, entry.entry_id):
        if (item.domain, item.unique_id) in old:
            registry.async_remove(item.entity_id)


_SCHEDULE_KEYS = (CONF_SCHEDULE, CONF_PROFILE_DAYS)


def _snapshot(entry: ConfigEntry) -> tuple:
    """Settings of the house and rooms, without the schedules (nor the scenarios)."""
    rooms = {
        sid: (
            sub.title,
            sub.unique_id,
            {k: v for k, v in sub.data.items() if k not in _SCHEDULE_KEYS},
        )
        for sid, sub in entry.subentries.items()
        if sub.subentry_type == SUBENTRY_ROOM
    }
    # What the panel and the card show applies in place, without a reload.
    options = {k: v for k, v in entry.options.items() if k not in DISPLAY_KEYS}
    return (options, entry.title, rooms)


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload when options or rooms change; schedules and scenarios apply in place.

    Saving a schedule (e.g. from the card) or a scenario does not reload the
    integration, so the entities do not become unavailable for a moment.
    """
    house = getattr(entry, "runtime_data", None)
    if house is not None and _snapshot(entry) == getattr(house, "config_snapshot", None):
        for sid, sub in entry.subentries.items():
            room = house.rooms.get(sid)
            if room is not None and any(
                sub.data.get(key) != room.config.get(key) for key in _SCHEDULE_KEYS
            ):
                room.apply_schedule(
                    sub.data.get(CONF_SCHEDULE) or DEFAULT_SCHEDULE,
                    sub.data.get(CONF_PROFILE_DAYS),
                )
        for key in DISPLAY_KEYS:
            if key in entry.options:
                house.options[key] = entry.options[key]
        check_scenarios(house)
        check_setup(house)
        house.async_save()
        house.async_request_evaluate(0)
        return
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: AdvancedClimateConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_unload()
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Remove the Repairs issues and the saved state of the house; the panel and the
    dashboard resource with the last house."""
    remove_scenario_issues(hass, entry.entry_id)
    remove_setup_issues(hass, entry.entry_id)
    # What the house saved (learning, manual changes, history): gone with it.
    await Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}").async_remove()
    if hass.config_entries.async_entries(DOMAIN):
        return
    async_remove_panel(hass)
    await async_remove_lovelace_resource(hass)
