"""An empty external temperature input is written to (#112).

After a restart, the external temperature input of some TRVs (an Aqara W600
over ZHA) has no value yet: its state is unknown. The value SHC sends does not
depend on what is there, so it is written at once. An unavailable input (the
device is not reachable) is not written to, and the offset mode, which adds to
the value it has, still waits for a value.
"""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import async_mock_service

from tests.ha.test_ha_setup import _boost_house, _tick

TRV = {
    "hvac_modes": ["heat", "off"],
    "current_temperature": 20.0,
    "temperature": 21.0,
    "hvac_action": "heating",
}
ATTRS = {"min": -10, "max": 50, "step": 0.1, "unit_of_measurement": "°C"}


async def _house(hass, freezer, state: str, mode: str):
    hass.states.async_set("climate.trv", "heat", TRV)
    hass.states.async_set("sensor.office_temp", "19.7", {"unit_of_measurement": "°C"})
    hass.states.async_set("number.trv_input", state, ATTRS)
    async_mock_service(hass, "climate", "set_temperature")
    entry = await _boost_house(
        hass,
        freezer,
        {
            "trv_boost": False,
            "calibration_mode": mode,
            "calibration_entities": ["number.trv_input"],
        },
    )
    calls = async_mock_service(hass, "number", "set_value")
    await _tick(hass, freezer, 6 * 60)
    return entry, [c.data["value"] for c in calls if c.data["entity_id"] == "number.trv_input"]


async def test_an_empty_external_input_gets_the_room_temperature(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, values = await _house(hass, freezer, "unknown", "external")
    assert values and values[-1] == 19.7
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_an_unavailable_external_input_is_not_written(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, values = await _house(hass, freezer, "unavailable", "external")
    assert values == []
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_an_empty_offset_still_waits_for_a_value(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The offset is added to what is there: nothing to add to yet."""
    entry, values = await _house(hass, freezer, "unknown", "offset")
    assert values == []
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
