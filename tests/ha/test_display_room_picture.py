"""The pictures of the rooms (options of the house, Display): on by default, saved without a reload."""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant

from tests.ha.test_ha_setup import _setup


async def _save(hass: HomeAssistant, freezer: FrozenDateTimeFactory, entry_id: str, picture: bool):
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
            "show_room_light": True,
            "show_room_picture": picture,
            "shown_buttons": ["pause"],
        },
    )
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    freezer.tick(1)
    await hass.async_block_till_done()
    return hass.states.get("sensor.home_presence").attributes["display"]


async def test_the_pictures_of_the_rooms_follow_the_option(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _setup(hass, freezer)
    house = entry.runtime_data
    assert "room_picture" not in hass.states.get("sensor.home_presence").attributes["display"]
    assert (await _save(hass, freezer, entry.entry_id, False))["room_picture"] is False
    assert "room_picture" not in await _save(hass, freezer, entry.entry_id, True)
    assert entry.runtime_data is house  # not reloaded
    assert await hass.config_entries.async_unload(entry.entry_id)
