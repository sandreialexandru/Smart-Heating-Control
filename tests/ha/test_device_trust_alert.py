"""The verdict on each thermostat is shown, and a lasting old report is told.

The decision sensor carries, for each thermostat, what the room made of its
report (device_trust). A thermostat that keeps saying heating while it reads
over a degree above its own target is told after the time of an unavailable
device, and the end is told once it reports normally again (#111).
"""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant

from tests.ha.test_ha_setup import _tick, _trv_house

STALE = {
    "hvac_modes": ["heat", "off"],
    "hvac_action": "heating",
    "temperature": 7.0,
    "current_temperature": 18.0,
}


def _codes(room) -> list[str]:
    return [a["code"] for a in room.house.alerts_for(room)]


async def test_the_verdict_and_the_alert(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set("climate.trv", "heat", STALE)
    entry = await _trv_house(hass, freezer)
    # Mode off: the TRV is sent 7 degrees (frost protection) and holds it, as in
    # #111, so it took the target and only its "heating" is wrong.
    await hass.services.async_call(
        "select", "select_option", {"entity_id": "select.home_mode", "option": "off"}, blocking=True
    )
    await _tick(hass, freezer, 15)
    room = next(iter(entry.runtime_data.rooms.values()))
    assert room.target_temperature == 7.0
    trust = hass.states.get("sensor.office_decision").attributes["device_trust"]
    assert trust["climate.trv"]["verdict"] == "ignored"
    assert "over a degree above" in trust["climate.trv"]["reason"]
    assert not room.heat_demand
    assert "stale_heating" not in _codes(room)  # not yet: the time of an unavailable device
    for _ in range(16):
        await _tick(hass, freezer, 60)
    assert not room.not_accepted  # it holds 7: the old report is the only fault
    assert "stale_heating" in _codes(room)
    # It reports normally again: the alert ends.
    hass.states.async_set("climate.trv", "heat", {**STALE, "hvac_action": "idle"})
    for _ in range(2):
        await _tick(hass, freezer, 60)
    assert "stale_heating" not in _codes(room)
    trust = hass.states.get("sensor.office_decision").attributes["device_trust"]
    assert trust["climate.trv"] == {"verdict": "trusted", "reason": "reports idle"}
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_a_believed_thermostat_raises_nothing(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set(
        "climate.trv",
        "heat",
        {**STALE, "temperature": 21.0, "current_temperature": 19.0},
    )
    entry = await _trv_house(hass, freezer)
    await _tick(hass, freezer, 15)
    room = next(iter(entry.runtime_data.rooms.values()))
    for _ in range(20):
        await _tick(hass, freezer, 60)
    assert room.heat_demand
    assert "stale_heating" not in _codes(room)
    trust = hass.states.get("sensor.office_decision").attributes["device_trust"]
    assert trust["climate.trv"] == {"verdict": "trusted", "reason": "reports heating"}
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
