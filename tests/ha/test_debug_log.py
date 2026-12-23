"""The debug log tells what SHC decides, what it sends and what the devices answer.

The bug report asks for the debug log, so it must hold what is needed to follow
a problem: without these lines it came back empty (#24, #25, #114).
"""

from __future__ import annotations

import logging

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import async_mock_service

from tests.ha.test_ha_setup import _boost_house, _setup, _tick

LOGGER = "custom_components.advanced_climate"
TRV = {
    "hvac_modes": ["heat", "off"],
    "current_temperature": 20.0,
    "temperature": 17.0,
    "hvac_action": "idle",
}


def _lines(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.name.startswith(LOGGER)]


async def _trv_house(hass, freezer):
    hass.states.async_set("climate.trv", "heat", TRV)
    hass.states.async_set("sensor.office_temp", "19.7", {"unit_of_measurement": "°C"})
    async_mock_service(hass, "climate", "set_temperature")
    entry = await _boost_house(hass, freezer, {"trv_boost": False})
    await _tick(hass, freezer, 6 * 60)
    return entry


async def test_a_command_and_the_answer(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG, logger=LOGGER)
    entry = await _trv_house(hass, freezer)
    lines = _lines(caplog)
    assert any("Room Office: decides " in line for line in lines)
    assert any(
        "Room Office: sends climate.set_temperature" in line and "climate.trv" in line
        for line in lines
    )
    caplog.clear()
    hass.states.async_set("climate.trv", "heat", {**TRV, "temperature": 21.0})
    hass.states.async_set(
        "climate.trv", "heat", {**TRV, "temperature": 21.0, "hvac_action": "heating"}
    )
    await _tick(hass, freezer, 5)
    lines = _lines(caplog)
    assert sum("Room Office: climate.trv reports " in line for line in lines) == 2
    assert any("Room Office: asks for heat" in line and "trusted" in line for line in lines)
    # Its temperature alone is not told: it changes too often.
    caplog.clear()
    hass.states.async_set(
        "climate.trv",
        "heat",
        {**TRV, "temperature": 21.0, "hvac_action": "heating", "current_temperature": 20.3},
    )
    await _tick(hass, freezer, 5)
    assert not any("reports" in line for line in _lines(caplog))
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_a_manual_change_is_named(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, caplog: pytest.LogCaptureFixture
) -> None:
    entry = await _trv_house(hass, freezer)
    hass.states.async_set("climate.trv", "heat", {**TRV, "temperature": 21.0})
    await _tick(hass, freezer, 20 * 60)
    caplog.set_level(logging.DEBUG, logger=LOGGER)
    hass.states.async_set("climate.trv", "heat", {**TRV, "temperature": 23.5})
    await _tick(hass, freezer, 5)
    assert any("climate.trv is taken as a manual change" in line for line in _lines(caplog))
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_the_heat_source_and_a_circuit(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG, logger=LOGGER)
    booleans = {"heater": {}, "boiler": {}, "pump": {}}
    assert await async_setup_component(hass, "input_boolean", {"input_boolean": booleans})
    entry = await _setup(
        hass,
        freezer,
        {"boiler_entity": "input_boolean.boiler", "circuits": ["input_boolean.pump"]},
        circuit="input_boolean.pump",
    )
    for _ in range(3):
        await _tick(hass, freezer, 6 * 60)
    lines = _lines(caplog)
    assert any("Home: turns on the circuit input_boolean.pump" in line for line in lines)
    assert any("Home: starts the heat source input_boolean.boiler" in line for line in lines)
    assert any("Home: input_boolean.boiler reports {'state': 'on'}" in line for line in lines)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_nothing_without_debug(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger=LOGGER)
    entry = await _trv_house(hass, freezer)
    assert not any("sends" in line or "decides" in line for line in _lines(caplog))
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
