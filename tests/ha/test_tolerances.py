"""A room with a cold and a hot tolerance (the hysteresis split in two).

A relay room heats from the cold tolerance below its target up to the hot one
above it; a room saved before has no hot tolerance and keeps its band; the
frost protection uses the cold tolerance on both sides, so a hot tolerance of 0
gives no band of 0 there; the forms show the hot tolerance only where it applies.
"""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from custom_components.advanced_climate.const import SUBENTRY_ROOM
from tests.ha.test_ha_config_flow import _house_with_rooms, _keys
from tests.ha.test_ha_devices import _house, _room, _tick, _unload


def _relay(**extra) -> dict:
    return {
        "source": "switch",
        "switches": ["input_boolean.heater"],
        "temperature_sensors": ["sensor.room"],
        "use_house_source": False,
        "min_on_minutes": 0,
        "min_off_minutes": 0,
        "inertia_control": False,
        **extra,
    }


async def _temp(hass: HomeAssistant, freezer: FrozenDateTimeFactory, value: float) -> None:
    hass.states.async_set("sensor.room", str(value), {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 5)


def _on(hass: HomeAssistant) -> bool:
    return hass.states.get("input_boolean.heater").state == "on"


async def _setup(hass: HomeAssistant, freezer: FrozenDateTimeFactory, room: dict):
    assert await async_setup_component(hass, "input_boolean", {"input_boolean": {"heater": {}}})
    hass.states.async_set("sensor.room", "20.0", {"unit_of_measurement": "°C"})
    return await _house(hass, freezer, [("Office", room)])


async def test_a_relay_starts_at_the_cold_and_stops_at_the_hot_tolerance(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Home 21: cold 0.5, hot 0 - on at 20.5, off at 21 (not at 21.5)."""
    entry = await _setup(hass, freezer, _relay(hysteresis=0.5, tolerance_hot=0.0))
    room = _room(entry, "Office")
    assert room.target_temperature == 21.0
    assert _on(hass)  # 20.0
    await _temp(hass, freezer, 20.9)
    assert _on(hass)
    await _temp(hass, freezer, 21.0)
    assert not _on(hass)  # stopped at the target
    await _temp(hass, freezer, 20.6)
    assert not _on(hass)
    await _temp(hass, freezer, 20.5)
    assert _on(hass)  # started at the cold tolerance
    assert room.prediction_band() == (0.5, 0.0, False)
    await _unload(hass, entry)


async def test_a_room_saved_before_keeps_its_band(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """No hot tolerance saved: the same on both sides (21 ± 0.3)."""
    entry = await _setup(hass, freezer, _relay(hysteresis=0.3))
    room = _room(entry, "Office")
    assert (room.tolerance_cold, room.tolerance_hot) == (0.3, 0.3)
    await _temp(hass, freezer, 21.2)
    assert _on(hass)
    await _temp(hass, freezer, 21.3)
    assert not _on(hass)
    await _temp(hass, freezer, 20.8)
    assert not _on(hass)
    await _temp(hass, freezer, 20.7)
    assert _on(hass)
    await _unload(hass, entry)


async def test_the_frost_protection_uses_the_cold_tolerance_on_both_sides(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A hot tolerance of 0 makes no band of 0 at the frost protection (7 °C)."""
    entry = await _setup(hass, freezer, _relay(hysteresis=0.5, tolerance_hot=0.0))
    room = _room(entry, "Office")
    frost = room.frost_temp()
    assert room.heat_band(frost) == (0.5, 0.5)
    assert room.heat_band(21.0) == (0.5, 0.0)
    # From the room sensor (TRVs boosted for it): below 7, up to 7 + 0.5.
    room.current_temp = 6.9
    assert room._frost_wanted(frost)
    room._boost_demand = True
    room.current_temp = 7.2
    assert room._frost_wanted(frost)  # inside: as it was
    room.current_temp = 7.5
    assert not room._frost_wanted(frost)
    await _unload(hass, entry)


async def test_a_thermostat_without_hvac_action_counts_heating_by_both_tolerances(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _setup(hass, freezer, _relay(hysteresis=0.5, tolerance_hot=0.0))
    room = _room(entry, "Office")
    room.heat_demand = False
    assert not room._in_band_demand(21.6, 22.0)
    assert room._in_band_demand(21.5, 22.0)
    room.heat_demand = True
    assert room._in_band_demand(21.9, 22.0)
    assert not room._in_band_demand(22.0, 22.0)
    await _unload(hass, entry)


async def test_the_forms_show_the_hot_tolerance_where_it_applies(hass: HomeAssistant) -> None:
    """With the relay settings, filled with the hysteresis of a room saved before."""
    entry = _house_with_rooms(hass)
    flow = hass.config_entries.subentries
    result = await flow.async_init((entry.entry_id, SUBENTRY_ROOM), context={"source": SOURCE_USER})
    result = await flow.async_configure(result["flow_id"], {"name": "Office", "source": "switch"})
    result = await flow.async_configure(result["flow_id"], {"switches": ["input_boolean.heater2"]})
    assert result["step_id"] == "control_on_off"
    assert {"hysteresis", "tolerance_hot"} <= _keys(result)
    schema = {str(k): k for k in result["data_schema"].schema}
    assert schema["tolerance_hot"].default() == schema["hysteresis"].default()
    result = await flow.async_configure(
        result["flow_id"], {"hysteresis": 0.5, "tolerance_hot": 0.0}
    )
    assert result["step_id"] != "control_on_off"
