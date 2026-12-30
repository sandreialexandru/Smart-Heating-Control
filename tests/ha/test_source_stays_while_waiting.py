"""The source already running is kept while the criterion waits to choose it.

The boiler (chosen) is unavailable, the heat pump heats instead; meanwhile the
criterion goes to the heat pump. The boiler back before the switching time
ends: the heat pump goes on (no boiler for 11 minutes and back to the pump,
as in 2.7.3); once the criterion has held, the pump is the source chosen. The
criterion back to the boiler before that: the boiler heats.
"""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant

from tests.ha.test_ha_devices import _tick, _unload
from tests.ha.test_secondary_source import BOILER, PUMP, _on, _report, _setup


async def _sunny(hass: HomeAssistant, freezer: FrozenDateTimeFactory, on: bool) -> None:
    await hass.services.async_call(
        "input_boolean",
        "turn_on" if on else "turn_off",
        {"entity_id": "input_boolean.sunny"},
        blocking=True,
    )
    await _tick(hass, freezer, 5)


async def _house(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    entry = await _setup(
        hass,
        freezer,
        source_criterion="entity",
        source_criterion_entity="input_boolean.sunny",
        source_switch_minutes=15,
    )
    _report(hass, "heating")
    await _tick(hass, freezer, 5)
    assert _on(hass, BOILER)
    hass.states.async_set(BOILER, "unavailable")
    await _tick(hass, freezer, 65)
    assert _on(hass, PUMP)  # the pump heats while the boiler is gone
    return entry


async def test_the_pump_stays_when_the_boiler_comes_back_while_the_criterion_waits(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _house(hass, freezer)
    house = entry.runtime_data
    await _sunny(hass, freezer, True)  # the criterion goes to the pump (15 min to wait)
    await _tick(hass, freezer, 3 * 60)
    hass.states.async_set(BOILER, "off")  # the boiler back, 3 minutes later
    for _ in range(8):
        await _tick(hass, freezer, 60)
        assert house.active_source == "secondary"
        assert _on(hass, PUMP) and not _on(hass, BOILER)
    await _tick(hass, freezer, 15 * 60)
    assert house.active_source == "secondary"
    assert house.source_chooser.decided == "secondary"  # chosen once it held
    await _unload(hass, entry)


async def test_the_boiler_heats_when_the_criterion_goes_back_while_waiting(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _house(hass, freezer)
    house = entry.runtime_data
    await _sunny(hass, freezer, True)
    hass.states.async_set(BOILER, "off")
    await _tick(hass, freezer, 60)
    assert house.active_source == "secondary"  # waiting: still the pump
    await _sunny(hass, freezer, False)  # a cloud: the criterion back to the boiler
    await _tick(hass, freezer, 65)
    assert house.active_source == "primary"
    assert _on(hass, BOILER) and not _on(hass, PUMP)
    await _unload(hass, entry)
