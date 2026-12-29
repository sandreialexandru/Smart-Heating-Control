"""A second device left on in a pause: turned off at the maximum temperature of the house."""

from __future__ import annotations

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant

from tests.ha.test_ha_devices import _room, _tick, _unload
from tests.ha.test_second_device import _home, _state, _surplus, _trv_room

HEATER = "input_boolean.heater"
RELAY_ROOM = {
    "source": "switch",
    "switches": ["input_boolean.floor"],
    "temperature_sensors": ["sensor.room"],
    "min_on_minutes": 0,
    "min_off_minutes": 0,
}


async def _at(hass: HomeAssistant, freezer: FrozenDateTimeFactory, temp: float) -> None:
    hass.states.async_set("sensor.room", str(temp), {"unit_of_measurement": "°C"})
    for _ in range(3):
        await _tick(hass, freezer, 60)


@pytest.mark.parametrize("own", ["trv", "relay"])
@pytest.mark.parametrize("use", ["second_instead", "second_help"])
async def test_a_relay_is_off_at_the_maximum(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, own: str, use: str
) -> None:
    second = {
        "second_devices": [HEATER],
        "second_instead": use == "second_instead",
        "second_help": use == "second_help",
    }
    data = _trv_room(**second)
    if own == "relay":
        data = {**{k: v for k, v in data.items() if k.startswith("second_")}, **RELAY_ROOM}
    entry, _ = await _home(hass, freezer, [("Living", data)])
    await _surplus(hass, freezer, 1500)
    assert _state(hass, HEATER).state == "on"
    await entry.runtime_data.async_set_pause(True)
    # Below the maximum (25 °C) nothing is sent: it stays as it was.
    await _at(hass, freezer, 24.9)
    assert _state(hass, HEATER).state == "on"
    await _at(hass, freezer, 25.0)
    assert _state(hass, HEATER).state == "off"
    # Nor is it turned on again in the pause.
    await _at(hass, freezer, 18.0)
    assert _state(hass, HEATER).state == "off"
    # After it SHC decides again, and it was not taken as turned off by hand.
    await entry.runtime_data.async_set_pause(False)
    await _at(hass, freezer, 18.0)
    assert _state(hass, HEATER).state == "on"
    await _unload(hass, entry)


async def test_one_a_person_turned_on_is_left_alone(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, _ = await _home(hass, freezer, [("Living", _trv_room(second_devices=[HEATER]))])
    await entry.runtime_data.async_set_pause(True)
    await hass.services.async_call("input_boolean", "turn_on", {"entity_id": HEATER}, blocking=True)
    await _at(hass, freezer, 27.0)
    assert _state(hass, HEATER).state == "on"
    await _unload(hass, entry)


async def test_a_thermostat_by_its_temperature_is_left_alone(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """It keeps the temperature it got (within the maximum): nothing is sent in the pause."""
    entry, climates = await _home(hass, freezer, [("Living", _trv_room())])
    await _surplus(hass, freezer, 1500)
    assert _state(hass, "climate.ac").state == "heat"
    await entry.runtime_data.async_set_pause(True)
    climates.calls.clear()
    await _at(hass, freezer, 27.0)
    assert not [c for c in climates.calls if c[0] == "climate.ac"]
    # Turned on and off by the room sensor, it is turned off like a relay.
    await entry.runtime_data.async_set_pause(False)
    _room(entry, "Living").config["second_command"] = "hvac_mode"
    await _at(hass, freezer, 18.0)
    assert _state(hass, "climate.ac").state == "heat"
    await entry.runtime_data.async_set_pause(True)
    await _at(hass, freezer, 25.0)
    assert _state(hass, "climate.ac").state == "off"
    await _unload(hass, entry)
