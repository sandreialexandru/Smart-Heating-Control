"""The automatic vacation is told once, not again at each change of mode (2.7.3rc19)."""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant

from custom_components.advanced_climate.const import MODE_AUTO, MODE_AWAY
from tests.ha.test_ha_setup import _setup, _tick


async def test_the_automatic_vacation_is_told_once(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _setup(hass, freezer, house_options={"auto_vacation_hours": 1.0})
    house = entry.runtime_data
    told: list[str] = []
    inform = house.inform

    def _inform(code: str, params: dict | None = None) -> None:
        told.append(code)
        inform(code, params)

    house.inform = _inform
    await _tick(hass, freezer, 15)
    hass.states.async_set("person.andrei", "not_home")
    await _tick(hass, freezer, 11 * 60)
    await _tick(hass, freezer, 3600)
    assert house.auto_vacation
    assert told.count("auto_vacation_on") == 1
    # Four changes of mode while everyone is still far away.
    for mode in (MODE_AWAY, MODE_AUTO, MODE_AWAY, MODE_AUTO):
        await house.async_set_mode(mode)
        await _tick(hass, freezer, 15)
    assert house.auto_vacation
    assert told.count("auto_vacation_on") == 1
    assert "auto_vacation_off" not in told
    # Someone comes home: its end is told.
    hass.states.async_set("person.andrei", "home")
    await _tick(hass, freezer, 15)
    assert not house.auto_vacation
    assert told.count("auto_vacation_off") == 1
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
