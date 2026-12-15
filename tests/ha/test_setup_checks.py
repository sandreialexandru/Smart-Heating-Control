"""Setup mistakes are told in Repairs, and go away once fixed.

Only what is certainly wrong from the settings: a relay room with no relay and
no heat source of the house to heat it, and a room on a circuit relay that is
no longer a circuit of the house. Messages only: the decisions do not change.
"""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.advanced_climate.const import DOMAIN, SUBENTRY_ROOM


async def _house(hass, freezer, options, room):
    await hass.config.async_set_time_zone("Europe/Bucharest")
    freezer.move_to("2026-10-12 09:00:00+00:00")
    async_mock_service(hass, "switch", "turn_on")
    async_mock_service(hass, "switch", "turn_off")
    assert await async_setup_component(hass, "input_boolean", {"input_boolean": {"boiler": {}}})
    hass.states.async_set("person.andrei", "home")
    hass.states.async_set("sensor.room", "20.0", {"unit_of_measurement": "°C"})
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Home",
        options={"persons": ["person.andrei"], "nearby_zones": [], **options},
        subentries_data=[
            {
                "data": {
                    "source": "switch",
                    "temperature_sensors": ["sensor.room"],
                    **room,
                },
                "subentry_type": SUBENTRY_ROOM,
                "title": "Study",
                "unique_id": None,
            }
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _codes(hass, entry) -> set[str]:
    return {
        issue.translation_key
        for (domain, iid), issue in ir.async_get(hass).issues.items()
        if domain == DOMAIN and iid.startswith(f"setup_{entry.entry_id}_")
    }


async def test_a_relay_room_without_a_relay_and_no_heat_source(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _house(hass, freezer, {}, {"switches": []})
    assert _codes(hass, entry) == {"room_heats_nothing"}
    issue = next(iter(ir.async_get(hass).issues.values()))
    assert issue.translation_placeholders["room"] == "Study"
    assert issue.translation_placeholders["house"] == "Home"
    # Removed with the house.
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert not _codes(hass, entry)


async def test_a_relay_room_without_a_relay_on_the_heat_source_is_fine(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Radiators without valves that follow the heat source of the house (#60)."""
    entry = await _house(hass, freezer, {"boiler_entity": "input_boolean.boiler"}, {"switches": []})
    assert not _codes(hass, entry)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_a_room_with_its_relay_is_fine(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set("switch.study", "off")
    entry = await _house(hass, freezer, {}, {"switches": ["switch.study"]})
    assert not _codes(hass, entry)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_a_room_on_a_circuit_the_house_no_longer_has(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set("switch.study", "off")
    hass.states.async_set("switch.zone", "off")
    entry = await _house(
        hass,
        freezer,
        {"boiler_entity": "input_boolean.boiler", "circuits": []},
        {"switches": ["switch.study"], "circuit": "switch.zone"},
    )
    assert _codes(hass, entry) == {"room_circuit_missing"}
    issue = next(iter(ir.async_get(hass).issues.values()))
    assert issue.translation_placeholders["circuit"] == "switch.zone"
    # The circuit is a circuit of the house again: the issue goes away.
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, "circuits": ["switch.zone"]}
    )
    await hass.async_block_till_done()
    assert not _codes(hass, entry)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
