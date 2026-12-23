"""A new room starts with the Temperature command; a saved room keeps its own.

The presets of some thermostats are of the whole home (Tado), so Preset is not
what a new room is offered first.
"""

from __future__ import annotations

from homeassistant.config_entries import SOURCE_RECONFIGURE, SOURCE_USER
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.advanced_climate.const import DOMAIN, SUBENTRY_ROOM


def _offered(result) -> str:
    return next(k for k in result["data_schema"].schema if k == "command_mode").default()


def _room(**data) -> dict:
    return {
        "data": {"source": "climate", "climates": ["climate.trv"], **data},
        "subentry_type": SUBENTRY_ROOM,
        "title": "Bedroom",
        "unique_id": None,
    }


async def test_a_new_room_is_offered_temperature(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, title="Home", options={})
    entry.add_to_hass(hass)
    rooms = hass.config_entries.subentries
    result = await rooms.async_init(
        (entry.entry_id, SUBENTRY_ROOM), context={"source": SOURCE_USER}
    )
    result = await rooms.async_configure(result["flow_id"], {"name": "Office", "source": "climate"})
    assert result["step_id"] == "devices"
    assert _offered(result) == "temperature"


async def test_a_new_whole_house_zone_is_offered_temperature(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, title="Home", options={})
    entry.add_to_hass(hass)
    flow = hass.config_entries.options
    result = await flow.async_init(entry.entry_id)
    result = await flow.async_configure(result["flow_id"], {"next_step_id": "heating"})
    result = await flow.async_configure(result["flow_id"], {"source": "climate"})
    assert _offered(result) == "temperature"


async def test_a_saved_room_keeps_its_command(hass: HomeAssistant) -> None:
    """Preset, saved or (an old room) not written at all."""
    for data in ({"command_mode": "preset"}, {}):
        entry = MockConfigEntry(
            domain=DOMAIN, title="Home", options={}, subentries_data=[_room(**data)]
        )
        entry.add_to_hass(hass)
        subentry_id = next(iter(entry.subentries))
        rooms = hass.config_entries.subentries
        result = await rooms.async_init(
            (entry.entry_id, SUBENTRY_ROOM),
            context={"source": SOURCE_RECONFIGURE, "subentry_id": subentry_id},
        )
        result = await rooms.async_configure(
            result["flow_id"], {"name": "Bedroom", "source": "climate"}
        )
        assert _offered(result) == "preset"
