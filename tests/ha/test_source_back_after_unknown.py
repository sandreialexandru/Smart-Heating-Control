"""The primary heat source is used again when it is back, also while the criterion
of Automatic is unknown (2.7.3rc19)."""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant

from tests.ha.test_ha_devices import _tick, _unload
from tests.ha.test_secondary_source import BOILER, PUMP, _on, _report, _setup


async def test_the_boiler_heats_again_when_back_with_the_criterion_unknown(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _setup(
        hass,
        freezer,
        source_criterion="entity",
        source_criterion_entity="input_boolean.sunny",
        source_switch_minutes=15,
    )
    _report(hass, "heating")
    await _tick(hass, freezer, 5)
    assert _on(hass, BOILER) and not _on(hass, PUMP)
    # The boiler drops out: the pump stands in.
    hass.states.async_set(BOILER, "unavailable")
    await _tick(hass, freezer, 65)
    assert entry.runtime_data.active_source == "secondary"
    # The criterion is unknown too, then the boiler is back.
    hass.states.async_set("input_boolean.sunny", "unavailable")
    await _tick(hass, freezer, 65)
    hass.states.async_set(BOILER, "off")
    await _tick(hass, freezer, 65)
    assert entry.runtime_data.active_source == "primary"
    await _tick(hass, freezer, 65)
    assert _on(hass, BOILER) and not _on(hass, PUMP)
    await _unload(hass, entry)


async def test_the_unknown_criterion_starts_the_switching_time_again(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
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
    hass.states.async_set("input_boolean.sunny", "on")
    await _tick(hass, freezer, 60)
    hass.states.async_set("input_boolean.sunny", "unavailable")
    for _ in range(30):
        await _tick(hass, freezer, 60)
    hass.states.async_set("input_boolean.sunny", "on")
    await _tick(hass, freezer, 10)
    assert entry.runtime_data.active_source == "primary"  # not at once: 15 minutes again
    for _ in range(14):
        await _tick(hass, freezer, 60)
    assert entry.runtime_data.active_source == "primary"
    for _ in range(2):
        await _tick(hass, freezer, 60)
    assert entry.runtime_data.active_source == "secondary"
    await _unload(hass, entry)


async def test_a_criterion_that_drops_out_for_seconds_still_switches(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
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
    hass.states.async_set("input_boolean.sunny", "on")
    # Every 10 minutes it drops out for 10 seconds.
    for minute in range(1, 21):
        if minute % 10 == 0:
            hass.states.async_set("input_boolean.sunny", "unavailable")
            await _tick(hass, freezer, 10)
            hass.states.async_set("input_boolean.sunny", "on")
            await _tick(hass, freezer, 50)
        else:
            await _tick(hass, freezer, 60)
        if minute == 14:
            assert entry.runtime_data.active_source == "primary"
    assert entry.runtime_data.active_source == "secondary"
    await _unload(hass, entry)
