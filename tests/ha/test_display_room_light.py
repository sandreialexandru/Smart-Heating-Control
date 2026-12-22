"""The light of the rooms (options of the house, Display): off by default, saved without a reload."""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant

from tests.ha.test_ha_setup import _setup


async def _save(hass: HomeAssistant, freezer: FrozenDateTimeFactory, entry_id: str, light: bool):
    flow = await hass.config_entries.options.async_init(entry_id)
    flow = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"next_step_id": "display"}
    )
    result = await hass.config_entries.options.async_configure(
        flow["flow_id"],
        {
            "shown_modes": ["away"],
            "show_people": True,
            "show_house_values": True,
            "show_room_light": light,
            "shown_buttons": ["pause"],
        },
    )
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    freezer.tick(1)
    await hass.async_block_till_done()
    return hass.states.get("sensor.home_presence").attributes["display"]


async def test_the_light_of_the_rooms_follows_the_option(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _setup(hass, freezer)
    house = entry.runtime_data
    assert "room_light" not in hass.states.get("sensor.home_presence").attributes["display"]
    assert (await _save(hass, freezer, entry.entry_id, True))["room_light"] is True
    assert "room_light" not in await _save(hass, freezer, entry.entry_id, False)
    assert entry.runtime_data is house  # not reloaded
    assert await hass.config_entries.async_unload(entry.entry_id)
