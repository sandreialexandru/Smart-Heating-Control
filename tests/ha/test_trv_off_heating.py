"""A TRV that is off asks for no heat, whatever its hvac_action says (#109).

After Home Assistant restarted, some TRVs kept reporting "heating" (their state
was not sent again), and three of them turned off by hand still started the
boiler. Off means no heat asked for; a TRV that is on is trusted as before.
"""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant

from tests.ha.test_ha_setup import _tick, _trv_house

TRV = {
    "hvac_modes": ["heat", "off"],
    "current_temperature": 22.0,
    "temperature": 21.0,
    "hvac_action": "heating",
}


async def test_an_off_trv_that_says_heating_does_not_start_the_heat_source(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set("climate.trv", "off", {**TRV, "temperature": 7.0})
    entry = await _trv_house(hass, freezer)
    await _tick(hass, freezer, 15)
    room = next(iter(entry.runtime_data.rooms.values()))
    assert not room.heat_demand
    assert hass.states.get("input_boolean.boiler").state == "off"
    # On again and heating: trusted, the boiler starts.
    hass.states.async_set("climate.trv", "heat", TRV)
    await _tick(hass, freezer, 15)
    assert room.heat_demand
    # Off again, still saying heating: no heat asked for.
    hass.states.async_set("climate.trv", "off", TRV)
    await _tick(hass, freezer, 15)
    assert not room.heat_demand
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
