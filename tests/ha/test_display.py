"""What the panel and the card show of the house (options, Display; #54).

Saved without a reload; the presence sensor carries it to the frontend, and the
mode entity keeps every mode.
"""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant

from tests.ha.test_ha_setup import _setup


def _display(hass: HomeAssistant) -> dict:
    return hass.states.get("sensor.home_presence").attributes["display"]


async def test_everything_is_shown_by_default(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _setup(hass, freezer)
    assert _display(hass) == {
        "modes": ["away", "vacation", "off", "summer"],
        "people": True,
        "values": True,
        "buttons": ["pause", "guests", "vacation", "reevaluate", "automatic"],
    }
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_saved_from_the_options_without_a_reload(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _setup(hass, freezer)
    house = entry.runtime_data
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    assert "display" in flow["menu_options"]
    flow = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"next_step_id": "display"}
    )
    assert flow["step_id"] == "display"
    result = await hass.config_entries.options.async_configure(
        flow["flow_id"],
        {
            "shown_modes": ["summer", "away"],
            "show_people": False,
            "show_house_values": True,
            "shown_buttons": ["vacation"],
        },
    )
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    freezer.tick(1)
    await hass.async_block_till_done()
    assert entry.runtime_data is house  # not reloaded
    assert _display(hass) == {
        "modes": ["away", "summer"],
        "people": False,
        "values": True,
        "buttons": ["vacation"],
    }
    mode = hass.states.get("select.home_mode")
    assert mode.attributes["options"] == ["auto", "away", "vacation", "off", "summer"]
    assert await hass.config_entries.async_unload(entry.entry_id)
