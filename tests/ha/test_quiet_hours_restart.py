"""An alert held by the quiet hours over a restart is not lost (2.7.3rc18)."""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_mock_service

from tests.ha.test_ha_setup import _alert_house, _tick

WINDOW = "Bedroom: A window has been open for more than 30 min."


async def test_an_alert_held_over_a_restart_is_sent_when_it_applies_again(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    phone = async_mock_service(hass, "notify", "mobile_app_phone")
    entry, house, room = await _alert_house(
        hass,
        freezer,
        notify_warning=["notify.mobile_app_phone"],
        quiet_start="11:00:00",
        quiet_end="13:00:00",
    )
    # 12:00 local: quiet, the alert is held.
    house.notify("win", "x", code="window_long", params={"minutes": 30}, room=room.id)
    await hass.async_block_till_done()
    assert not phone
    # As after a restart: what was held and when it was noted are read back, but
    # the alert is not known again yet when the quiet hours end.
    saved = house.notifier.as_dict()
    house.notifier.active.pop("win")
    house.notifier.sent_at.clear()
    house.notifier.deferred.clear()
    house.notifier.load(saved, dt_util.utcnow())
    await _tick(hass, freezer, 3600 + 60)  # 13:01: the held alert is dropped
    await hass.async_block_till_done()
    assert not phone
    # It applies again: now it is sent.
    house.notify("win", "x", code="window_long", params={"minutes": 30}, room=room.id)
    await hass.async_block_till_done()
    assert [c.data["message"] for c in phone] == [WINDOW]
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_an_alert_that_ended_in_the_quiet_hours_stays_untold(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    phone = async_mock_service(hass, "notify", "mobile_app_phone")
    entry, house, room = await _alert_house(
        hass,
        freezer,
        notify_warning=["notify.mobile_app_phone"],
        quiet_start="11:00:00",
        quiet_end="13:00:00",
    )
    house.notify("win", "x", code="window_long", params={"minutes": 30}, room=room.id)
    house.clear_alert("win")
    await _tick(hass, freezer, 3600 + 60)
    await hass.async_block_till_done()
    assert not phone
    assert await hass.config_entries.async_unload(entry.entry_id)
