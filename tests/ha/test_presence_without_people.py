"""With no people chosen any more, the house is home, not stuck on far (2.7.4rc1)."""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant

from custom_components.advanced_climate.const import PRESENCE_FAR, PRESENCE_HOME
from tests.ha.test_ha_setup import _setup, _tick


async def test_removing_the_people_ends_far(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _setup(hass, freezer)
    await _tick(hass, freezer, 15)
    hass.states.async_set("person.andrei", "not_home")
    await _tick(hass, freezer, 11 * 60)
    assert entry.runtime_data.presence.current == PRESENCE_FAR
    # The people are removed from the settings (the integration reloads).
    hass.config_entries.async_update_entry(entry, options={**entry.options, "persons": []})
    await hass.async_block_till_done()
    await _tick(hass, freezer, 15)
    assert entry.runtime_data.presence.current == PRESENCE_HOME
    # And it stays home after a restart of the integration.
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    await _tick(hass, freezer, 15)
    assert entry.runtime_data.presence.current == PRESENCE_HOME
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_people_unknown_for_a_while_keep_what_was_known(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _setup(hass, freezer)
    await _tick(hass, freezer, 15)
    hass.states.async_set("person.andrei", "not_home")
    await _tick(hass, freezer, 11 * 60)
    assert entry.runtime_data.presence.current == PRESENCE_FAR
    # A person still chosen but unavailable: far is kept, as before.
    hass.states.async_set("person.andrei", "unavailable")
    await _tick(hass, freezer, 15 * 60)
    assert entry.runtime_data.presence.current == PRESENCE_FAR
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
