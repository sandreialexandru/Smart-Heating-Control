"""A TRV whose own reading is well above its own target asks for no heat (#111).

A Sonoff TRV kept reporting "heating" with its target at 7 degrees (mode Off,
frost protection) in a room at about 18: the zone relay and the boiler kept
running. A thermostat that contradicts itself by more than a degree is not
trusted; one that regulates around its target is, as before.
"""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant

from tests.ha.test_ha_setup import _tick, _trv_house

TRV = {"hvac_modes": ["heat", "off"], "hvac_action": "heating"}


async def test_heating_far_above_its_own_target_is_an_old_report(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set(
        "climate.trv", "heat", {**TRV, "temperature": 7.0, "current_temperature": 18.0}
    )
    entry = await _trv_house(hass, freezer)
    await _tick(hass, freezer, 15)
    room = next(iter(entry.runtime_data.rooms.values()))
    assert not room.heat_demand
    assert hass.states.get("input_boolean.boiler").state == "off"
    # A degree over its target, not more: still trusted (as in #104).
    hass.states.async_set(
        "climate.trv", "heat", {**TRV, "temperature": 21.0, "current_temperature": 22.0}
    )
    await _tick(hass, freezer, 15)
    assert room.heat_demand
    # More than a degree over its target: an old report.
    hass.states.async_set(
        "climate.trv", "heat", {**TRV, "temperature": 21.0, "current_temperature": 22.1}
    )
    await _tick(hass, freezer, 15)
    assert not room.heat_demand
    # Below its target and heating: trusted, the boiler starts.
    hass.states.async_set(
        "climate.trv", "heat", {**TRV, "temperature": 21.0, "current_temperature": 19.0}
    )
    await _tick(hass, freezer, 15)
    assert room.heat_demand
    assert hass.states.get("input_boolean.boiler").state == "on"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_without_its_own_reading_the_report_is_trusted(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Nothing to compare: as before, its heating is believed."""
    hass.states.async_set("climate.trv", "heat", {**TRV, "temperature": 21.0})
    entry = await _trv_house(hass, freezer)
    await _tick(hass, freezer, 15)
    room = next(iter(entry.runtime_data.rooms.values()))
    assert room.heat_demand
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
