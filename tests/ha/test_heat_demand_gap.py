"""The heat demand gap of the house (#118): how far below its target the coldest
room is among those that start the heat source now. Read only: 0 when the heat
source would stay off, unavailable while paused."""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant

from tests.ha.test_combinations import _kept_open, _setup, _steps
from tests.ha.test_ha_devices import _room, _tick, _unload

GAP = "sensor.home_heat_demand_gap"


def _gap(hass: HomeAssistant) -> str:
    return hass.states.get(GAP).state


async def test_the_coldest_room_that_starts_the_heat_source(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Both rooms ask (home 21 °C): the bedroom at 19 °C sets 2 °C; both warm: 0."""
    entry, trvs = await _setup(hass, freezer, {"Bedroom": {}, "Office": {}})
    trvs.report("climate.bedroom", "heating", 19.0)
    trvs.report("climate.office", "heating", 20.5)
    await _steps(hass, freezer)
    assert entry.runtime_data.heat_demand
    assert float(_gap(hass)) == 2.0
    state = hass.states.get(GAP)
    assert state.attributes["room"] == "Bedroom"
    assert state.attributes["unit_of_measurement"] == "°C"
    assert state.attributes["last_evaluation"] is not None
    trvs.report("climate.bedroom", "idle", 21.2)
    trvs.report("climate.office", "idle", 21.3)
    await _steps(hass, freezer)
    assert not entry.runtime_data.heat_demand
    assert float(_gap(hass)) == 0.0
    assert hass.states.get(GAP).attributes["room"] is None
    await _unload(hass, entry)


async def test_a_room_with_its_window_open_does_not_count(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, trvs = await _setup(
        hass,
        freezer,
        {"Bedroom": {"window_sensors": ["binary_sensor.window"]}, "Office": {}},
    )
    trvs.report("climate.bedroom", "heating", 19.0)
    trvs.report("climate.office", "heating", 20.5)
    await _steps(hass, freezer)
    assert float(_gap(hass)) == 2.0
    hass.states.async_set("binary_sensor.window", "on")
    await _tick(hass, freezer, 120)
    await _steps(hass, freezer)
    assert float(_gap(hass)) == 0.5
    assert hass.states.get(GAP).attributes["room"] == "Office"
    await _unload(hass, entry)


async def test_zero_while_too_few_rooms_ask(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Two rooms needed, one asks: the heat source stays off, the gap is 0."""
    entry, trvs = await _setup(hass, freezer, {"Bedroom": {}, "Office": {}}, boiler_min_rooms=2)
    trvs.report("climate.bedroom", "heating", 19.0)
    await _steps(hass, freezer)
    assert hass.states.get("input_boolean.boiler").state == "off"
    assert float(_gap(hass)) == 0.0
    trvs.report("climate.office", "heating", 20.0)
    await _steps(hass, freezer)
    assert hass.states.get("input_boolean.boiler").state == "on"
    assert float(_gap(hass)) == 2.0
    await _unload(hass, entry)


async def test_unavailable_while_paused(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, trvs = await _setup(hass, freezer, {"Bedroom": {}, "Office": {}})
    trvs.report("climate.bedroom", "heating", 19.0)
    await _steps(hass, freezer)
    assert float(_gap(hass)) == 2.0
    await entry.runtime_data.async_set_pause(True)
    await _steps(hass, freezer)
    assert _gap(hass) == "unavailable"
    await entry.runtime_data.async_set_pause(False)
    await _steps(hass, freezer)
    assert float(_gap(hass)) == 2.0
    await _unload(hass, entry)


async def test_the_room_kept_open_is_no_demand(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Kept open after the heat source stopped, the room asks for no heat: 0."""
    entry, trvs = await _setup(hass, freezer, {"Bedroom": {}, "Office": {}}, keep_last_open=True)
    await _kept_open(hass, freezer, trvs)
    assert _room(entry, "Bedroom").kept_open
    assert hass.states.get("input_boolean.boiler").state == "off"
    assert float(_gap(hass)) == 0.0
    await _unload(hass, entry)
