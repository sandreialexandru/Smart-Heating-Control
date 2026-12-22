"""The fixed nearby temperature chosen in the room settings, and a TRV turned off
after it did not take the target (2.7.3rc18).
"""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.advanced_climate.const import DOMAIN, SUBENTRY_ROOM
from tests.ha.test_ha_setup import _tick, _trv_house

ENTRY_ID = "house_nearby"


async def _nearby_house(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    hass_storage: dict,
    stored: dict,
    configured,
):
    await hass.config.async_set_time_zone("Europe/Bucharest")
    freezer.move_to("2026-10-12 09:00:00+00:00")
    assert await async_setup_component(hass, "input_boolean", {"input_boolean": {"heater": {}}})
    hass.states.async_set("sensor.room_temp", "18.0", {"unit_of_measurement": "°C"})
    hass_storage[f"{DOMAIN}.{ENTRY_ID}"] = {
        "version": 1,
        "key": f"{DOMAIN}.{ENTRY_ID}",
        "data": {"house": {}, "rooms": {"bedroom": stored}},
    }
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Home",
        minor_version=2,
        options={"persons": [], "nearby_zones": []},
        entry_id=ENTRY_ID,
        subentries_data=[
            {
                "data": {
                    "source": "switch",
                    "switches": ["input_boolean.heater"],
                    "temperature_sensors": ["sensor.room_temp"],
                    "nearby_temp": configured,
                },
                "subentry_type": SUBENTRY_ROOM,
                "subentry_id": "bedroom",
                "title": "Bedroom",
                "unique_id": None,
            }
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry, entry.runtime_data.rooms["bedroom"]


async def _unload(hass: HomeAssistant, entry) -> None:
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_a_new_nearby_temperature_from_the_settings_wins(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, hass_storage: dict
) -> None:
    entry, room = await _nearby_house(
        hass, freezer, hass_storage, {"nearby_temp": 17.0, "nearby_config": 17.0}, 15.0
    )
    assert room.nearby_temp == 15.0
    assert room.as_dict()["nearby_config"] == 15.0
    await _unload(hass, entry)


async def test_an_edit_from_the_card_stays_while_the_settings_do_not_change(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, hass_storage: dict
) -> None:
    entry, room = await _nearby_house(
        hass, freezer, hass_storage, {"nearby_temp": 16.5, "nearby_config": 17.0}, 17.0
    )
    assert room.nearby_temp == 16.5
    await _unload(hass, entry)


async def test_state_saved_before_keeps_what_the_card_set(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, hass_storage: dict
) -> None:
    # Saved by 2.7.2: no "nearby_config". What the card set is kept, the settings
    # are noted so a later change there wins.
    entry, room = await _nearby_house(hass, freezer, hass_storage, {"nearby_temp": 16.5}, 15.0)
    assert room.nearby_temp == 16.5
    assert room.as_dict()["nearby_config"] == 15.0
    await _unload(hass, entry)


async def test_a_trv_turned_off_after_it_did_not_take_the_target_asks_for_no_heat(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    trv = {
        "hvac_modes": ["heat", "off"],
        "current_temperature": 18.0,
        "temperature": 21.0,
        "hvac_action": "heating",
    }
    hass.states.async_set("climate.trv", "heat", trv)
    entry = await _trv_house(hass, freezer, boiler_entity=None)
    await _tick(hass, freezer, 15)
    room = next(iter(entry.runtime_data.rooms.values()))
    for level in room.levels:
        room.levels[level] = 20.0
    await hass.services.async_call(DOMAIN, "reevaluate", {}, blocking=True)
    await hass.async_block_till_done()
    for _ in range(3):
        await _tick(hass, freezer, 121)  # VERIFY_DELAY is 120 s
    assert "climate.trv" in room.not_accepted
    assert room.heat_demand  # 18.0 under 20.0: the room's own reading asks
    # Turned off on the device, its old 21.0 still above the room.
    hass.states.async_set("climate.trv", "off", {**trv, "hvac_action": "off"})
    await _tick(hass, freezer, 15)
    assert "climate.trv" not in room.not_accepted
    assert not room.heat_demand
    await _unload(hass, entry)
