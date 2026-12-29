"""Offset calibration of a TRV that reports its temperature without the offset: SHC
finds it out, puts the offset back and tells it, instead of walking to the limit."""

from __future__ import annotations

from typing import Any

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall
from pytest_homeassistant_custom_component.common import async_mock_service

from tests.ha.test_ha_setup import _boost_house, _tick

TRV = {"hvac_modes": ["heat", "off"], "temperature": 21.0, "hvac_action": "idle"}
OFFSET = "number.trv_offset"
KEY = f"calibration_ignored_{OFFSET}"


class Trv:
    """The TRV: its raw temperature, and the offset counted in it or not."""

    def __init__(self, hass: HomeAssistant, *, applied: bool, limit: float, unit: str) -> None:
        self.hass, self.applied, self.raw = hass, applied, 23.0
        self.attrs = {"min": -limit, "max": limit, "step": 0.1, "unit_of_measurement": unit}
        self.scale = 1.8 if unit == "°F" else 1.0
        self.written: list[float] = []
        hass.states.async_set(OFFSET, "0", self.attrs)
        self.report()

    async def write(self, call: ServiceCall) -> None:
        self.written.append(call.data["value"])
        self.hass.states.async_set(OFFSET, str(call.data["value"]), self.attrs)

    def report(self) -> None:
        offset = float(self.hass.states.get(OFFSET).state) / self.scale if self.applied else 0
        attrs = {**TRV, "current_temperature": round(self.raw + offset, 2)}
        self.hass.states.async_set("climate.trv", "heat", attrs, force_update=True)
        self.hass.states.async_set(
            "sensor.office_temp", "21.0", {"unit_of_measurement": "°C"}, force_update=True
        )


async def _start(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, limit: float = 10, **kwargs: Any
) -> tuple[Any, Trv]:
    async_mock_service(hass, "climate", "set_temperature")
    trv = Trv(hass, limit=limit, **{"applied": False, "unit": "°C", **kwargs})
    entry = await _boost_house(
        hass,
        freezer,
        {
            "trv_boost": False,
            "calibration_mode": "offset",
            "calibration_entities": [OFFSET],
        },
    )
    # After the setup, which loads the number services of Home Assistant.
    hass.services.async_register("number", "set_value", trv.write)
    return entry, trv


async def _run(hass: HomeAssistant, freezer: FrozenDateTimeFactory, trv: Trv, times: int) -> None:
    """Every 11 minutes the TRV reports, with a little noise."""
    for i in range(times):
        await _tick(hass, freezer, 11 * 60)
        trv.raw = 23.0 + 0.1 * (i % 2)
        trv.report()
        await _tick(hass, freezer, 5)


async def test_an_ignored_offset_goes_back_and_is_told(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, trv = await _start(hass, freezer)
    house = entry.runtime_data
    await _run(hass, freezer, trv, 20)
    # Three corrections, then back, forth and back; nothing after it.
    assert len(trv.written) == 6
    assert min(trv.written) > -7
    assert trv.written[3] == trv.written[5] == 0
    assert float(hass.states.get(OFFSET).state) == 0
    alert = house.active_alerts[KEY]
    assert alert["code"] == "calibration_ignored"
    assert alert["params"] == {"entity": OFFSET, "value": "0"}
    assert f"calibration_limit_{OFFSET}" not in house.active_alerts
    # Restarted, it is looked at again (the TRV may have been changed).
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert KEY not in entry.runtime_data.active_alerts
    await _run(hass, freezer, trv, 10)
    assert KEY in entry.runtime_data.active_alerts
    assert float(hass.states.get(OFFSET).state) == 0
    # Now it counts: found out by the next start.
    trv.applied = True
    assert await hass.config_entries.async_reload(entry.entry_id)
    await _run(hass, freezer, trv, 6)
    assert KEY not in entry.runtime_data.active_alerts
    assert -2.2 <= float(hass.states.get(OFFSET).state) <= -1.9
    await hass.config_entries.async_unload(entry.entry_id)


async def test_a_short_range_does_not_blame_the_place_of_the_trv(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """At its limit after two corrections: probed there, and told why."""
    entry, trv = await _start(hass, freezer, limit=3)
    seen: set[str] = set()
    for _ in range(12):
        await _run(hass, freezer, trv, 2)
        seen |= {a["code"] for a in entry.runtime_data.active_alerts.values()}
    assert seen == {"calibration_ignored"}
    assert float(hass.states.get(OFFSET).state) == 0
    await hass.config_entries.async_unload(entry.entry_id)


async def test_a_restart_in_the_middle_keeps_where_it_began(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, trv = await _start(hass, freezer)
    await _run(hass, freezer, trv, 2)
    assert trv.written and trv.written[-1] < -3
    assert await hass.config_entries.async_reload(entry.entry_id)
    await _run(hass, freezer, trv, 12)
    assert KEY in entry.runtime_data.active_alerts
    assert float(hass.states.get(OFFSET).state) == 0
    await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.parametrize("unit", ["°C", "°F"])
async def test_a_radiator_warming_up_hides_a_working_offset(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, unit: str
) -> None:
    """The TRV says 23 all the time while its radiator warms up: the probe tells that
    the offset works, and the calibration goes on at once."""
    entry, trv = await _start(hass, freezer, limit=30, applied=True, unit=unit)
    room = next(iter(entry.runtime_data.rooms.values()))
    check = room.offset_checks
    # One report every 11 minutes, 2 degrees warmer each time: as fast as SHC corrects.
    for _ in range(8):
        if OFFSET in check and check[OFFSET].probing:
            break
        await _tick(hass, freezer, 11 * 60)
        trv.raw += 2
        trv.report()
        await _tick(hass, freezer, 5)
    assert check[OFFSET].probing
    assert trv.written[-1] == 0
    # The next report, a minute later, shows it: corrected again, not 10 minutes later.
    await _tick(hass, freezer, 60)
    trv.report()
    await _tick(hass, freezer, 5)
    assert check[OFFSET].verdict == "works"
    needed = (21 - trv.raw) * trv.scale
    assert float(hass.states.get(OFFSET).state) == pytest.approx(needed, abs=0.2)
    # Never probed again, whatever the radiator does.
    for _ in range(6):
        await _tick(hass, freezer, 11 * 60)
        trv.raw += 1
        trv.report()
        await _tick(hass, freezer, 5)
    assert trv.written.count(0) == 1
    assert KEY not in entry.runtime_data.active_alerts
    await hass.config_entries.async_unload(entry.entry_id)


async def test_nothing_is_written_in_a_pause(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, trv = await _start(hass, freezer)
    await _run(hass, freezer, trv, 4)
    count = len(trv.written)
    await entry.runtime_data.async_set_pause(True)
    await _run(hass, freezer, trv, 5)
    assert len(trv.written) == count
    await entry.runtime_data.async_set_pause(False)
    await _run(hass, freezer, trv, 8)
    assert KEY in entry.runtime_data.active_alerts
    await hass.config_entries.async_unload(entry.entry_id)
