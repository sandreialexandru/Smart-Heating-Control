"""Set up a house with a relay room and check the control loop."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import Context, CoreState, HomeAssistant, State, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.advanced_climate.const import DOMAIN, SUBENTRY_ROOM


async def _setup(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    house_options: dict | None = None,
    **extra: object,
) -> MockConfigEntry:
    await hass.config.async_set_time_zone("Europe/Bucharest")
    # Monday 12:00 local time.
    freezer.move_to("2026-10-12 09:00:00+00:00")
    assert await async_setup_component(hass, "input_boolean", {"input_boolean": {"heater": {}}})
    hass.states.async_set("sensor.room_temp", "18.0", {"unit_of_measurement": "°C"})
    hass.states.async_set("person.andrei", "home")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Home",
        options={"persons": ["person.andrei"], "nearby_zones": [], **(house_options or {})},
        subentries_data=[
            {
                "data": {
                    "source": "switch",
                    "switches": ["input_boolean.heater"],
                    "temperature_sensors": ["sensor.room_temp"],
                    "min_on_minutes": 0,
                    "min_off_minutes": 0,
                    **extra,
                },
                "subentry_type": SUBENTRY_ROOM,
                "title": "Bedroom",
                "unique_id": None,
            }
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _tick(hass: HomeAssistant, freezer: FrozenDateTimeFactory, seconds: float) -> None:
    # Let the listeners of earlier state changes run first: on older Home Assistant
    # versions they run only now, and a timer they start must count from before the tick.
    await hass.async_block_till_done()
    freezer.tick(timedelta(seconds=seconds))
    async_fire_time_changed(hass, dt_util.utcnow())
    # The periodic evaluation runs as a background task: waited for too.
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_relay_room(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """The relay follows the schedule, presence and mode."""
    entry = await _setup(hass, freezer)
    assert hass.states.get("sensor.bedroom_decision").state == "starting"

    await _tick(hass, freezer, 15)
    decision = hass.states.get("sensor.bedroom_decision")
    assert decision.state == "schedule"
    assert decision.attributes["preset"] == "home"
    assert hass.states.get("sensor.bedroom_target_temperature").state == "21.0"
    # The reason for the card, in its language.
    assert decision.attributes["reason_key"] == "schedule"
    assert decision.attributes["reason_params"] == {"preset": "home"}
    assert hass.states.get("input_boolean.heater").state == "on"
    assert hass.states.get("sensor.home_presence").state == "home"
    # Nothing learned yet: no cooling rate.
    assert hass.states.get("sensor.bedroom_cooling_rate").state == "unknown"
    # Heating: 60 minutes per degree until the model is learned.
    heating = hass.states.get("sensor.bedroom_heating_rate")
    assert float(heating.state) == 60.0
    assert heating.attributes["unit_of_measurement"] == "min/°C"
    assert heating.attributes["learned"] is False
    assert heating.attributes["inertia_minutes"] == 0
    assert heating.attributes["hours_needed"] == 4.0
    # The model for the card's prediction: only once learned.
    assert heating.attributes["model"] is None
    assert heating.attributes["weather_curve"] == 0.0

    # The learning can be reset from its button.
    room = next(iter(entry.runtime_data.rooms.values()))
    room.learner.heat_windows = room.learner.idle_windows = 20.0
    room.learner._model = None
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.bedroom_reset_learning"}, blocking=True
    )
    await hass.async_block_till_done()
    assert room.learner.heat_windows == 0.0
    assert room.learner.idle_windows == 0.0
    assert hass.states.get("sensor.bedroom_decision").attributes["entities"]["reset_learning"] == (
        "button.bedroom_reset_learning"
    )

    # Warm room: the relay turns off.
    hass.states.async_set("sensor.room_temp", "21.5", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 5)
    assert hass.states.get("input_boolean.heater").state == "off"

    # Summer mode.
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.home_mode", "option": "summer"},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert hass.states.get("sensor.bedroom_decision").state == "summer"

    # Service: manual temperature for one hour.
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.home_mode", "option": "auto"},
        blocking=True,
    )
    await hass.services.async_call(
        DOMAIN,
        "set_override",
        {"room": "Bedroom", "temperature": 23, "duration_hours": 1},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert hass.states.get("sensor.bedroom_decision").state == "manual_override"
    assert hass.states.get("binary_sensor.bedroom_manual_change").state == "on"

    await hass.services.async_call(DOMAIN, "clear_override", {"room": "Bedroom"}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.bedroom_decision").state == "schedule"

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_relay_off_at_the_maximum_in_a_pause(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A relay left on by a pause is turned off at the maximum (25 °C by default)."""
    entry = await _setup(hass, freezer)
    await _tick(hass, freezer, 15)
    assert hass.states.get("input_boolean.heater").state == "on"  # 18 °C, home 21 °C
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": "switch.home_pause"}, blocking=True
    )
    await hass.async_block_till_done()
    assert hass.states.get("input_boolean.heater").state == "on"  # the pause sends nothing
    hass.states.async_set("sensor.room_temp", "30.0", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 15)
    assert hass.states.get("sensor.bedroom_decision").state == "maximum_temperature"
    assert hass.states.get("input_boolean.heater").state == "off"
    # Below the maximum: the pause again, the relay is not turned on to heat back up.
    hass.states.async_set("sensor.room_temp", "24.0", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 15)
    assert hass.states.get("sensor.bedroom_decision").state == "pause"
    assert hass.states.get("input_boolean.heater").state == "off"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_relay_switched_off_by_hand_in_the_band_stays_off(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Inside the hysteresis band the real relay state is kept (switched off by hand)."""
    hass.states.async_set("binary_sensor.window", "off")
    entry = await _setup(hass, freezer, window_sensors=["binary_sensor.window"])
    await _tick(hass, freezer, 15)
    assert hass.states.get("input_boolean.heater").state == "on"
    # Window open: frost protection 7 °C; the room at 7.2 °C is inside the
    # 0.3 °C band (6.7-7.3 °C), so the relay neither has to start nor stop.
    hass.states.async_set("sensor.room_temp", "7.2", {"unit_of_measurement": "°C"})
    await _window(hass, freezer, "on")
    assert hass.states.get("sensor.bedroom_decision").state == "window_open"
    await hass.services.async_call(
        "input_boolean", "turn_off", {"entity_id": "input_boolean.heater"}, blocking=True
    )
    await _tick(hass, freezer, 60)
    assert hass.states.get("input_boolean.heater").state == "off"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_relay_switches_when_the_minimum_time_ends(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The relay is evaluated again when its minimum on time ends, not at the next periodic check."""
    entry = await _setup(
        hass, freezer, house_options={"reevaluation_minutes": 60}, min_on_minutes=10
    )
    await _tick(hass, freezer, 15)
    assert hass.states.get("input_boolean.heater").state == "on"
    # Warm right away: it has to stay on for the 10 minutes.
    hass.states.async_set("sensor.room_temp", "23.0", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 15)
    assert hass.states.get("input_boolean.heater").state == "on"
    # 10 minutes after it was turned on (well before the 60 min periodic check).
    await _tick(hass, freezer, 10 * 60 - 15 + 2)
    assert hass.states.get("input_boolean.heater").state == "off"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_weather_options_without_an_outdoor_source(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Saved weather options without a source: the automatic season stays on, with an alert."""
    entry = await _setup(
        hass, freezer, house_options={"season_mode": "auto", "cutoff_enabled": True}
    )
    house = entry.runtime_data
    house.outdoor.season_active = False  # e.g. saved in summer, before the sensor was removed
    await _tick(hass, freezer, 15)
    assert house.season_active
    assert hass.states.get("sensor.bedroom_decision").state == "schedule"
    alert = house.active_alerts["weather_without_source"]
    assert alert["code"] == "weather_without_source"
    assert alert["params"]["features"] == ["cutoff", "season_auto"]
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_outdoor_source_unavailable_alert(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The alert follows the outdoor temperature itself, not the state of one entity."""
    hass.states.async_set("sensor.outdoor", "5.0", {"unit_of_measurement": "°C"})
    hass.states.async_set("weather.home", "cloudy", {"temperature": 6.0, "temperature_unit": "°C"})
    entry = await _setup(
        hass, freezer, house_options={"outdoor_sensor": "sensor.outdoor", "weather": "weather.home"}
    )
    house = entry.runtime_data
    await _tick(hass, freezer, 15)
    # The sensor fails, the weather entity still gives 6 °C: no alert.
    hass.states.async_set("sensor.outdoor", "unavailable")
    await _tick(hass, freezer, 16 * 60)  # longer than the default alert time of 15 min
    assert house.outdoor_temperature() == 6.0
    assert "unavailable_outdoor" not in house.active_alerts
    # The weather entity is available but has no temperature: nothing gives one.
    hass.states.async_set("weather.home", "cloudy", {"temperature_unit": "°C"})
    await _tick(hass, freezer, 60)
    assert "unavailable_outdoor" not in house.active_alerts
    await _tick(hass, freezer, 15 * 60)
    alert = house.active_alerts["unavailable_outdoor"]
    assert alert["code"] == "outdoor_unavailable"
    assert alert["params"]["entities"] == ["sensor.outdoor", "weather.home"]
    # The sensor reports again: the alert goes.
    hass.states.async_set("sensor.outdoor", "6.5", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 15)
    assert "unavailable_outdoor" not in house.active_alerts
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_levels_from_room_settings(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Temperatures chosen in the room settings are used and shown as numbers."""
    entry = await _setup(hass, freezer, levels={"home": 22.5, "sleep": 18.5})
    await _tick(hass, freezer, 15)
    assert hass.states.get("sensor.bedroom_target_temperature").state == "22.5"
    assert hass.states.get("number.bedroom_level_home").state == "22.5"
    decision = hass.states.get("sensor.bedroom_decision")
    assert decision.attributes["device_levels"] == []
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_set_schedule_service(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """The card saves schedules through the service."""
    entry = await _setup(hass, freezer)
    await _tick(hass, freezer, 15)
    seen: list[str] = []
    hass.bus.async_listen(
        "state_changed",
        lambda event: (
            seen.append(event.data["new_state"].state)
            if event.data["entity_id"] == "sensor.bedroom_decision" and event.data["new_state"]
            else None
        ),
    )
    await hass.services.async_call(
        DOMAIN,
        "set_schedule",
        {"room": "Bedroom", "profiles": {"workday": [{"time": "00:00", "preset": "eco"}]}},
        blocking=True,
    )
    await hass.async_block_till_done()
    subentry = next(iter(entry.subentries.values()))
    assert subentry.data["schedule"] == "workday: 00:00 eco"
    await _tick(hass, freezer, 15)
    assert hass.states.get("sensor.bedroom_decision").attributes["preset"] == "eco"
    # Saving a schedule does not reload the integration.
    assert "unavailable" not in seen
    # The profile select of earlier versions is gone.
    assert hass.states.get("select.bedroom_profile") is None

    # Days and on / off of the profiles: Monday has no active profile -> frost.
    await hass.services.async_call(
        DOMAIN,
        "set_schedule",
        {
            "room": "Bedroom",
            "profiles": {
                "workday": [{"time": "00:00", "preset": "home"}],
                "weekend": [{"time": "00:00", "preset": "sleep"}],
            },
            "profile_days": {
                "workday": {"days": ["tue", "wed", "thu", "fri"], "enabled": True},
                "weekend": {"days": "weekend", "enabled": True},
            },
        },
        blocking=True,
    )
    await hass.async_block_till_done()
    await _tick(hass, freezer, 15)
    decision = hass.states.get("sensor.bedroom_decision")
    assert decision.attributes["reason_key"] == "no_profile"
    assert decision.attributes["profile"] is None
    assert decision.attributes["profile_days"]["workday"]["days"] == ["tue", "wed", "thu", "fri"]
    assert decision.attributes["next_preset"] == "home"
    gap = [a for a in decision.attributes["alerts"] if a.get("code") == "schedule_gap"]
    # The coming Mondays (today and the next one) by date.
    assert gap and gap[0]["params"]["days"] == ["mon", "mon"]
    assert gap[0]["params"]["dates"] == ["2026-10-12", "2026-10-19"]
    # Profiles on for the same days are refused.
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "set_schedule",
            {
                "room": "Bedroom",
                "profiles": {
                    "workday": [{"time": "00:00", "preset": "home"}],
                    "weekend": [{"time": "00:00", "preset": "sleep"}],
                },
                "profile_days": {
                    "workday": {"days": "all", "enabled": True},
                    "weekend": {"days": "weekend", "enabled": True},
                },
            },
            blocking=True,
        )
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_card_resource(hass: HomeAssistant) -> None:
    """The card is added to (and kept up to date in) the dashboard resources."""
    from custom_components.advanced_climate.const import CARD_URL
    from custom_components.advanced_climate.frontend import (
        async_ensure_lovelace_resource,
        async_remove_lovelace_resource,
        lovelace_resources,
    )

    assert await async_setup_component(hass, "lovelace", {})
    resources = lovelace_resources(hass)
    assert resources is not None
    assert await async_ensure_lovelace_resource(hass, f"{CARD_URL}?v=1.0.0")
    assert await async_ensure_lovelace_resource(hass, f"{CARD_URL}?v=1.1.1")
    mine = [i for i in resources.async_items() if i["url"].startswith(CARD_URL)]
    assert len(mine) == 1
    assert mine[0]["url"] == f"{CARD_URL}?v=1.1.1"
    assert mine[0]["type"] == "module"
    await async_remove_lovelace_resource(hass)
    assert not [i for i in resources.async_items() if i["url"].startswith(CARD_URL)]


async def test_card_resource_back_with_a_new_house_after_the_last_one_deleted(
    hass: HomeAssistant,
) -> None:
    """The last house deleted takes the card off the resources; a new house puts it back (#25).

    Before, the card was taken off and not put back until Home Assistant restarted:
    "Custom element doesn't exist: smart-heating-control-card".
    """
    from unittest.mock import AsyncMock, MagicMock

    from custom_components.advanced_climate import frontend
    from custom_components.advanced_climate.const import CARD_URL

    assert await async_setup_component(hass, "lovelace", {})
    resources = frontend.lovelace_resources(hass)
    hass.http = MagicMock()
    hass.http.async_register_static_paths = AsyncMock()

    def mine() -> list:
        return [i for i in resources.async_items() if i["url"].startswith(CARD_URL)]

    await frontend.async_register_card(hass)
    assert len(mine()) == 1
    await frontend.async_remove_lovelace_resource(hass)
    assert not mine()
    await frontend.async_register_card(hass)
    assert len(mine()) == 1
    # Served once per start of Home Assistant.
    assert hass.http.async_register_static_paths.call_count == 1
    hass.data.pop(f"{DOMAIN}_card_registered")


async def test_card_modules_served_under_the_version(hass: HomeAssistant) -> None:
    """The card file is served as before, its modules from a folder of the version."""
    import json
    from unittest.mock import AsyncMock, MagicMock

    from custom_components.advanced_climate import frontend
    from custom_components.advanced_climate.const import CARD_URL

    version = json.loads(frontend.MANIFEST.read_text())["version"]
    hass.http = MagicMock()
    hass.http.async_register_static_paths = AsyncMock()
    await frontend.async_register_card(hass)
    paths = hass.http.async_register_static_paths.call_args.args[0]
    served = {p.url_path: (p.path, p.cache_headers) for p in paths}
    assert served == {
        CARD_URL: (str(frontend.CARD_FILE), False),
        f"/{DOMAIN}/{version}/shc": (str(frontend.CARD_MODULES), True),
    }
    # The card file imports from that folder.
    assert f'"/{DOMAIN}/{version}/shc/card.js"' in frontend.CARD_FILE.read_text()
    assert (frontend.CARD_MODULES / "card.js").is_file()
    hass.data.pop(f"{DOMAIN}_card_registered")


async def test_panel_in_the_sidebar_until_the_last_house_is_deleted(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The SHC panel is in the sidebar for every user, from the folder of the version."""
    import json
    from unittest.mock import patch

    from custom_components.advanced_climate import frontend as shc_frontend
    from custom_components.advanced_climate.const import PANEL_URL

    panels: dict = {}

    def register(hass: HomeAssistant, **kwargs: object) -> None:
        hass.data.setdefault("frontend_panels", {})[kwargs["frontend_url_path"]] = kwargs
        panels.update(kwargs)

    def remove(hass: HomeAssistant, path: str, **_kwargs: object) -> None:
        hass.data["frontend_panels"].pop(path)

    version = json.loads(shc_frontend.MANIFEST.read_text())["version"]
    with (
        patch("homeassistant.components.frontend.async_register_built_in_panel", register),
        patch("homeassistant.components.frontend.async_remove_panel", remove),
    ):
        entry = await _setup(hass, freezer)
        assert panels["frontend_url_path"] == PANEL_URL
        assert panels["sidebar_title"] == "SHC"
        assert panels["sidebar_icon"] == "mdi:radiator"
        assert panels["require_admin"] is False
        custom = panels["config"]["_panel_custom"]
        assert custom["name"] == "shc-panel"
        assert custom["module_url"] == f"/{DOMAIN}/{version}/shc/panel.js"
        assert (shc_frontend.CARD_MODULES / "panel.js").is_file()
        assert await hass.config_entries.async_remove(entry.entry_id)
        await hass.async_block_till_done()
        assert PANEL_URL not in hass.data["frontend_panels"]


async def test_history_of_the_decisions_and_alerts(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The panel reads every decision of the rooms and every alert with its start and end."""
    entry = await _setup(hass, freezer)
    house = entry.runtime_data
    room = next(iter(house.rooms.values()))
    notifier = house.notifier
    params = {"entity": "climate.trv", "minutes": 15}
    notifier.notify("dev", "Unavailable", code="device_unavailable", params=params, room=room.id)
    freezer.tick(600)
    # Told again while it applies: the same line, with the values of now.
    notifier.notify(
        "dev",
        "Unavailable",
        code="device_unavailable",
        params={**params, "minutes": 25},
        room=room.id,
    )
    freezer.tick(600)
    notifier.clear("dev")
    notifier.notify("dev", "Unavailable", code="device_unavailable", params=params, room=room.id)

    # The command, registered and answered (called directly: the frozen clock
    # would make the login of a websocket client fail).
    from custom_components.advanced_climate.websocket import HISTORY, ws_history

    assert HISTORY in hass.data["websocket_api"]
    sent: dict = {}

    class Connection:
        def send_result(self, msg_id: int, result: dict) -> None:
            sent.update(id=msg_id, result=result)

    ws_history(hass, Connection(), {"id": 1, "type": HISTORY})
    assert sent["id"] == 1
    (result,) = sent["result"]["houses"]
    assert result["entry_id"] == entry.entry_id
    first, second = result["alerts"]
    assert first["code"] == "device_unavailable" and first["room"] == room.id
    assert first["params"]["minutes"] == 25
    assert first["end"] is not None and second["end"] is None
    (rooms,) = result["rooms"]
    assert rooms["room_id"] == room.id
    assert len(rooms["decisions"]) == len(room.decisions)
    # A logged decision: its reason as a key and values, the temperatures in the unit.
    room.decisions.append(
        {
            "time": "2026-10-12T09:30:00+00:00",
            "rule": "manual_override",
            "target": {"kind": "temperature", "preset": None, "temperature": 22.5},
            "description": "Manual change: 22.5 °C",
            "key": "manual_override",
            "params": {"temperature": 22.5},
        }
    )
    ws_history(hass, Connection(), {"id": 2, "type": HISTORY})
    last = sent["result"]["houses"][0]["rooms"][0]["decisions"][-1]
    assert last["rule"] == "manual_override" and last["reason_key"] == "manual_override"
    assert last["reason_params"] == {"temperature": 22.5}
    assert last["target"]["temperature"] == 22.5
    # How the optimal starts ended: in the history, and kept over a restart.
    done = {"at": "2026-10-12T05:00:00+00:00", "preset": "home", "started": "x", "offset": -12}
    room.preheats.results.append(done)
    ws_history(hass, Connection(), {"id": 3, "type": HISTORY})
    assert sent["result"]["houses"][0]["rooms"][0]["preheats"] == [done]
    assert house._data_to_save()["rooms"][room.id]["preheats"] == [done]

    # Kept over a restart: an alert still open then ends at the restart.
    saved = house._data_to_save()["house"]["alert_journal"]
    assert len(saved) == 2
    notifier.journal.clear()
    notifier.load_journal(saved, dt_util.utcnow())
    assert notifier.journal[-1]["end"] is not None and notifier.journal[-1]["restart"] is True
    assert "restart" not in notifier.journal[0]


async def test_panel_commands_with_two_houses(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Two houses, each with a Bedroom: the week and the history give each house its own rooms."""
    from custom_components.advanced_climate.websocket import HISTORY, WEEK, ws_history, ws_week

    first = await _setup(hass, freezer)
    hass.states.async_set(
        "climate.cabin",
        "heat",
        {
            "hvac_modes": ["heat", "off"],
            "current_temperature": 17.0,
            "temperature": 17.0,
            "min_temp": 5.0,
            "max_temp": 30.0,
        },
    )
    async_mock_service(hass, "climate", "set_temperature")
    async_mock_service(hass, "climate", "set_hvac_mode")
    second = MockConfigEntry(
        domain=DOMAIN,
        title="Cabin",
        options={"persons": ["person.andrei"], "nearby_zones": []},
        subentries_data=[
            {
                "data": {"source": "climate", "climates": ["climate.cabin"]},
                "subentry_type": SUBENTRY_ROOM,
                "title": "Bedroom",
                "unique_id": None,
            }
        ],
    )
    second.add_to_hass(hass)
    assert await hass.config_entries.async_setup(second.entry_id)
    await hass.async_block_till_done()
    sent: dict = {}

    class Connection:
        def send_result(self, msg_id: int, result: dict) -> None:
            sent.update(id=msg_id, result=result)

    def rooms_of(result: dict) -> dict[str, list[tuple[str, str]]]:
        return {
            h["entry_id"]: [(r["room_id"], r["name"]) for r in h["rooms"]] for h in result["houses"]
        }

    expected = {
        entry.entry_id: [(room.id, "Bedroom") for room in entry.runtime_data.rooms.values()]
        for entry in (first, second)
    }
    ws_week(hass, Connection(), {"id": 1, "type": WEEK})
    week = sent["result"]
    assert [h["name"] for h in week["houses"]] == ["Home", "Cabin"]
    assert rooms_of(week) == expected
    assert all(len(h["days"]) == 7 for h in week["houses"])
    ws_history(hass, Connection(), {"id": 2, "type": HISTORY})
    assert rooms_of(sent["result"]) == expected
    # The two rooms are two rooms, even with the same name.
    ids = [room_id for rooms in expected.values() for room_id, _ in rooms]
    assert len(set(ids)) == 2
    await hass.config_entries.async_unload(second.entry_id)
    await hass.config_entries.async_unload(first.entry_id)
    await hass.async_block_till_done()


async def test_week_of_the_schedule_with_holidays_calendar_and_vacation(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The panel reads the next 7 days as the rooms will run them."""
    from custom_components.advanced_climate.websocket import WEEK, ws_week

    entry = await _setup(hass, freezer)
    house = entry.runtime_data
    room = next(iter(house.rooms.values()))
    zone = dt_util.get_default_time_zone()
    # Tuesday a holiday (the Workday integration), Wednesday eco from a calendar
    # event 10:00-14:00, Thursday the profile "weekend" from a calendar event,
    # a vacation from Friday 08:00 to Saturday 20:00.
    house.workday_cache["2026-10-13"] = False
    house.calendar_events = [
        (datetime(2026, 10, 14, 10, tzinfo=zone), datetime(2026, 10, 14, 14, tzinfo=zone), "Eco"),
        (datetime(2026, 10, 15, 0, tzinfo=zone), datetime(2026, 10, 16, 0, tzinfo=zone), "weekend"),
        (datetime(2026, 10, 30, 0, tzinfo=zone), datetime(2026, 10, 31, 0, tzinfo=zone), "eco"),
    ]
    house.vacation_start = datetime(2026, 10, 16, 8, tzinfo=zone)
    house.vacation_end = datetime(2026, 10, 17, 20, tzinfo=zone)

    assert WEEK in hass.data["websocket_api"]
    sent: dict = {}

    class Connection:
        def send_result(self, msg_id: int, result: dict) -> None:
            sent.update(id=msg_id, result=result)

    ws_week(hass, Connection(), {"id": 3, "type": WEEK})
    (result,) = sent["result"]["houses"]
    days = result["days"]
    assert [d["date"] for d in days][:2] == ["2026-10-12", "2026-10-13"] and len(days) == 7
    assert [d["workday"] for d in days] == [True, False, True, True, True, False, False]
    # Only the events of these 7 days.
    assert [e["summary"] for e in result["events"]] == ["Eco", "weekend"]
    assert result["vacation"]["preset"] == "away"
    assert result["vacation"]["end"] == house.vacation_end.isoformat()
    (rooms,) = result["rooms"]
    assert rooms["editable"] is True and rooms["room_id"] == room.id
    profiles = [(p["profile"], p["forced"]) for p in rooms["profiles"]]
    assert profiles[:5] == [
        ("workday", False),
        ("weekend", False),  # the holiday
        ("workday", False),
        ("weekend", True),  # from the calendar
        ("workday", False),
    ]
    assert profiles[5:] == [("weekend", False), ("weekend", False)]
    # The changes: from the start of today, the holiday wakes at 08:00 (weekend).
    changes = rooms["changes"]
    assert changes[0] == {"at": "2026-10-12T00:00:00+03:00", "preset": "sleep"}
    assert {"at": "2026-10-13T08:00:00+03:00", "preset": "home"} in changes
    assert {"at": "2026-10-13T06:00:00+03:00", "preset": "home"} not in changes
    # The calendar event titled with a level, with that level.
    assert rooms["levels"] == [
        {
            "start": "2026-10-14T10:00:00+03:00",
            "end": "2026-10-14T14:00:00+03:00",
            "preset": "eco",
            "summary": "Eco",
        }
    ]
    assert result["vacation"]["guests"] is False

    # A room whose schedule cannot be computed is told so; the command still answers.
    def broken(*_args: object) -> None:
        raise ValueError("broken")

    room.schedule.upcoming = broken
    ws_week(hass, Connection(), {"id": 4, "type": WEEK})
    (rooms,) = sent["result"]["houses"][0]["rooms"]
    assert rooms == {"room_id": room.id, "name": room.name, "editable": True, "failed": True}


async def test_card_resource_moved_after_the_rename(hass: HomeAssistant) -> None:
    """The resource of the card before the rename is moved to the new URL."""
    from custom_components.advanced_climate.const import CARD_URL, LEGACY_CARD_URL
    from custom_components.advanced_climate.frontend import (
        async_ensure_lovelace_resource,
        async_remove_lovelace_resource,
        lovelace_resources,
    )

    assert await async_setup_component(hass, "lovelace", {})
    resources = lovelace_resources(hass)
    await resources.async_load()
    resources.loaded = True
    await resources.async_create_item({"res_type": "module", "url": f"{LEGACY_CARD_URL}?v=2.3.4"})
    assert await async_ensure_lovelace_resource(hass, f"{CARD_URL}?v=2.3.5")
    urls = [i["url"] for i in resources.async_items()]
    assert urls == [f"{CARD_URL}?v=2.3.5"]
    await async_remove_lovelace_resource(hass)
    assert not list(resources.async_items())


async def test_fahrenheit_house(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """A house in °F: sensors, levels, card attributes and services use °F; values kept in °C."""
    await hass.config.async_set_time_zone("Europe/Bucharest")
    freezer.move_to("2026-10-12 09:00:00+00:00")
    assert await async_setup_component(hass, "input_boolean", {"input_boolean": {"heater": {}}})
    # 64.4 °F = 18 °C
    hass.states.async_set("sensor.room_temp", "64.4", {"unit_of_measurement": "°F"})
    hass.states.async_set("person.andrei", "home")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Home",
        options={
            "persons": ["person.andrei"],
            "nearby_zones": [],
            "temperature_unit": "fahrenheit",
        },
        subentries_data=[
            {
                "data": {
                    "source": "switch",
                    "switches": ["input_boolean.heater"],
                    "temperature_sensors": ["sensor.room_temp"],
                    "min_on_minutes": 0,
                    "min_off_minutes": 0,
                },
                "subentry_type": SUBENTRY_ROOM,
                "title": "Bedroom",
                "unique_id": None,
            }
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await _tick(hass, freezer, 15)

    decision = hass.states.get("sensor.bedroom_decision")
    assert decision.attributes["temperature_unit"] == "°F"
    assert decision.attributes["current_temperature"] == 64.4
    # Level home = 21 °C = 69.8 °F
    assert decision.attributes["target_temperature"] == 69.8
    assert decision.attributes["levels"]["home"] == 69.8
    target = hass.states.get("sensor.bedroom_target_temperature")
    assert target.attributes["unit_of_measurement"] == "°F"
    assert float(target.state) == 69.8
    assert hass.states.get("input_boolean.heater").state == "on"
    level = hass.states.get("number.bedroom_level_home")
    assert level.attributes["unit_of_measurement"] == "°F"
    assert float(level.state) == 69.8

    # A manual temperature is given in °F.
    await hass.services.async_call(
        DOMAIN,
        "set_override",
        {"room": "Bedroom", "temperature": 72, "duration_hours": 1},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert hass.states.get("sensor.bedroom_decision").attributes["target_temperature"] == 72.0

    # Setting a level in °F stores it in °C.
    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": "number.bedroom_level_home", "value": 71.6},
        blocking=True,
    )
    await hass.async_block_till_done()
    room = entry.runtime_data.rooms[next(iter(entry.subentries))]
    assert round(room.levels["home"], 2) == 22.0
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_late_device_report_is_not_manual(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A TRV that confirms a command later (new context) is not a manual change."""
    await hass.config.async_set_time_zone("Europe/Bucharest")
    freezer.move_to("2026-10-12 09:00:00+00:00")
    calls = async_mock_service(hass, "climate", "set_temperature")
    trv = {
        "hvac_modes": ["heat", "off"],
        "current_temperature": 18.0,
        "temperature": 17.0,
        "target_temp_step": 0.5,
    }
    hass.states.async_set("climate.trv", "heat", trv)
    hass.states.async_set("person.andrei", "home")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Home",
        options={"persons": ["person.andrei"], "nearby_zones": []},
        subentries_data=[
            {
                "data": {
                    "source": "climate",
                    "climates": ["climate.trv"],
                    "command_mode": "temperature",
                },
                "subentry_type": SUBENTRY_ROOM,
                "title": "Office",
                "unique_id": None,
            }
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await _tick(hass, freezer, 15)
    assert calls and calls[-1].data["temperature"] == 21.0

    # The device reports the new set point a minute later, with its own context.
    await _tick(hass, freezer, 60)
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 21.0}, context=Context())
    await _tick(hass, freezer, 5)
    assert hass.states.get("binary_sensor.office_manual_change").state == "off"
    assert hass.states.get("sensor.office_decision").state == "schedule"

    # A person changes it: respected.
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 23.0}, context=Context())
    await _tick(hass, freezer, 5)
    assert hass.states.get("binary_sensor.office_manual_change").state == "on"

    # Back to the value the integration sent before: still a person's change.
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 21.0}, context=Context())
    await _tick(hass, freezer, 5)
    override = hass.states.get("binary_sensor.office_manual_change").attributes
    assert override["description"] == "21.0 °C"

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_vacation_end_only_and_preheat(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Only an end date starts the vacation now; before the end the schedule applies."""
    entry = await _setup(hass, freezer)
    # Automatic vacation after 1 h far away must not block the preheating.
    entry.runtime_data.options["auto_vacation_hours"] = 1.0
    await _tick(hass, freezer, 15)
    hass.states.async_set("person.andrei", "not_home")
    await _tick(hass, freezer, 11 * 60)
    assert hass.states.get("sensor.home_presence").state == "far"

    end = dt_util.now() + timedelta(hours=10)
    await hass.services.async_call(DOMAIN, "set_vacation", {"end": end}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.bedroom_decision").state == "vacation"
    # The card plans away until the preheating starts (4 h before the end).
    hold = hass.states.get("sensor.bedroom_decision").attributes["hold_until"]
    assert dt_util.parse_datetime(hold) == dt_util.as_utc(end) - timedelta(hours=4)

    # 4 h before the end (default): the schedule, although nobody is near.
    await _tick(hass, freezer, 6 * 3600 + 60)
    decision = hass.states.get("sensor.bedroom_decision")
    assert decision.state == "schedule", decision.attributes["reason"]
    assert "preheating" in decision.attributes["reason"]
    assert hass.states.get("sensor.home_presence").attributes["vacation_preheating"] is True

    # After the end, still far away for hours: the automatic vacation again.
    await _tick(hass, freezer, 4 * 3600)
    assert hass.states.get("sensor.bedroom_decision").state == "vacation"

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_saved_outdoor_values_dropped_without_source(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, hass_storage: dict
) -> None:
    """Without an outdoor sensor or weather the saved outdoor values are not used."""
    entry_id = "house_without_outdoor"
    hass_storage[f"{DOMAIN}.{entry_id}"] = {
        "version": 1,
        "key": f"{DOMAIN}.{entry_id}",
        "data": {
            "house": {
                "outdoor": {
                    "samples": [["2026-10-12T08:00:00+00:00", 5.0]],
                    "daily_means": {"2026-10-11": 5.0},
                    "cutoff_active": True,
                    "season_active": True,
                }
            },
            "rooms": {},
        },
    }
    freezer.move_to("2026-10-12 09:00:00+00:00")
    entry = MockConfigEntry(domain=DOMAIN, title="Home", options={}, entry_id=entry_id)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    house = entry.runtime_data
    assert house.outdoor.latest() is None
    assert house.outdoor.daily_means == {}
    assert house.outdoor.cutoff_active is False
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_heating_counts_only_while_the_heat_source_runs(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A TRV room that asks for heat while the boiler waits for other rooms does not heat."""
    await hass.config.async_set_time_zone("Europe/Bucharest")
    freezer.move_to("2026-10-12 09:00:00+00:00")
    async_mock_service(hass, "climate", "set_temperature")
    assert await async_setup_component(hass, "input_boolean", {"input_boolean": {"boiler": {}}})
    trv = {"hvac_modes": ["heat", "off"], "current_temperature": 18.0, "temperature": 21.0}
    hass.states.async_set("climate.trv", "heat", {**trv, "hvac_action": "heating"})
    hass.states.async_set("person.andrei", "home")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Home",
        options={
            "persons": ["person.andrei"],
            "nearby_zones": [],
            "boiler_entity": "input_boolean.boiler",
            "boiler_min_rooms": 2,  # one room is not enough: the boiler waits
        },
        subentries_data=[
            {
                "data": {
                    "source": "climate",
                    "climates": ["climate.trv"],
                    "command_mode": "temperature",
                },
                "subentry_type": SUBENTRY_ROOM,
                "title": "Office",
                "unique_id": None,
            }
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await _tick(hass, freezer, 15)
    room = next(iter(entry.runtime_data.rooms.values()))
    demand = hass.states.get("binary_sensor.office_heat_demand")
    assert demand.state == "on"
    assert demand.attributes["heating"] is False
    # Not heating: no heat reaches the room in its model.
    assert room.learner.fits[0].q == 0.0
    await _tick(hass, freezer, 1800)
    assert room.runtime_s == 0

    # The heat source runs (paused, so the integration does not switch it off
    # for the missing second room): now the room heats and learns.
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": "switch.home_pause"}, blocking=True
    )
    await hass.services.async_call(
        "input_boolean", "turn_on", {"entity_id": "input_boolean.boiler"}, blocking=True
    )
    await _tick(hass, freezer, 5)
    assert hass.states.get("binary_sensor.office_heat_demand").attributes["heating"] is True
    await _tick(hass, freezer, 60)
    assert room.learner.fits[0].q == 1.0
    await _tick(hass, freezer, 600)
    assert room.runtime_s >= 600

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def _trv_house(hass, freezer, **options):
    """A house with one TRV room and an input_boolean as its heat source."""
    await hass.config.async_set_time_zone("Europe/Bucharest")
    freezer.move_to("2026-10-12 09:00:00+00:00")
    async_mock_service(hass, "climate", "set_temperature")
    assert await async_setup_component(hass, "input_boolean", {"input_boolean": {"boiler": {}}})
    hass.states.async_set("person.andrei", "home")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Home",
        options={
            "persons": ["person.andrei"],
            "nearby_zones": [],
            "boiler_entity": "input_boolean.boiler",
            **options,
        },
        subentries_data=[
            {
                "data": {
                    "source": "climate",
                    "climates": ["climate.trv"],
                    "command_mode": "temperature",
                },
                "subentry_type": SUBENTRY_ROOM,
                "title": "Office",
                "unique_id": None,
            }
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_frost_protection_starts_the_heat_source(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Frost protection starts the heat source alone, also while paused."""
    cold = {"hvac_modes": ["heat", "off"], "current_temperature": 5.0, "temperature": 7.0}
    hass.states.async_set("climate.trv", "heat", {**cold, "hvac_action": "heating"})
    entry = await _trv_house(hass, freezer, boiler_min_rooms=2)
    await hass.services.async_call(
        "select", "select_option", {"entity_id": "select.home_mode", "option": "off"}, blocking=True
    )
    await _tick(hass, freezer, 15)
    # One room is fewer than the rooms needed, but it is in frost protection.
    assert hass.states.get("input_boolean.boiler").state == "on"

    # Warm again: the heat source stops.
    hass.states.async_set(
        "climate.trv", "heat", {**cold, "current_temperature": 8.0, "hvac_action": "idle"}
    )
    await _tick(hass, freezer, 600)
    assert hass.states.get("input_boolean.boiler").state == "off"

    # Paused: no commands, except for frost protection.
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": "switch.home_pause"}, blocking=True
    )
    hass.states.async_set("climate.trv", "heat", {**cold, "hvac_action": "heating"})
    await _tick(hass, freezer, 600)
    assert hass.states.get("input_boolean.boiler").state == "on"
    hass.states.async_set(
        "climate.trv", "heat", {**cold, "current_temperature": 8.0, "hvac_action": "idle"}
    )
    await _tick(hass, freezer, 600)
    assert hass.states.get("input_boolean.boiler").state == "off"

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_heat_source_without_minimum_times_by_default(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """By default the heat source has no minimum on / off time: it follows the demand at once."""
    trv = {"hvac_modes": ["heat", "off"], "current_temperature": 18.0, "temperature": 21.0}
    hass.states.async_set("climate.trv", "heat", {**trv, "hvac_action": "heating"})
    entry = await _trv_house(hass, freezer)
    house = entry.runtime_data
    assert house.options["boiler_min_on"] == 0
    assert house.options["boiler_min_off"] == 0
    await _tick(hass, freezer, 15)
    assert hass.states.get("input_boolean.boiler").state == "on"
    # The room reaches its target a few seconds later: the heat source stops at once.
    hass.states.async_set(
        "climate.trv", "heat", {**trv, "current_temperature": 21.0, "hvac_action": "idle"}
    )
    await _tick(hass, freezer, 5)
    assert hass.states.get("input_boolean.boiler").state == "off"
    assert house.source_waiting is None
    # And it starts again at once.
    hass.states.async_set("climate.trv", "heat", {**trv, "hvac_action": "heating"})
    await _tick(hass, freezer, 5)
    assert hass.states.get("input_boolean.boiler").state == "on"

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_frost_start_in_a_pause_survives_a_restart(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A heat source started for frost protection in a pause is stopped after a restart.

    The minimum on time (5 min chosen here; 0 by default) also holds across the restart.
    """
    cold = {"hvac_modes": ["heat", "off"], "current_temperature": 5.0, "temperature": 7.0}
    hass.states.async_set("climate.trv", "heat", {**cold, "hvac_action": "heating"})
    entry = await _trv_house(hass, freezer, boiler_min_on=5, boiler_min_off=5)
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": "switch.home_pause"}, blocking=True
    )
    await _tick(hass, freezer, 15)
    assert hass.states.get("input_boolean.boiler").state == "on"

    # Restart of the integration; meanwhile the room is warm again.
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    hass.states.async_set(
        "climate.trv", "heat", {**cold, "current_temperature": 8.0, "hvac_action": "idle"}
    )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    house = entry.runtime_data
    assert house.paused
    await _tick(hass, freezer, 15)
    # Started 15 s ago (less than the 5 min minimum on time): it waits.
    assert hass.states.get("input_boolean.boiler").state == "on"
    assert house.source_waiting == "min_on"
    # After the minimum on time it is stopped: it was started for frost protection.
    await _tick(hass, freezer, 600)
    assert hass.states.get("input_boolean.boiler").state == "off"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_durations_across_the_dst_change(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A manual change for 2 hours lasts 2 real hours across the end of summer time."""
    entry = await _setup(hass, freezer)
    await _tick(hass, freezer, 15)
    # 02:30 summer time on 25 October 2026; at 04:00 the clock goes back to 03:00.
    freezer.move_to("2026-10-24 23:30:00+00:00")
    await hass.services.async_call(
        DOMAIN,
        "set_override",
        {"room": "Bedroom", "temperature": 23, "duration_hours": 2},
        blocking=True,
    )
    await hass.async_block_till_done()
    until = dt_util.parse_datetime(
        hass.states.get("binary_sensor.bedroom_manual_change").attributes["until"]
    )
    assert dt_util.as_utc(until) == dt_util.parse_datetime("2026-10-25 01:30:00+00:00")
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_service_temperature_within_the_safety_limits(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """set_override keeps a temperature between frost protection and the maximum."""
    entry = await _setup(hass, freezer)
    await _tick(hass, freezer, 15)
    await hass.services.async_call(
        DOMAIN, "set_override", {"room": "Bedroom", "temperature": 35}, blocking=True
    )
    await hass.async_block_till_done()
    room = next(iter(entry.runtime_data.rooms.values()))
    assert room.override["target"]["temperature"] == 25.0  # the default maximum
    decision = hass.states.get("sensor.bedroom_decision")
    assert decision.attributes["max_temperature"] == 25.0
    assert decision.attributes["min_temperature"] == 7.0
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_heat_source_unavailable_alert(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """An unavailable heat source is reported after the configured time."""
    hass.states.async_set(
        "climate.trv",
        "heat",
        {
            "hvac_modes": ["heat", "off"],
            "current_temperature": 20.0,
            "temperature": 21.0,
            "hvac_action": "idle",
        },
    )
    entry = await _trv_house(hass, freezer)
    await _tick(hass, freezer, 15)
    hass.states.async_set("input_boolean.boiler", "unavailable")
    await _tick(hass, freezer, 60)
    house = entry.runtime_data
    assert "unavailable_input_boolean.boiler" not in house.notifier.sent_at
    await _tick(hass, freezer, 16 * 60)
    assert "unavailable_input_boolean.boiler" in house.notifier.sent_at
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_rounded_down_to_the_step_at_the_maximum(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A thermostat never gets more than the maximum because of its own step."""
    trv = {
        "hvac_modes": ["heat", "off"],
        "current_temperature": 18.0,
        "temperature": 17.0,
        "target_temp_step": 0.5,
        "hvac_action": "idle",
    }
    hass.states.async_set("climate.trv", "heat", trv)
    entry = await _trv_house(hass, freezer, max_temp=24.8, boiler_entity=None)
    calls = async_mock_service(hass, "climate", "set_temperature")
    await _tick(hass, freezer, 15)
    room = next(iter(entry.runtime_data.rooms.values()))
    room.levels["home"] = 26.0
    await hass.services.async_call(DOMAIN, "reevaluate", {}, blocking=True)
    await hass.async_block_till_done()
    assert calls[-1].data["temperature"] == 24.5  # 24.8 would become 25.0 on the TRV
    # The valve exercise is meant to go above the maximum: sent as it is.
    state = hass.states.get("climate.trv")
    assert room._device_value(state, 30.0) == 30.0
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_a_level_on_a_tenth_rounded_by_the_thermostat_is_no_manual_change(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """19.8 is sent as it is; a TRV with a step of 0.5 showing 20.0 holds it: no manual
    change, nothing sent again, no alert (#45)."""
    trv = {
        "hvac_modes": ["heat", "off"],
        "current_temperature": 18.0,
        "temperature": 17.0,
        "target_temp_step": 0.5,
        "hvac_action": "idle",
    }
    hass.states.async_set("climate.trv", "heat", trv)
    entry = await _trv_house(hass, freezer, boiler_entity=None)
    calls = async_mock_service(hass, "climate", "set_temperature")
    await _tick(hass, freezer, 15)
    room = next(iter(entry.runtime_data.rooms.values()))
    room.levels["home"] = 19.8
    await hass.services.async_call(DOMAIN, "reevaluate", {}, blocking=True)
    await hass.async_block_till_done()
    assert calls[-1].data["temperature"] == 19.8
    sent = len(calls)
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 20.0})
    await _tick(hass, freezer, 15)
    assert room.override is None
    for _ in range(3):
        await _tick(hass, freezer, 121)  # VERIFY_DELAY is 120 s
    assert len(calls) == sent
    assert not [a for a in room.house.alerts_for(room) if a["code"] == "not_accepted"]
    # Held within half its step; without a step, within 0.05.
    target = room.decision.target
    assert room._holds(State("climate.trv", "heat", {**trv, "temperature": 20.0}), target)
    assert not room._holds(State("climate.trv", "heat", {**trv, "temperature": 20.5}), target)
    plain = {k: v for k, v in trv.items() if k != "target_temp_step"}
    assert not room._holds(State("climate.trv", "heat", {**plain, "temperature": 20.0}), target)
    assert room._holds(State("climate.trv", "heat", {**plain, "temperature": 19.8}), target)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_forecast_cancels_or_triggers_the_cutoff(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The forecast mean of the next hours stops the heating earlier or cancels the stop."""
    freezer.move_to("2026-10-12 09:00:00+00:00")
    hass.states.async_set("weather.home", "sunny", {"temperature": 20.0, "temperature_unit": "°C"})
    start = dt_util.utcnow().replace(minute=0, second=0, microsecond=0)

    def forecast(value: float, warm_hour: datetime | None = None) -> None:
        async_mock_service(
            hass,
            "weather",
            "get_forecasts",
            response={
                "weather.home": {
                    "forecast": [
                        {
                            "datetime": (start + timedelta(hours=h)).isoformat(),
                            "temperature": 30.0
                            if start + timedelta(hours=h) == warm_hour
                            else value,
                        }
                        for h in range(48)
                    ]
                }
            },
            supports_response=SupportsResponse.ONLY,
        )

    forecast(20.0)
    entry = await _setup(
        hass,
        freezer,
        house_options={
            "weather": "weather.home",
            "cutoff_enabled": True,
            "cutoff_temp": 18.0,
            "cutoff_hysteresis": 1.0,
            "cutoff_avg_hours": 1,
            "forecast_enabled": True,
            "forecast_hours": 3,
        },
    )
    house = entry.runtime_data
    await _tick(hass, freezer, 15)
    # Warm measured and warm forecast: off, because of the measured average.
    assert house.cutoff_reason == "measured"
    assert hass.states.get("binary_sensor.home_warm_outside").state == "on"

    # It gets cold: the forecast mean (12 °C) is below the resume temperature
    # (17 °C), so the stop is cancelled while the measured average is still warm.
    forecast(12.0)
    await house._async_refresh_forecast(dt_util.utcnow())
    await _tick(hass, freezer, 15)
    assert house.outdoor.cutoff_active
    assert house.cutoff_reason == "forecast_cold"
    assert hass.states.get("binary_sensor.home_warm_outside").state == "off"
    outdoor = hass.states.get("sensor.home_outdoor_average").attributes
    assert outdoor["cutoff_reason"] == "forecast_cold"
    assert outdoor["forecast_hours"] == 3
    assert hass.states.get("sensor.bedroom_decision").state != "outdoor_cutoff"

    # Measured cold: one warm forecast hour (30 °C) does not turn the heating
    # off, only the mean counts. With r hours (0 < r <= 1) of the measured
    # 10 °C until the next forecast hour, then 1 h of 30 °C and 2 - r hours of
    # 12 °C, the 3 h mean is (10 r + 30 + 12 (2 - r)) / 3 = (54 - 2 r) / 3,
    # below the 18 °C cutoff.
    hass.states.async_set("weather.home", "cloudy", {"temperature": 10.0, "temperature_unit": "°C"})
    await _tick(hass, freezer, 2 * 3600)
    now = dt_util.utcnow()
    hours = [start + timedelta(hours=h) for h in range(48)]
    forecast(12.0, warm_hour=next(t for t in hours if t > now))
    await house._async_refresh_forecast(dt_util.utcnow())
    await _tick(hass, freezer, 15)
    assert house.forecast_mean < 18
    assert house.cutoff_reason is None
    assert hass.states.get("binary_sensor.home_warm_outside").state == "off"

    # Measured cold, forecast mean warm: the heating is turned off earlier (the
    # mean of the next 3 h reaches the cutoff: measured 10 °C for at most 1 h,
    # then 24 °C, so at least (10 + 2 * 24) / 3 = 19.3 °C).
    forecast(24.0)
    await house._async_refresh_forecast(dt_util.utcnow())
    await _tick(hass, freezer, 15)
    assert not house.outdoor.cutoff_active
    assert house.cutoff_reason == "forecast_warm"
    assert house.forecast_mean >= 18
    assert hass.states.get("binary_sensor.home_warm_outside").state == "on"
    assert hass.states.get("sensor.bedroom_decision").state == "outdoor_cutoff"

    # Measured and forecast 17.5 °C, between the resume temperature (18 - 1 =
    # 17 °C) and the cutoff: the heating stays off (hysteresis).
    hass.states.async_set("weather.home", "cloudy", {"temperature": 17.5, "temperature_unit": "°C"})
    forecast(17.5)
    await house._async_refresh_forecast(dt_util.utcnow())
    await _tick(hass, freezer, 15)
    assert 17 < house.forecast_mean < 18
    assert not house.outdoor.cutoff_active
    assert house.cutoff_reason == "forecast_warm"
    assert hass.states.get("binary_sensor.home_warm_outside").state == "on"

    # Forecast 12 °C: the 3 h mean is at most (17.5 + 2 * 12) / 3 = 13.8 °C
    # (measured 17.5 °C for at most 1 h), at or below 17 °C: heating may run.
    forecast(12.0)
    await house._async_refresh_forecast(dt_util.utcnow())
    await _tick(hass, freezer, 15)
    assert house.cutoff_reason is None
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_arriving_ends_the_automatic_vacation(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """On the way home the automatic vacation ends, so the house preheats."""
    hass.states.async_set("sensor.distance", "50", {"unit_of_measurement": "km"})
    entry = await _setup(
        hass,
        freezer,
        house_options={"auto_vacation_hours": 1.0, "proximity_distance": "sensor.distance"},
    )
    house = entry.runtime_data
    await _tick(hass, freezer, 15)
    hass.states.async_set("person.andrei", "not_home")
    await _tick(hass, freezer, 11 * 60)
    assert hass.states.get("sensor.home_presence").state == "far"
    await _tick(hass, freezer, 3600)
    assert house.auto_vacation
    assert hass.states.get("sensor.bedroom_decision").state == "vacation"

    # 5 km away, below the 10 km arrival distance (default): arriving.
    hass.states.async_set("sensor.distance", "5", {"unit_of_measurement": "km"})
    await _tick(hass, freezer, 15)
    assert house.arriving
    assert not house.auto_vacation
    assert hass.states.get("sensor.bedroom_decision").state != "vacation"

    # Turned back: far again, the automatic vacation waits another hour.
    hass.states.async_set("sensor.distance", "50", {"unit_of_measurement": "km"})
    await _tick(hass, freezer, 30 * 60)
    assert not house.arriving
    assert not house.auto_vacation
    await _tick(hass, freezer, 31 * 60)
    assert house.auto_vacation
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_travel_time_of_several_people_the_shortest_counts(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """One travel time sensor per person: whoever is closest to home starts the preheating."""
    mins = {"unit_of_measurement": "min"}
    hass.states.async_set("sensor.waze_andrei", "45", mins)
    hass.states.async_set("sensor.waze_laura", "unavailable", mins)
    entry = await _setup(
        hass,
        freezer,
        house_options={"travel_time": ["sensor.waze_andrei", "sensor.waze_laura"]},
    )
    house = entry.runtime_data
    hass.states.async_set("person.andrei", "not_home")
    await _tick(hass, freezer, 11 * 60)
    assert hass.states.get("sensor.home_presence").state == "far"
    assert not house.arriving  # 45 min, the other one unknown

    # The other person is 15 min away (under the 20 min default): arriving,
    # as soon as her sensor changes.
    hass.states.async_set("sensor.waze_laura", "15", mins)
    await _tick(hass, freezer, 1)
    assert house.arriving

    # In hours it counts the same (0.2 h = 12 min).
    hass.states.async_set("sensor.waze_laura", "0.2", {"unit_of_measurement": "h"})
    await _tick(hass, freezer, 1)
    assert house.arriving

    # Both far: not arriving any more.
    hass.states.async_set("sensor.waze_laura", "60", mins)
    await _tick(hass, freezer, 1)
    assert not house.arriving

    # The first one gets close.
    hass.states.async_set("sensor.waze_andrei", "10", mins)
    await _tick(hass, freezer, 1)
    assert house.arriving
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_travel_time_saved_before_as_one_sensor_still_works(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Houses set up before keep a single sensor (a text, not a list)."""
    hass.states.async_set("sensor.waze", "50", {"unit_of_measurement": "min"})
    entry = await _setup(hass, freezer, house_options={"travel_time": "sensor.waze"})
    house = entry.runtime_data
    hass.states.async_set("person.andrei", "not_home")
    await _tick(hass, freezer, 11 * 60)
    assert not house.arriving
    hass.states.async_set("sensor.waze", "8", {"unit_of_measurement": "min"})
    await _tick(hass, freezer, 1)
    assert house.arriving
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_calendar_profile_of_tomorrow(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """An event of tomorrow titled with a profile name selects it for tomorrow."""
    hass.states.async_set("calendar.home", "off", {})
    tomorrow = (dt_util.parse_datetime("2026-10-12T12:00:00+03:00") + timedelta(days=1)).date()
    events = []
    async_mock_service(
        hass,
        "calendar",
        "get_events",
        response={"calendar.home": {"events": events}},
        supports_response=SupportsResponse.ONLY,
    )
    entry = await _setup(hass, freezer, house_options={"calendar": "calendar.home"})
    house = entry.runtime_data
    room = next(iter(house.rooms.values()))
    name = min(room.schedule.profiles)
    # An all-day event (dates only), read again when the calendar is refreshed.
    events.append(
        {
            "start": tomorrow.isoformat(),
            "end": (tomorrow + timedelta(days=1)).isoformat(),
            "summary": name.upper(),
        }
    )
    await house._async_refresh_calendar()
    assert room._day_info(tomorrow)[1] == name
    today = tomorrow - timedelta(days=1)
    assert room._day_info(today)[1] is None
    # An event of today that already ended (09:00-10:00, now 12:00) selects the
    # profile for the whole day, as a coming day would use it.
    events.append(
        {
            "start": "2026-10-12T09:00:00+03:00",
            "end": "2026-10-12T10:00:00+03:00",
            "summary": name,
        }
    )
    await house._async_refresh_calendar()
    assert room._day_info(today)[1] == name
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_climate_heat_source_without_heat_mode(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A climate heat source without "heat" is started with "auto", never "off"."""
    calls = async_mock_service(hass, "climate", "set_hvac_mode")
    hass.states.async_set("climate.boiler", "off", {"hvac_modes": ["off", "auto"]})
    cold = {"hvac_modes": ["heat", "off"], "current_temperature": 18.0, "temperature": 21.0}
    hass.states.async_set("climate.trv", "heat", {**cold, "hvac_action": "heating"})
    entry = await _trv_house(hass, freezer, boiler_entity="climate.boiler")
    await _tick(hass, freezer, 15)
    modes = [c.data["hvac_mode"] for c in calls if c.data.get("entity_id") == "climate.boiler"]
    assert modes and modes[-1] == "auto"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_sun_signal_from_the_weather(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The sun signal: clouds of now for the learning, of the forecast for what is ahead."""
    hass.config.latitude, hass.config.longitude = 44.43, 26.1  # Bucharest
    freezer.move_to("2026-10-12 09:00:00+00:00")
    hass.states.async_set(
        "weather.home",
        "sunny",
        {"temperature": 12.0, "temperature_unit": "°C", "cloud_coverage": 0},
    )
    start = dt_util.utcnow().replace(minute=0, second=0, microsecond=0)
    forecast = [
        {
            "datetime": (start + timedelta(hours=h)).isoformat(),
            "temperature": 12.0,
            "cloud_coverage": 100,
        }
        for h in range(24)
    ]
    async_mock_service(
        hass,
        "weather",
        "get_forecasts",
        response={"weather.home": {"forecast": forecast}},
        supports_response=SupportsResponse.ONLY,
    )
    entry = await _setup(
        hass, freezer, house_options={"weather": "weather.home"}, optimal_start=True
    )
    # The forecast is read after the start.
    await _tick(hass, freezer, 15)
    house = entry.runtime_data
    # 12:00 in Bucharest on 12 October: the sun is about 37° high (sin 0.6), clear sky.
    assert 0.55 < house.sun_now < 0.65
    sun_forecast = hass.states.get("sensor.home_outdoor_average").attributes["sun_forecast"]
    # Every 15 minutes for 12 hours; the forecast covers the sky: a quarter of the light.
    assert len(sun_forecast) == 49
    assert 0.12 < sun_forecast[1][1] < 0.17
    # After sunset (about 15:40 UTC) no sun.
    assert sun_forecast[-1][1] == 0.0
    # The clouds unknown in daylight: the sun of now is unknown (not learned from).
    hass.states.async_set("weather.home", "unavailable")
    assert house.sun_now is None
    # Without the weather entity the sun is never learned: 0.
    house.options = {**house.options, "weather": None}
    assert house.sun_now == 0.0
    assert house.sun_ahead(dt_util.utcnow()) is None


async def test_optimal_stop_and_start_with_the_forecast(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The optimal stop / start uses the outdoor temperature forecast for when it runs."""
    freezer.move_to("2026-10-12 09:00:00+00:00")
    hass.states.async_set("weather.home", "cloudy", {"temperature": 8.0, "temperature_unit": "°C"})
    start = dt_util.utcnow().replace(minute=0, second=0, microsecond=0)
    forecast = [
        # 2 °C until 18:00 UTC, then -3 °C.
        {
            "datetime": (start + timedelta(hours=h)).isoformat(),
            "temperature": 2.0 if h < 9 else -3.0,
        }
        for h in range(40)
    ]
    async_mock_service(
        hass,
        "weather",
        "get_forecasts",
        response={"weather.home": {"forecast": forecast}},
        supports_response=SupportsResponse.ONLY,
    )
    hass.states.async_set("sensor.room_temp", "21.5", {"unit_of_measurement": "°C"})
    entry = await _setup(
        hass,
        freezer,
        house_options={"weather": "weather.home", "forecast_enabled": False},
        optimal_start=True,
        optimal_stop=True,
    )
    hass.states.async_set("sensor.room_temp", "21.5", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 15)

    # Monday 12:00 local, sleep at 22:00 (19:00 UTC): nothing learned, the longest
    # stop (30 min), 18:30-19:00 UTC, all at the forecast -3 °C.
    estimate = hass.states.get("sensor.bedroom_decision").attributes["next_estimate"]
    assert estimate["kind"] == "optimal_stop"
    assert estimate["preset"] == "sleep"
    # A relay room: the level is a temperature.
    assert estimate["sent_as"] == "temperature"
    assert estimate["temperature"] == 18.0
    assert estimate["minutes"] == 30
    assert estimate["outdoor"] == -3.0
    assert estimate["outdoor_source"] == "forecast"
    assert estimate["learned"] is False
    assert estimate["started_at"] is None
    assert dt_util.parse_datetime(estimate["starts_at"]) == dt_util.parse_datetime(
        "2026-10-12T18:30:00+00:00"
    )
    # The house wakes up at the moment the stop is expected to begin.
    room = next(iter(entry.runtime_data.rooms.values()))
    assert room.next_wakeup == dt_util.parse_datetime("2026-10-12T18:30:00+00:00")

    # At 18:31 UTC the stop runs. Until the next forecast hour (19:00) the
    # measured temperature stands; what it started with is kept.
    await _tick(hass, freezer, 9 * 3600 + 31 * 60 - 15)
    decision = hass.states.get("sensor.bedroom_decision")
    assert decision.state == "optimal_stop", decision.attributes["reason"]
    started = decision.attributes["next_estimate"]
    assert started["started_at"] is not None
    assert (started["outdoor"], started["outdoor_source"]) == (8.0, "now")
    hass.states.async_set("weather.home", "cloudy", {"temperature": 7.0, "temperature_unit": "°C"})
    await _tick(hass, freezer, 60)
    assert hass.states.get("sensor.bedroom_decision").attributes["next_estimate"] == started

    # Summer mode: no optimal start / stop can happen, none is shown.
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.home_mode", "option": "summer"},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert hass.states.get("sensor.bedroom_decision").attributes["next_estimate"] is None
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.home_mode", "option": "auto"},
        blocking=True,
    )
    await hass.async_block_till_done()

    # After 22:00 local: home at 06:00 (03:00 UTC) is warmer -> optimal start.
    await _tick(hass, freezer, 3600)
    hass.states.async_set("sensor.room_temp", "19.0", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 5)
    estimate = hass.states.get("sensor.bedroom_decision").attributes["next_estimate"]
    assert estimate["kind"] == "optimal_start"
    assert estimate["preset"] == "home"
    assert estimate["outdoor"] == -3.0
    assert estimate["outdoor_source"] == "forecast"
    assert estimate["minutes"] == 120  # 2 °C at the default 60 minutes per degree

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_estimate_without_forecast_uses_the_value_of_now(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Without an hourly forecast the outdoor temperature of now is used."""
    freezer.move_to("2026-10-12 09:00:00+00:00")
    hass.states.async_set("weather.home", "cloudy", {"temperature": 8.0, "temperature_unit": "°C"})
    hass.states.async_set("sensor.room_temp", "21.5", {"unit_of_measurement": "°C"})
    entry = await _setup(
        hass, freezer, house_options={"weather": "weather.home"}, optimal_stop=True
    )
    hass.states.async_set("sensor.room_temp", "21.5", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 15)
    estimate = hass.states.get("sensor.bedroom_decision").attributes["next_estimate"]
    assert estimate["kind"] == "optimal_stop"
    assert estimate["outdoor"] == 8.0
    assert estimate["outdoor_source"] == "now"

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def _window_trv_house(hass, freezer):
    """One TRV room with a window sensor."""
    await hass.config.async_set_time_zone("Europe/Bucharest")
    freezer.move_to("2026-10-12 09:00:00+00:00")
    calls = async_mock_service(hass, "climate", "set_temperature")
    trv = {"hvac_modes": ["heat", "off"], "current_temperature": 18.0, "temperature": 17.0}
    hass.states.async_set("climate.trv", "heat", trv)
    hass.states.async_set("binary_sensor.window", "off")
    hass.states.async_set("person.andrei", "home")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Home",
        options={"persons": ["person.andrei"], "nearby_zones": []},
        subentries_data=[
            {
                "data": {
                    "source": "climate",
                    "climates": ["climate.trv"],
                    "command_mode": "temperature",
                    "window_sensors": ["binary_sensor.window"],
                },
                "subentry_type": SUBENTRY_ROOM,
                "title": "Office",
                "unique_id": None,
            }
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await _tick(hass, freezer, 15)
    return entry, calls, trv


async def _window(hass, freezer, state: str) -> None:
    hass.states.async_set("binary_sensor.window", state)
    await _tick(hass, freezer, 65)


async def test_card_manual_change_set_again_after_a_window(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A temperature set by the card comes back on the thermostat after a window."""
    entry, calls, _trv = await _window_trv_house(hass, freezer)
    assert calls[-1].data["temperature"] == 21.0
    await hass.services.async_call(
        DOMAIN,
        "set_override",
        {"room": "Office", "temperature": 23, "duration_hours": 2},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert hass.states.get("sensor.office_decision").state == "manual_override"
    assert calls[-1].data["temperature"] == 23.0

    await _window(hass, freezer, "on")
    assert hass.states.get("sensor.office_decision").state == "window_open"
    assert calls[-1].data["temperature"] == 7.0
    assert hass.states.get("sensor.office_decision").attributes["override"]["temperature"] == 23.0
    await _window(hass, freezer, "off")
    assert hass.states.get("sensor.office_decision").state == "manual_override"
    assert calls[-1].data["temperature"] == 23.0

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_card_manual_change_is_verified(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A temperature set by the card is checked on the device: sent again once, then an alert."""
    entry, calls, _trv = await _window_trv_house(hass, freezer)
    house = entry.runtime_data
    room = next(iter(house.rooms.values()))
    await hass.services.async_call(
        DOMAIN,
        "set_override",
        {"room": "Office", "temperature": 23, "duration_hours": 2},
        blocking=True,
    )
    await hass.async_block_till_done()
    sent = len([c for c in calls if c.data["temperature"] == 23.0])
    # The thermostat keeps 17 °C (the mocked service changes nothing).
    await _tick(hass, freezer, 121)  # VERIFY_DELAY is 120 s
    assert len([c for c in calls if c.data["temperature"] == 23.0]) == sent + 1
    assert f"verify_{room.id}" not in house.notifier.sent_at
    await _tick(hass, freezer, 121)
    assert f"verify_{room.id}" in house.notifier.sent_at
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_device_manual_change_set_again_after_a_window(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A temperature set on the thermostat is respected, and set again after a window."""
    entry, calls, trv = await _window_trv_house(hass, freezer)
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 23.0}, context=Context())
    await _tick(hass, freezer, 5)
    assert hass.states.get("sensor.office_decision").state == "manual_override"
    sent = len(calls)
    await _tick(hass, freezer, 300)
    assert len(calls) == sent  # respected: nothing is sent

    await _window(hass, freezer, "on")
    assert calls[-1].data["temperature"] == 7.0
    # The card plans what the manual change holds, not the frost protection of now.
    held = hass.states.get("sensor.office_decision").attributes["override"]
    assert held["temperature"] == 23.0
    assert hass.states.get("binary_sensor.office_manual_change").attributes["temperature"] == 23.0
    # The thermostat confirms the command (the integration's value: not a manual change).
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 7.0}, context=Context())
    await _tick(hass, freezer, 5)
    await _window(hass, freezer, "off")
    assert hass.states.get("sensor.office_decision").state == "manual_override"
    assert calls[-1].data["temperature"] == 23.0
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 23.0}, context=Context())
    sent = len(calls)
    await _tick(hass, freezer, 300)
    assert len(calls) == sent
    assert (
        hass.states.get("binary_sensor.office_manual_change").attributes["description"] == "23.0 °C"
    )

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_pause_sends_nothing_for_a_manual_relay(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """In a pause a relay with a manual temperature is not switched."""
    entry = await _setup(hass, freezer)
    await _tick(hass, freezer, 15)
    await hass.services.async_call(
        DOMAIN,
        "set_override",
        {"room": "Bedroom", "temperature": 23, "duration_hours": 2},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert hass.states.get("input_boolean.heater").state == "on"

    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": "switch.home_pause"}, blocking=True
    )
    await hass.async_block_till_done()
    assert hass.states.get("sensor.bedroom_decision").state == "pause"
    # Below the maximum (25 °C): nothing is sent (at the maximum it is turned off).
    hass.states.async_set("sensor.room_temp", "24.0", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 5)
    assert hass.states.get("input_boolean.heater").state == "on"

    # A manual change in a pause is kept, but sent only after the pause.
    await hass.services.async_call(
        DOMAIN,
        "set_override",
        {"room": "Bedroom", "temperature": 22, "duration_hours": 2},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert hass.states.get("input_boolean.heater").state == "on"
    override = hass.states.get("sensor.bedroom_decision").attributes["override"]
    assert override["applied"] is False  # the card shows: applies after the pause
    hass.states.async_set("sensor.room_temp", "24.5", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 5)
    assert hass.states.get("input_boolean.heater").state == "on"

    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": "switch.home_pause"}, blocking=True
    )
    await hass.async_block_till_done()
    assert hass.states.get("sensor.bedroom_decision").state == "manual_override"
    assert hass.states.get("input_boolean.heater").state == "off"
    assert hass.states.get("sensor.bedroom_decision").attributes["override"]["applied"] is True

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_a_device_changed_in_a_pause_is_no_manual_change(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """In a pause something else controls the heating (a heat pump making hot
    water, an automation): what it leaves on the devices is not kept; when the
    pause ends the decision is sent again."""
    entry = await _setup(hass, freezer)
    await _tick(hass, freezer, 15)
    before = hass.states.get("input_boolean.heater").state
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": "switch.home_pause"}, blocking=True
    )
    await hass.async_block_till_done()
    flipped = "off" if before == "on" else "on"
    # Changed by something else (a new context), as an automation would.
    await hass.services.async_call(
        "input_boolean", f"turn_{flipped}", {"entity_id": "input_boolean.heater"}, blocking=True
    )
    await _tick(hass, freezer, 5)
    decision = hass.states.get("sensor.bedroom_decision")
    assert decision.state == "pause"
    assert decision.attributes["override"] is None
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": "switch.home_pause"}, blocking=True
    )
    await _tick(hass, freezer, 5)
    assert hass.states.get("sensor.bedroom_decision").state != "manual_override"
    assert hass.states.get("input_boolean.heater").state == before
    # Out of the pause the same change is a manual change again.
    await hass.services.async_call(
        "input_boolean", f"turn_{flipped}", {"entity_id": "input_boolean.heater"}, blocking=True
    )
    await _tick(hass, freezer, 5)
    assert hass.states.get("sensor.bedroom_decision").state == "manual_override"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_card_attributes_not_heating_alerts_cutoff(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Why a room does not heat, its alerts, the cutoff thresholds and the manual change origin."""
    hass.states.async_set("sensor.outside", "5.0", {"unit_of_measurement": "°C"})
    entry = await _setup(hass, freezer, house_options={"outdoor_sensor": "sensor.outside"})
    await _tick(hass, freezer, 15)
    assert hass.states.get("input_boolean.heater").state == "on"
    # Warm: the relay turns off; just below the target it stays off (hysteresis).
    hass.states.async_set("sensor.room_temp", "21.6", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 5)
    hass.states.async_set("sensor.room_temp", "20.8", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 5)
    assert hass.states.get("input_boolean.heater").state == "off"
    attrs = hass.states.get("sensor.bedroom_decision").attributes
    assert attrs["no_heat_reason"]["code"] == "hysteresis"
    assert attrs["alerts"] == []

    outdoor = hass.states.get("sensor.home_outdoor_average").attributes
    assert outdoor["cutoff_temperature"] == 18.0
    assert outdoor["cutoff_resume_temperature"] == 17.0  # default hysteresis 1 °C
    assert outdoor["forecast"] == []

    # The temperature sensor fails: an alert for the room, with a code for the card.
    hass.states.async_set("sensor.room_temp", "unavailable")
    await _tick(hass, freezer, 5)
    alerts = hass.states.get("sensor.bedroom_decision").attributes["alerts"]
    assert [a["code"] for a in alerts] == ["sensor_unavailable"]
    hass.states.async_set("sensor.room_temp", "20.8", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 5)
    assert hass.states.get("sensor.bedroom_decision").attributes["alerts"] == []

    await hass.services.async_call(
        DOMAIN,
        "set_override",
        {"room": "Bedroom", "temperature": 23, "duration_hours": 1},
        blocking=True,
    )
    await hass.async_block_till_done()
    override = hass.states.get("sensor.bedroom_decision").attributes["override"]
    assert override["origin"] == "card"
    assert override["interrupted"] is False

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_set_override_rejects_bad_values(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """nan / inf and durations outside the form range are errors; a preset is trimmed."""
    entry = await _setup(hass, freezer)
    await _tick(hass, freezer, 15)
    for data, key in (
        ({"temperature": float("nan")}, "temperature_invalid"),
        ({"temperature": float("inf")}, "temperature_invalid"),
        ({"temperature": 21, "duration_hours": 0}, "duration_invalid"),
        ({"temperature": 21, "duration_hours": -1}, "duration_invalid"),
        ({"temperature": 21, "duration_hours": 0.1}, "duration_invalid"),
        ({"temperature": 21, "duration_hours": 73}, "duration_invalid"),
        ({"temperature": 21, "duration_hours": float("nan")}, "duration_invalid"),
        ({"preset": "   "}, "preset_or_temperature"),
    ):
        with pytest.raises(ServiceValidationError) as err:
            await hass.services.async_call(
                DOMAIN, "set_override", {"room": "Bedroom", **data}, blocking=True
            )
        assert err.value.translation_key == key, data
    room = next(iter(entry.runtime_data.rooms.values()))
    assert room.override is None
    # Spaces around a level and another case are accepted.
    await hass.services.async_call(
        DOMAIN,
        "set_override",
        {"room": "Bedroom", "preset": " Sleep ", "duration_hours": 0.25},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert room.override["target"]["preset"] == "sleep"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_vacation_datetime_end_after_start(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The vacation datetime entities refuse an end before the start."""
    from homeassistant.helpers import entity_registry as er

    entry = await _setup(hass, freezer)
    await _tick(hass, freezer, 15)
    registry = er.async_get(hass)
    start_id = registry.async_get_entity_id("datetime", DOMAIN, f"{entry.entry_id}_vacation_start")
    end_id = registry.async_get_entity_id("datetime", DOMAIN, f"{entry.entry_id}_vacation_end")
    start = dt_util.now() + timedelta(days=2)
    await hass.services.async_call(
        "datetime", "set_value", {"entity_id": start_id, "datetime": start}, blocking=True
    )
    with pytest.raises(ServiceValidationError) as err:
        await hass.services.async_call(
            "datetime",
            "set_value",
            {"entity_id": end_id, "datetime": start - timedelta(hours=1)},
            blocking=True,
        )
    assert err.value.translation_key == "vacation_order"
    assert entry.runtime_data.vacation_end is None
    await hass.services.async_call(
        "datetime",
        "set_value",
        {"entity_id": end_id, "datetime": start + timedelta(days=1)},
        blocking=True,
    )
    assert entry.runtime_data.vacation_end is not None
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_more_rooms_needed_than_the_house_has(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Rooms needed above the number of rooms raises an alert."""
    entry = await _setup(
        hass,
        freezer,
        house_options={"boiler_entity": "input_boolean.boiler", "boiler_min_rooms": 2},
    )
    hass.states.async_set("input_boolean.boiler", "off")
    house = entry.runtime_data
    await _tick(hass, freezer, 15)
    alert = house.active_alerts["boiler_min_rooms"]
    assert alert["params"] == {"needed": 2, "rooms": 1}
    house.options["boiler_min_rooms"] = 1
    await _tick(hass, freezer, 15)
    assert "boiler_min_rooms" not in house.active_alerts
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def _boost_house(hass, freezer, room: dict, **options):
    """A house with one TRV room with the TRV boost and a room sensor, no heat source."""
    await hass.config.async_set_time_zone("Europe/Bucharest")
    # Monday 12:00 local time: the default schedule asks for home (21 °C).
    freezer.move_to("2026-10-12 09:00:00+00:00")
    hass.states.async_set("person.andrei", "home")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Home",
        options={"persons": ["person.andrei"], "nearby_zones": [], **options},
        subentries_data=[
            {
                "data": {
                    "source": "climate",
                    "climates": ["climate.trv"],
                    "command_mode": "temperature",
                    "temperature_sensors": ["sensor.office_temp"],
                    "trv_boost": True,
                    "hysteresis": 0.2,
                    **room,
                },
                "subentry_type": SUBENTRY_ROOM,
                "title": "Office",
                "unique_id": None,
            }
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _room_temp(hass, freezer, value: float) -> None:
    hass.states.async_set("sensor.office_temp", str(value), {"unit_of_measurement": "°C"})
    await hass.services.async_call(DOMAIN, "reevaluate", {}, blocking=True)
    await hass.async_block_till_done()


async def test_trv_boost_while_heating(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """The TRV gets the boost temperature while the room sensor asks for heat."""
    # The TRV sensor next to the radiator is warmer than the room; it reports no
    # hvac_action: the demand comes from the room sensor anyway.
    trv = {"hvac_modes": ["heat", "off"], "current_temperature": 23.0, "temperature": 21.0}
    hass.states.async_set("climate.trv", "heat", trv)
    hass.states.async_set("sensor.office_temp", "20.9", {"unit_of_measurement": "°C"})
    calls = async_mock_service(hass, "climate", "set_temperature")
    entry = await _boost_house(hass, freezer, {})
    await _tick(hass, freezer, 15)
    room = next(iter(entry.runtime_data.rooms.values()))
    # 20.9 is within 21 ± 0.2: no demand, the TRV keeps the target.
    assert not room.heat_demand
    assert all(c.data["temperature"] == 21.0 for c in calls)
    # 20.8 = 21 - 0.2: demand, the TRV gets the maximum of the house (25 °C).
    await _room_temp(hass, freezer, 20.8)
    assert room.heat_demand and room.heating
    assert calls[-1].data["temperature"] == 25.0
    attrs = hass.states.get("sensor.office_decision").attributes
    assert attrs["trv_boost"] == {"temperature": 25.0, "active": True}
    # Inside the band (21.1 < 21.2) it goes on.
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 25.0})
    await _room_temp(hass, freezer, 21.1)
    assert room.heat_demand
    # 21.2 = 21 + 0.2: the demand ends and the TRV gets the target again.
    await _room_temp(hass, freezer, 21.2)
    assert not room.heat_demand
    assert calls[-1].data["temperature"] == 21.0
    assert hass.states.get("sensor.office_decision").attributes["trv_boost"]["active"] is False
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_trv_boost_temperature_frost_and_pause(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The chosen boost temperature, also for frost protection; a pause takes it back."""
    trv = {"hvac_modes": ["heat", "off"], "current_temperature": 22.0, "temperature": 21.0}
    hass.states.async_set("climate.trv", "heat", trv)
    hass.states.async_set("sensor.office_temp", "20.0", {"unit_of_measurement": "°C"})
    calls = async_mock_service(hass, "climate", "set_temperature")
    entry = await _boost_house(hass, freezer, {"trv_boost_temperature": 23.0})
    await _tick(hass, freezer, 15)
    room = next(iter(entry.runtime_data.rooms.values()))
    assert calls[-1].data["temperature"] == 23.0
    # A level above the boost temperature is sent as it is (never below the target).
    room.levels["home"] = 24.0
    await _room_temp(hass, freezer, 20.0)
    assert calls[-1].data["temperature"] == 24.0
    room.levels["home"] = 21.0
    await _room_temp(hass, freezer, 20.0)
    assert calls[-1].data["temperature"] == 23.0
    # A pause sends nothing, but the boost left on the TRV is taken back to the target.
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 23.0})
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": "switch.home_pause"}, blocking=True
    )
    await hass.async_block_till_done()
    assert calls[-1].data["temperature"] == 21.0
    count = len(calls)
    await _room_temp(hass, freezer, 19.0)
    assert len(calls) == count  # nothing more while paused
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": "switch.home_pause"}, blocking=True
    )
    await hass.async_block_till_done()
    # Mode off: frost protection (7 °C); the room at 6 °C asks for heat and is boosted.
    await hass.services.async_call(
        "select", "select_option", {"entity_id": "select.home_mode", "option": "off"}, blocking=True
    )
    await hass.async_block_till_done()
    assert calls[-1].data["temperature"] == 7.0  # the room at 19 °C: no demand
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 7.0})
    await _room_temp(hass, freezer, 6.0)
    assert room.heat_demand
    assert calls[-1].data["temperature"] == 23.0
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_frost_protection_from_the_room_sensor_opens_the_trv(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A TRV reading warmer than the room is boosted for frost protection."""
    assert await async_setup_component(hass, "input_boolean", {"input_boolean": {"boiler": {}}})
    # The room at 5 °C, the TRV next to the radiator at 8 °C: idle at 7 °C.
    trv = {
        "hvac_modes": ["heat", "off"],
        "current_temperature": 8.0,
        "temperature": 7.0,
        "hvac_action": "idle",
    }
    hass.states.async_set("climate.trv", "heat", trv)
    hass.states.async_set("sensor.office_temp", "5.0", {"unit_of_measurement": "°C"})
    calls = async_mock_service(hass, "climate", "set_temperature")
    entry = await _boost_house(
        hass, freezer, {"trv_boost": False}, boiler_entity="input_boolean.boiler"
    )
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": "switch.home_pause"}, blocking=True
    )
    await _tick(hass, freezer, 15)
    room = next(iter(entry.runtime_data.rooms.values()))
    assert hass.states.get("sensor.office_decision").state == "frost_protection"
    assert room.heat_demand and room.frost_demand
    assert calls[-1].data["temperature"] == 25.0  # the maximum of the house opens the TRV
    assert hass.states.get("input_boolean.boiler").state == "on"
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 25.0})
    # Up to frost protection + hysteresis (7 + 0.2) it goes on, then 7 °C again.
    await _room_temp(hass, freezer, 7.1)
    assert room.frost_demand
    await _room_temp(hass, freezer, 7.2)
    assert not room.heat_demand
    assert calls[-1].data["temperature"] == 7.0
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_device_change_in_a_pause_is_not_kept(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A change made on the thermostat in a pause is no manual change: when the
    pause ends the target is sent again."""
    trv = {
        "hvac_modes": ["heat", "off"],
        "current_temperature": 20.0,
        "temperature": 21.0,
        "hvac_action": "idle",
    }
    hass.states.async_set("climate.trv", "heat", trv)
    entry = await _trv_house(hass, freezer, boiler_entity=None)
    calls = async_mock_service(hass, "climate", "set_temperature")
    await _tick(hass, freezer, 15)
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": "switch.home_pause"}, blocking=True
    )
    await hass.async_block_till_done()
    # Something else sets 23 °C on the TRV during the pause.
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 23.0}, context=Context())
    await hass.async_block_till_done()
    room = next(iter(entry.runtime_data.rooms.values()))
    assert room.override is None
    count = len(calls)
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": "switch.home_pause"}, blocking=True
    )
    await hass.async_block_till_done()
    assert hass.states.get("sensor.office_decision").state != "manual_override"
    assert len(calls) > count
    assert calls[-1].data["temperature"] == room.target_temperature
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_clear_override_of_an_unknown_room(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A room that does not exist gives an error; without a room every room is cleared."""
    entry = await _setup(hass, freezer)
    await _tick(hass, freezer, 15)
    with pytest.raises(ServiceValidationError) as err:
        await hass.services.async_call(DOMAIN, "clear_override", {"room": "Nowhere"}, blocking=True)
    assert err.value.translation_key == "room_not_found"
    await hass.services.async_call(DOMAIN, "clear_override", {}, blocking=True)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_calibration_entity_with_a_value_that_is_not_a_number(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A calibration entity that is not a number is skipped; the room is still evaluated."""
    trv = {
        "hvac_modes": ["heat", "off"],
        "current_temperature": 20.0,
        "temperature": 21.0,
        "hvac_action": "heating",
    }
    hass.states.async_set("climate.trv", "heat", trv)
    hass.states.async_set("sensor.office_temp", "19.0", {"unit_of_measurement": "°C"})
    hass.states.async_set("number.trv_calibration", "abc", {"min": -5, "max": 5, "step": 0.1})
    async_mock_service(hass, "climate", "set_temperature")
    entry = await _boost_house(
        hass,
        freezer,
        {
            "trv_boost": False,
            "calibration_mode": "offset",
            "calibration_entities": ["number.trv_calibration"],
        },
    )
    await _tick(hass, freezer, 15)
    room = next(iter(entry.runtime_data.rooms.values()))
    assert room.heat_demand  # evaluated to the end (hvac_action heating)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_external_temperature_is_sent_on_a_step_and_again_unchanged(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """External temperature: a 0.1 step is sent (19.6 → 19.7); unchanged, again after 30 min.

    Issue #5: in floating point 19.7 − 19.6 is 0.0999…, below the step of 0.1;
    and a Sonoff TRVZB falls back to its own sensor after about 2 hours
    without a value.
    """
    trv = {
        "hvac_modes": ["heat", "off"],
        "current_temperature": 20.0,
        "temperature": 21.0,
        "hvac_action": "heating",
    }
    hass.states.async_set("climate.trv", "heat", trv)
    hass.states.async_set("sensor.office_temp", "19.7", {"unit_of_measurement": "°C"})
    attrs = {"min": -10, "max": 50, "step": 0.1, "unit_of_measurement": "°C"}
    hass.states.async_set("number.trv_external", "19.6", attrs)
    async_mock_service(hass, "climate", "set_temperature")
    entry = await _boost_house(
        hass,
        freezer,
        {
            "trv_boost": False,
            "calibration_mode": "external",
            "calibration_entities": ["number.trv_external"],
        },
    )
    # After the setup: the number platform of the integration has its own service.
    calls = async_mock_service(hass, "number", "set_value")
    # Past the 5 minutes between writes (one may have gone during the setup).
    await _tick(hass, freezer, 6 * 60)
    values = [c.data["value"] for c in calls if c.data["entity_id"] == "number.trv_external"]
    assert values and values[-1] == 19.7
    # The TRV took it; the room stays at 19.7: nothing more for a while.
    hass.states.async_set("number.trv_external", "19.7", attrs)
    sent = len(calls)
    await _tick(hass, freezer, 20 * 60)
    assert len(calls) == sent
    # 30 minutes after the last write the same value goes again.
    await _tick(hass, freezer, 11 * 60)
    assert len(calls) == sent + 1
    assert calls[-1].data["value"] == 19.7
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_a_sensor_that_stops_is_not_an_open_window(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """With two sensors, one that stops moves the mean: no window; a real drop still is one."""
    hass.states.async_set("sensor.room_temp_2", "22.0", {"unit_of_measurement": "°C"})
    entry = await _setup(
        hass,
        freezer,
        temperature_sensors=["sensor.room_temp", "sensor.room_temp_2"],
        window_drop_detect=True,
        window_drop_degrees=1.0,
        window_drop_minutes=3,
    )
    room = next(iter(entry.runtime_data.rooms.values()))
    await _tick(hass, freezer, 15)
    assert room.current_temp == 20.0  # mean of 18 and 22

    # The 22° sensor stops: the room is 18° now (2° less at once), not an open window.
    hass.states.async_set("sensor.room_temp_2", "unavailable")
    await _tick(hass, freezer, 30)
    assert room.current_temp == 18.0
    assert room.temp_drop.until is None

    # It comes back, then the room really cools by 1.5° within 3 minutes: an open window.
    hass.states.async_set("sensor.room_temp_2", "22.0", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 30)
    hass.states.async_set("sensor.room_temp", "16.5", {"unit_of_measurement": "°C"})
    hass.states.async_set("sensor.room_temp_2", "20.5", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 60)
    assert room.current_temp == 18.5  # mean of 16.5 and 20.5, 1.5° below 20
    assert room.temp_drop.until is not None

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def _read_falling(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, room, minutes: int, every: int = 5
) -> None:
    """Read the room every ``every`` seconds while it falls evenly from 20° to 19°."""
    steps = minutes * 60 // every
    for i in range(steps + 1):
        freezer.tick(timedelta(seconds=every))
        value = round(20.0 - i / steps, 1)
        hass.states.async_set("sensor.room_temp", f"{value}", {"unit_of_measurement": "°C"})
        await hass.async_block_till_done()
        room._update_temperature(dt_util.utcnow())  # a reading on every step, as in a busy house


async def test_long_drop_window_with_many_readings(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """1° in 25 minutes with a 30-minute window is an open window, however often it is read."""
    entry = await _setup(
        hass, freezer, window_drop_detect=True, window_drop_degrees=1.0, window_drop_minutes=30
    )
    room = next(iter(entry.runtime_data.rooms.values()))
    await _tick(hass, freezer, 15)
    # 301 readings in 25 minutes (more than the 120 kept before by count).
    await _read_falling(hass, freezer, room, 25)
    assert room.current_temp == 19.0
    assert room.temp_drop.until is not None
    # Only the readings of the window (plus 15 minutes) are kept, as runs of one value.
    assert len(room.temp_drop.samples) <= 13

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_slow_drop_is_not_an_open_window(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """1° in 40 minutes with a 30-minute window: at most 0.8° in any 30 minutes, no window."""
    entry = await _setup(
        hass, freezer, window_drop_detect=True, window_drop_degrees=1.0, window_drop_minutes=30
    )
    room = next(iter(entry.runtime_data.rooms.values()))
    hass.states.async_set("sensor.room_temp", "20.0", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 15)
    await _read_falling(hass, freezer, room, 40)
    assert room.current_temp == 19.0
    assert room.temp_drop.until is None

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def _trv_room(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, trvs: dict[str, dict], **room: object
) -> MockConfigEntry:
    """A house with one room of TRVs (temperature commands), no room sensor."""
    await hass.config.async_set_time_zone("Europe/Bucharest")
    freezer.move_to("2026-10-12 09:00:00+00:00")
    for entity_id, attrs in trvs.items():
        hass.states.async_set(entity_id, "heat", attrs)
    hass.states.async_set("person.andrei", "home")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Home",
        options={"persons": ["person.andrei"], "nearby_zones": []},
        subentries_data=[
            {
                "data": {
                    "source": "climate",
                    "climates": list(trvs),
                    "command_mode": "temperature",
                    **room,
                },
                "subentry_type": SUBENTRY_ROOM,
                "title": "Office",
                "unique_id": None,
            }
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_a_trv_that_stops_is_not_an_open_window(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Without a room sensor, two TRVs (22 and 19 °C) give 20.5; one stopping is no window."""
    async_mock_service(hass, "climate", "set_temperature")
    base = {"hvac_modes": ["heat", "off"], "temperature": 21.0}
    entry = await _trv_room(
        hass,
        freezer,
        {
            "climate.trv_1": {**base, "current_temperature": 22.0},
            "climate.trv_2": {**base, "current_temperature": 19.0},
        },
        window_drop_detect=True,
        window_drop_degrees=1.0,
        window_drop_minutes=3,
    )
    room = next(iter(entry.runtime_data.rooms.values()))
    await _tick(hass, freezer, 15)
    assert room.current_temp == 20.5

    hass.states.async_set("climate.trv_1", "unavailable")
    await _tick(hass, freezer, 30)
    assert room.current_temp == 19.0
    assert room.temp_drop.until is None

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_an_older_command_reported_late_is_not_manual(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """21 °C is sent, then another value; the TRV reports the 21 only afterwards: no manual change."""
    calls = async_mock_service(hass, "climate", "set_temperature")
    trv = {
        "hvac_modes": ["heat", "off"],
        "current_temperature": 18.0,
        "temperature": 17.0,
        "target_temp_step": 0.5,
    }
    entry = await _trv_room(hass, freezer, {"climate.trv": trv})
    await _tick(hass, freezer, 15)
    assert calls[-1].data["temperature"] == 21.0

    # A change from the card for two hours: 23 °C is sent.
    await hass.services.async_call(
        DOMAIN,
        "set_override",
        {"room": "Office", "temperature": 23, "duration_hours": 2},
        blocking=True,
    )
    await _tick(hass, freezer, 5)
    assert calls[-1].data["temperature"] == 23.0
    # Only now the TRV reports the 21 sent before (a sleepy device, its own context).
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 21.0}, context=Context())
    await _tick(hass, freezer, 5)
    override = hass.states.get("binary_sensor.office_manual_change").attributes
    # The change from the card stays, with its duration (not one "on the device").
    assert override["origin"] == "card"
    assert override["until"] is not None

    # The TRV then shows 23 (the command sent again); once it has kept it, 21 set
    # by hand is a person's change again.
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 23.0}, context=Context())
    await _tick(hass, freezer, 6 * 60)
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 21.0}, context=Context())
    await _tick(hass, freezer, 5)
    override = hass.states.get("binary_sensor.office_manual_change").attributes
    assert override["origin"] == "device"

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_older_values_forgotten_once_the_last_is_confirmed(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Once the TRV reports the last command, an older value set by hand is a manual change."""
    calls = async_mock_service(hass, "climate", "set_temperature")
    trv = {
        "hvac_modes": ["heat", "off"],
        "current_temperature": 18.0,
        "temperature": 17.0,
        "target_temp_step": 0.5,
    }
    entry = await _trv_room(hass, freezer, {"climate.trv": trv})
    await _tick(hass, freezer, 15)
    assert calls[-1].data["temperature"] == 21.0
    await hass.services.async_call(
        DOMAIN,
        "set_override",
        {"room": "Office", "temperature": 23, "duration_hours": 2},
        blocking=True,
    )
    await _tick(hass, freezer, 5)
    assert calls[-1].data["temperature"] == 23.0
    # The TRV confirms 23 (the last command) ...
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 23.0}, context=Context())
    await _tick(hass, freezer, 5)
    assert hass.states.get("binary_sensor.office_manual_change").attributes["origin"] == "card"
    # ... and keeps it for a minute: then 21 set by hand is a person's change,
    # not the old command.
    await _tick(hass, freezer, 125)
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 21.0}, context=Context())
    await _tick(hass, freezer, 5)
    override = hass.states.get("binary_sensor.office_manual_change").attributes
    assert override["origin"] == "device"
    assert override["description"] == "21.0 °C"

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_a_trv_that_bounces_back_once_is_not_manual(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A TRV shows the new value at once, then reports the old one once more (Tuya TS0601)."""
    calls = async_mock_service(hass, "climate", "set_temperature")
    trv = {
        "hvac_modes": ["heat", "off"],
        "current_temperature": 18.0,
        "temperature": 17.0,
        "target_temp_step": 0.5,
    }
    entry = await _trv_room(hass, freezer, {"climate.trv": trv})
    await _tick(hass, freezer, 15)
    assert calls[-1].data["temperature"] == 21.0
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 21.0}, context=Context())
    await _tick(hass, freezer, 300)  # 21 confirmed long ago
    await hass.services.async_call(
        DOMAIN,
        "set_override",
        {"room": "Office", "temperature": 12, "duration_hours": 2},
        blocking=True,
    )
    await _tick(hass, freezer, 5)
    assert calls[-1].data["temperature"] == 12.0
    # 12 shown at once, then the old 21 once more, then 12 again.
    for value in (12.0, 21.0, 12.0):
        hass.states.async_set(
            "climate.trv", "heat", {**trv, "temperature": value}, context=Context()
        )
        await _tick(hass, freezer, 10)
    override = hass.states.get("binary_sensor.office_manual_change").attributes
    assert override["origin"] == "card"
    assert override["until"] is not None

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_a_level_named_like_another_level_keeps_the_schedule(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Eco named "home" (saved before the form refused it) does not turn home into eco."""
    entry = await _setup(hass, freezer, preset_names={"home": "Acasă", "eco": "home"})
    await _tick(hass, freezer, 15)
    decision = hass.states.get("sensor.bedroom_decision")
    # Monday noon: the default schedule has home.
    assert decision.attributes["preset"] == "home"
    assert hass.states.get("sensor.bedroom_target_temperature").state == "21.0"

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_turned_off_by_hand_right_after_on_is_manual(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The integration turns a TRV on; a person turns it off within the minute: manual."""
    async_mock_service(hass, "climate", "set_temperature")
    modes = async_mock_service(hass, "climate", "set_hvac_mode")
    trv = {"hvac_modes": ["heat", "off"], "current_temperature": 18.0, "temperature": 21.0}
    hass.states.async_set("climate.trv", "off", trv)
    entry = await _trv_room(hass, freezer, {"climate.trv": trv})
    hass.states.async_set("climate.trv", "off", trv)
    await _tick(hass, freezer, 15)
    assert modes and modes[-1].data["hvac_mode"] == "heat"
    hass.states.async_set("climate.trv", "heat", trv, context=Context())
    await _tick(hass, freezer, 10)
    assert hass.states.get("binary_sensor.office_manual_change").state == "off"
    # Turned off by hand 20 seconds later: respected as a manual change.
    hass.states.async_set("climate.trv", "off", trv, context=Context())
    await _tick(hass, freezer, 10)
    override = hass.states.get("binary_sensor.office_manual_change").attributes
    assert override["origin"] == "device"
    assert override["description"] == "turned off"

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_guests_suspend_every_vacation(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A planned vacation and the vacation mode wait while guest mode is on."""
    entry = await _setup(hass, freezer)
    await _tick(hass, freezer, 15)
    end = dt_util.now() + timedelta(days=3)
    await hass.services.async_call(DOMAIN, "set_vacation", {"end": end}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.bedroom_decision").state == "vacation"

    async def guests(on: bool) -> None:
        await hass.services.async_call(
            "switch",
            "turn_on" if on else "turn_off",
            {"entity_id": "switch.home_guest_mode"},
            blocking=True,
        )
        await hass.async_block_till_done()

    # Guests: the schedule (home at noon); the vacation waits.
    await guests(True)
    assert hass.states.get("sensor.bedroom_decision").state == "schedule"
    presence = hass.states.get("sensor.home_presence").attributes
    assert presence["vacation_active"] is False
    assert presence["vacation_suspended"] is True
    # Guests gone: the vacation goes on, with its dates.
    await guests(False)
    assert hass.states.get("sensor.bedroom_decision").state == "vacation"

    # The same with the vacation mode.
    await hass.services.async_call(DOMAIN, "set_vacation", {}, blocking=True)
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.home_mode", "option": "vacation"},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert hass.states.get("sensor.bedroom_decision").state == "vacation"
    await guests(True)
    assert hass.states.get("sensor.bedroom_decision").state == "schedule"
    await guests(False)
    assert hass.states.get("sensor.bedroom_decision").state == "vacation"

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


@pytest.mark.parametrize(
    ("source", "at_home", "away"),
    [("person.andrei", "home", "not_home"), ("binary_sensor.occupied", "on", "off")],
)
async def test_automatic_vacation_goes_on_after_the_guests(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, source: str, at_home: str, away: str
) -> None:
    """Guests suspend the automatic vacation; after them it goes on at once."""
    options = {"house_occupancy": source} if source.startswith("binary_sensor.") else {}
    hass.states.async_set(source, at_home)
    entry = await _setup(hass, freezer, house_options=options)
    entry.runtime_data.options["auto_vacation_hours"] = 1.0
    await _tick(hass, freezer, 15)
    hass.states.async_set(source, away)
    await _tick(hass, freezer, 11 * 60)
    await _tick(hass, freezer, 3600)
    assert hass.states.get("sensor.bedroom_decision").state == "vacation"

    async def guests(on: bool) -> None:
        await hass.services.async_call(
            "switch",
            "turn_on" if on else "turn_off",
            {"entity_id": "switch.home_guest_mode"},
            blocking=True,
        )
        await hass.async_block_till_done()

    await guests(True)
    assert hass.states.get("sensor.bedroom_decision").state == "schedule"
    assert hass.states.get("sensor.home_presence").attributes["vacation_suspended"] is True
    await _tick(hass, freezer, 2 * 3600)
    await guests(False)
    assert hass.states.get("sensor.home_presence").state == "far"
    assert hass.states.get("sensor.bedroom_decision").state == "vacation"

    # Someone of the people comes by while guests are there and leaves again:
    # after the guests the automatic vacation comes back all the same.
    await guests(True)
    hass.states.async_set(source, at_home)
    await _tick(hass, freezer, 30)
    hass.states.async_set(source, away)
    await _tick(hass, freezer, 30)
    await guests(False)
    assert hass.states.get("sensor.bedroom_decision").state == "vacation"
    # Someone of the people is home when the guests leave: no vacation.
    await guests(True)
    hass.states.async_set(source, at_home)
    await _tick(hass, freezer, 30)
    await guests(False)
    assert hass.states.get("sensor.bedroom_decision").state == "schedule"

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_trv_limit_is_not_a_manual_change(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The TRV applies its own maximum (25) to a boost of 28: a limit, not a manual change."""
    trv = {
        "hvac_modes": ["heat", "off"],
        "current_temperature": 23.0,
        "temperature": 21.0,
        "max_temp": 35.0,
        "target_temp_step": 0.5,
    }
    hass.states.async_set("climate.trv", "heat", trv)
    hass.states.async_set("sensor.office_temp", "20.9", {"unit_of_measurement": "°C"})
    calls = async_mock_service(hass, "climate", "set_temperature")
    # A house maximum of 30 °C, so the boost of 28 °C is sent as it is.
    entry = await _boost_house(hass, freezer, {"trv_boost_temperature": 28}, max_temp=30)
    room = next(iter(entry.runtime_data.rooms.values()))
    await _tick(hass, freezer, 15)
    await _room_temp(hass, freezer, 20.8)
    assert calls[-1].data["temperature"] == 28.0
    # The TRV holds 25 (its own Max temperature), with its own context.
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 25.0}, context=Context())
    await _tick(hass, freezer, 5)
    assert hass.states.get("binary_sensor.office_manual_change").state == "off"
    assert any(a["code"] == "device_limit_max" for a in room.house.alerts_for(room))
    # The demand ends (the target again), then the next boost is sent within the limit.
    await _room_temp(hass, freezer, 21.2)
    assert calls[-1].data["temperature"] == 21.0
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 21.0}, context=Context())
    await _tick(hass, freezer, 5)
    await _room_temp(hass, freezer, 20.8)
    assert calls[-1].data["temperature"] == 25.0
    assert hass.states.get("binary_sensor.office_manual_change").state == "off"

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


@pytest.mark.parametrize("after", [30, 10 * 60, 60 * 60])
async def test_lower_value_after_an_accepted_boost_is_a_manual_change(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, after: int
) -> None:
    """The TRV showed the boost (28), then a person turns it to 23: a manual change.

    It accepted 28, so 23 is not its maximum: no limit is learned, no alert.
    Tried 30 seconds, 10 minutes and 1 hour after the TRV showed 28.
    """
    trv = {
        "hvac_modes": ["heat", "off"],
        "current_temperature": 23.0,
        "temperature": 21.0,
        "max_temp": 35.0,
        "target_temp_step": 0.5,
    }
    hass.states.async_set("climate.trv", "heat", trv)
    hass.states.async_set("sensor.office_temp", "20.9", {"unit_of_measurement": "°C"})
    calls = async_mock_service(hass, "climate", "set_temperature")
    entry = await _boost_house(hass, freezer, {"trv_boost_temperature": 28}, max_temp=30)
    room = next(iter(entry.runtime_data.rooms.values()))
    await _tick(hass, freezer, 15)
    await _room_temp(hass, freezer, 20.8)
    assert calls[-1].data["temperature"] == 28.0
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 28.0}, context=Context())
    await _tick(hass, freezer, after)
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 23.0}, context=Context())
    await _tick(hass, freezer, 5)
    assert hass.states.get("binary_sensor.office_manual_change").state == "on"
    assert not any(a["code"] == "device_limit_max" for a in room.house.alerts_for(room))
    assert room.limits.limits.get("climate.trv", {}).get("max") is None

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_higher_value_after_accepted_frost_is_a_manual_change(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Mode Off sends frost protection (7), the TRV shows it, then a person sets 10.

    10 is below the lowest level (away, 12 by default), but the TRV accepted 7:
    a manual change, not its minimum.
    """
    trv = {
        "hvac_modes": ["heat"],
        "current_temperature": 21.0,
        "temperature": 21.0,
        "max_temp": 35.0,
        "min_temp": 5.0,
        "target_temp_step": 0.5,
    }
    hass.states.async_set("climate.trv", "heat", trv)
    hass.states.async_set("sensor.office_temp", "21.5", {"unit_of_measurement": "°C"})
    calls = async_mock_service(hass, "climate", "set_temperature")
    entry = await _boost_house(hass, freezer, {})
    room = next(iter(entry.runtime_data.rooms.values()))
    await _tick(hass, freezer, 15)
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.home_mode", "option": "off"},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert calls[-1].data["temperature"] == 7.0
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 7.0}, context=Context())
    await _tick(hass, freezer, 60)
    hass.states.async_set("climate.trv", "heat", {**trv, "temperature": 10.0}, context=Context())
    await _tick(hass, freezer, 5)
    assert not any(a["code"] == "device_limit_min" for a in room.house.alerts_for(room))
    assert room.limits.limits.get("climate.trv", {}).get("min") is None

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_trv_already_at_its_limit_is_learned_without_a_report(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The TRV already holds 25 (its own maximum) when 28 is sent: no change is reported.

    The verification learns the limit instead of telling that it was not
    accepted, and 28 is no longer sent again and again.
    """
    trv = {
        "hvac_modes": ["heat", "off"],
        "current_temperature": 23.0,
        "temperature": 25.0,
        "max_temp": 35.0,
        "target_temp_step": 0.5,
    }
    hass.states.async_set("climate.trv", "heat", trv)
    hass.states.async_set("sensor.office_temp", "20.8", {"unit_of_measurement": "°C"})
    calls = async_mock_service(hass, "climate", "set_temperature")
    entry = await _boost_house(hass, freezer, {"trv_boost_temperature": 28}, max_temp=30)
    room = next(iter(entry.runtime_data.rooms.values()))
    await _tick(hass, freezer, 15)
    assert calls[-1].data["temperature"] == 28.0
    # The first check (2 minutes later) sends it again (the TRV may just be slow);
    # the second one sees 25 still held: a limit, learned instead of the alert.
    await _tick(hass, freezer, 125)
    assert not any(a["code"] == "device_limit_max" for a in room.house.alerts_for(room))
    await _tick(hass, freezer, 125)
    assert any(a["code"] == "device_limit_max" for a in room.house.alerts_for(room))
    sent = len(calls)
    assert not any(a["code"] == "not_accepted" for a in room.house.alerts_for(room))
    # Nothing more is sent while the TRV holds its limit.
    for _ in range(3):
        await _room_temp(hass, freezer, 20.8)
    assert len(calls) == sent
    assert hass.states.get("binary_sensor.office_manual_change").state == "off"

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_diagnostics_show_the_thermal_model(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The diagnostics show the learned thermal model and every inertia candidate."""
    from custom_components.advanced_climate.diagnostics import (
        async_get_config_entry_diagnostics,
    )

    entry = await _setup(hass, freezer)
    room = next(iter(entry.runtime_data.rooms.values()))
    data = await async_get_config_entry_diagnostics(hass, entry)
    model = data["state"]["rooms"][room.name]["thermal_model"]
    assert model["learned"] is False
    assert model["heating_per_hour"] == 1.0
    assert [(c["inertia_minutes"], c["inertia_fade_minutes"]) for c in model["candidates"]] == [
        (0.0, 0.0), (10.0, 10.0), (20.0, 20.0), (30.0, 30.0), (45.0, 45.0), (60.0, 60.0),
        (90.0, 90.0), (120.0, 120.0), (150.0, 150.0), (180.0, 180.0), (210.0, 210.0),
        (240.0, 240.0), (300.0, 300.0), (360.0, 360.0), (480.0, 480.0), (720.0, 720.0),
        # Warming faster than cooling.
        (10.0, 30.0), (10.0, 60.0), (15.0, 45.0), (20.0, 60.0), (30.0, 90.0),
        (60.0, 180.0), (120.0, 360.0), (180.0, 540.0),
    ]  # fmt: skip

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_room_with_its_own_heat_does_not_start_the_heat_source(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """An electric room (not on the heat source) neither starts the boiler nor waits for it."""
    await hass.config.async_set_time_zone("Europe/Bucharest")
    freezer.move_to("2026-10-12 09:00:00+00:00")
    async_mock_service(hass, "climate", "set_temperature")
    assert await async_setup_component(
        hass, "input_boolean", {"input_boolean": {"boiler": {}, "bath_heater": {}}}
    )
    hass.states.async_set("person.andrei", "home")
    hass.states.async_set("sensor.bath_temp", "18.0", {"unit_of_measurement": "°C"})
    hass.states.async_set(
        "climate.trv",
        "heat",
        {
            "hvac_modes": ["heat", "off"],
            "current_temperature": 22.0,
            "temperature": 21.0,
            "hvac_action": "idle",
        },
    )
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Home",
        options={
            "persons": ["person.andrei"],
            "nearby_zones": [],
            "boiler_entity": "input_boolean.boiler",
        },
        subentries_data=[
            {
                "data": {
                    "source": "climate",
                    "climates": ["climate.trv"],
                    "command_mode": "temperature",
                },
                "subentry_type": SUBENTRY_ROOM,
                "title": "Office",
                "unique_id": None,
            },
            {
                "data": {
                    "source": "switch",
                    "switches": ["input_boolean.bath_heater"],
                    "climates": [],
                    "temperature_sensors": ["sensor.bath_temp"],
                    "use_house_source": False,
                },
                "subentry_type": SUBENTRY_ROOM,
                "title": "Bath",
                "unique_id": None,
            },
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await _tick(hass, freezer, 15)
    house = entry.runtime_data
    bath = next(r for r in house.rooms.values() if r.name == "Bath")
    # The bath is cold and heats with its own heater; the boiler stays off.
    assert bath.heat_demand
    assert hass.states.get("input_boolean.bath_heater").state == "on"
    assert hass.states.get("input_boolean.boiler").state == "off"
    # It heats although the boiler is off, and the house still asks for heat.
    assert bath.heating
    assert house.heat_demand

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def _alert_house(hass, freezer, **options):
    """A house with one relay room and the given alert options."""
    entry = await _setup(hass, freezer, house_options=options)
    await _tick(hass, freezer, 15)
    house = entry.runtime_data
    return entry, house, next(iter(house.rooms.values()))


async def test_alerts_by_category(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Important alerts, warnings and information go to their own recipients."""
    phone = async_mock_service(hass, "notify", "mobile_app_phone")
    email = async_mock_service(hass, "notify", "email")
    entry, house, room = await _alert_house(
        hass,
        freezer,
        notify_critical=["notify.mobile_app_phone"],
        notify_warning=["notify.email"],
        notify_info=["notify.mobile_app_phone", "notify.email"],
    )
    house.notify(
        "dev",
        "x",
        code="device_unavailable",
        params={"entity": "climate.trv", "minutes": 15},
        room=room.id,
    )
    house.notify("win", "x", code="window_long", params={"minutes": 30}, room=room.id)
    house.inform("auto_vacation_on")
    await hass.async_block_till_done()
    assert [c.data["message"] for c in phone] == [
        "Bedroom: climate.trv has been unavailable for more than 15 min.",
        "Everyone has been away for a long time: the automatic vacation started.",
    ]
    assert [c.data["message"] for c in email] == [
        "Bedroom: A window has been open for more than 30 min.",
        "Everyone has been away for a long time: the automatic vacation started.",
    ]
    assert phone[0].data["title"] == "Home"
    # The phone gets a tag, so the end of the alert replaces it.
    assert phone[0].data["data"] == {"tag": "advanced_climate_dev", "group": "advanced_climate"}
    assert "data" not in email[0].data
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_alerts_resolved(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """The end of an alert is told when worth it; a setting alert ends silently."""
    phone = async_mock_service(hass, "notify", "mobile_app_phone")
    entry, house, room = await _alert_house(
        hass,
        freezer,
        notify_critical=["notify.mobile_app_phone"],
        notify_warning=["notify.mobile_app_phone"],
    )
    house.notify("win", "x", code="window_long", params={"minutes": 30}, room=room.id)
    house.notify(
        "gap",
        "x",
        code="schedule_gap",
        params={"days": ["sat"], "dates": ["2026-10-17"]},
        room=room.id,
    )
    house.clear_alert("win")
    house.clear_alert("gap")
    house.clear_alert("never_sent")
    await hass.async_block_till_done()
    assert [c.data["message"] for c in phone] == [
        "Bedroom: A window has been open for more than 30 min.",
        "Bedroom: No active schedule profile: Saturday 2026-10-17; the room keeps its frost protection on those days.",
        "Bedroom: The window is closed again.",
    ]
    assert phone[2].data["data"]["tag"] == "advanced_climate_win"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_alerts_resolved_off(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """With the end messages off, only the alert is sent."""
    phone = async_mock_service(hass, "notify", "mobile_app_phone")
    entry, house, room = await _alert_house(
        hass, freezer, notify_warning=["notify.mobile_app_phone"], notify_resolved=False
    )
    house.notify("win", "x", code="window_long", params={"minutes": 30}, room=room.id)
    house.clear_alert("win")
    await hass.async_block_till_done()
    assert len(phone) == 1
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_alerts_quiet_hours(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """In the quiet hours only important alerts go out; the rest wait, if still valid."""
    phone = async_mock_service(hass, "notify", "mobile_app_phone")
    entry, house, room = await _alert_house(
        hass,
        freezer,
        notify_critical=["notify.mobile_app_phone"],
        notify_warning=["notify.mobile_app_phone"],
        quiet_start="11:00:00",
        quiet_end="13:00:00",
    )
    # 12:00 local: quiet.
    house.notify(
        "src", "x", code="source_unavailable", params={"entity": "switch.boiler", "minutes": 15}
    )
    house.notify("win", "x", code="window_long", params={"minutes": 30}, room=room.id)
    house.notify(
        "bat", "x", code="battery_low", params={"device": "TRV", "level": 10}, room=room.id
    )
    house.clear_alert("bat")  # ended before morning: never told, nor its end
    await hass.async_block_till_done()
    assert [c.data["message"] for c in phone] == [
        "The heat source switch.boiler has been unavailable for more than 15 min: no heating, not even frost protection."
    ]
    await _tick(hass, freezer, 3600 + 60)  # 13:01
    await hass.async_block_till_done()
    assert [c.data["message"] for c in phone][1:] == [
        "Bedroom: A window has been open for more than 30 min."
    ]
    assert not house.notifier.deferred
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_alerts_in_romanian_and_legacy_service(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The texts follow the language of Home Assistant; the one service of before still works."""
    hass.config.language = "ro"
    phone = async_mock_service(hass, "notify", "mobile_app_phone")
    entry, house, room = await _alert_house(hass, freezer, notify_service="notify.mobile_app_phone")
    house.notify("win", "x", code="window_long", params={"minutes": 30}, room=room.id)
    house.inform("auto_vacation_off")  # no information with the old setting
    await hass.async_block_till_done()
    assert [c.data["message"] for c in phone] == [
        "Bedroom: O fereastră e deschisă de peste 30 min."
    ]
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_alerts_without_recipients(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Without recipients the alerts are Home Assistant notifications, dismissed at their end."""
    entry, house, room = await _alert_house(hass, freezer)
    house.notify("win", "x", code="window_long", params={"minutes": 30}, room=room.id)
    house.inform("auto_vacation_on")
    await hass.async_block_till_done()
    from homeassistant.components import persistent_notification

    shown = persistent_notification._async_get_or_create_notifications(hass)
    assert list(shown) == ["advanced_climate_win"]
    assert (
        shown["advanced_climate_win"]["message"]
        == "Bedroom: A window has been open for more than 30 min."
    )
    house.clear_alert("win")
    await hass.async_block_till_done()
    assert not persistent_notification._async_get_or_create_notifications(hass)
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_auto_vacation_is_told(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """The start and the end of the automatic vacation are information."""
    phone = async_mock_service(hass, "notify", "mobile_app_phone")
    entry, house, _room = await _alert_house(
        hass,
        freezer,
        notify_info=["notify.mobile_app_phone"],
        auto_vacation_hours=2,
        departure_delay=0,
    )
    hass.states.async_set("person.andrei", "not_home")
    for _ in range(4):
        await _tick(hass, freezer, 3600)
    assert house.auto_vacation
    hass.states.async_set("person.andrei", "home")
    await _tick(hass, freezer, 60)
    assert not house.auto_vacation
    assert [c.data["message"] for c in phone] == [
        "Everyone has been away for a long time: the automatic vacation started.",
        "The automatic vacation ended.",
    ]
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_alerts_by_email_addresses(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Addresses written after a mail service go as its target (Google Mail needs them)."""
    sent = []

    async def gmail(call):
        if not call.data.get("target"):
            raise ValueError("recipient address required")
        sent.append(call.data)

    hass.services.async_register("notify", "me_gmail_com", gmail)
    entry, house, room = await _alert_house(
        hass, freezer, notify_warning=["notify.me_gmail_com: ana@example.com; ion@example.com"]
    )
    house.notify("win", "x", code="window_long", params={"minutes": 30}, room=room.id)
    await hass.async_block_till_done()
    assert sent == [
        {
            "title": "Home",
            "message": "Bedroom: A window has been open for more than 30 min.",
            "target": ["ana@example.com", "ion@example.com"],
        }
    ]
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_frost_protection_is_told(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A room that falls below the frost protection temperature is a warning; its end is told."""
    phone = async_mock_service(hass, "notify", "mobile_app_phone")
    entry, house, _room = await _alert_house(
        hass, freezer, notify_warning=["notify.mobile_app_phone"]
    )
    await house.async_set_mode("off")
    hass.states.async_set("sensor.room_temp", "6.8", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 60)
    assert not phone  # just under it: the heating keeps it
    hass.states.async_set("sensor.room_temp", "5.0", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 60)
    hass.states.async_set("sensor.room_temp", "6.8", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 60)
    hass.states.async_set("sensor.room_temp", "7.2", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 60)
    assert [c.data["message"] for c in phone] == [
        "Bedroom: The room is 5.0°, below the frost protection temperature (7.0°): the heating cannot keep it.",
        "Bedroom: The room is back at the frost protection temperature.",
    ]
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_long_pause_is_reminded(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """A pause left on is a warning after the hours set, then once a day; resuming ends it quietly."""
    phone = async_mock_service(hass, "notify", "mobile_app_phone")
    entry, house, _room = await _alert_house(
        hass, freezer, notify_warning=["notify.mobile_app_phone"], pause_remind_hours=12
    )
    await house.async_set_pause(True)
    await _tick(hass, freezer, 11 * 3600)
    assert not phone
    await _tick(hass, freezer, 3600 + 60)
    assert [c.data["message"] for c in phone] == [
        "The heating has been paused for more than 12 h: only frost protection works."
    ]
    for _ in range(24):
        await _tick(hass, freezer, 3600)
    assert len(phone) == 2  # once a day
    # The room sensor still reports (else, a day and a half later, it is silent).
    hass.states.async_set("sensor.room_temp", "18.0", {"unit_of_measurement": "°C"})
    await house.async_set_pause(False)
    await _tick(hass, freezer, 60)
    assert len(phone) == 2
    assert house.paused_since is None
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_house_events_are_told(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Season, guests that end by themselves, a planned vacation and its preheating."""
    from custom_components.advanced_climate.house import House

    season = {"on": True}
    monkeypatch.setattr(House, "season_active", property(lambda self: season["on"]))
    phone = async_mock_service(hass, "notify", "mobile_app_phone")
    entry, house, _room = await _alert_house(
        hass,
        freezer,
        notify_info=["notify.mobile_app_phone"],
        guest_expire_hours=1,
        vacation_preheat_hours=4,
    )
    season["on"] = False
    await _tick(hass, freezer, 60)
    season["on"] = True
    await _tick(hass, freezer, 60)
    await house.async_set_guest(True)
    await _tick(hass, freezer, 3600 + 60)
    now = dt_util.utcnow()
    await house.async_set_vacation(now + timedelta(hours=1), now + timedelta(hours=10))
    await _tick(hass, freezer, 3600 + 60)
    await _tick(hass, freezer, 5 * 3600)
    assert [c.data["message"] for c in phone] == [
        "The heating season ended: no heating until it starts again.",
        "The heating season started.",
        "Guest mode ended by itself: the house follows the people again.",
        "The vacation started: every room is set to away.",
        "The vacation ends soon: the house is warmed up for your return.",
    ]
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_window_timings_of_the_guide(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Guide, chapter 9: open after 60 s, closed after 30 s, alert after 30 minutes."""
    entry, calls, _trv = await _window_trv_house(hass, freezer)
    house = entry.runtime_data
    room = next(iter(house.rooms.values()))
    decision = "sensor.office_decision"
    assert calls[-1].data["temperature"] == 21.0

    # Airing shorter than the open delay is ignored.
    hass.states.async_set("binary_sensor.window", "on")
    await _tick(hass, freezer, 50)
    assert hass.states.get(decision).state != "window_open"
    hass.states.async_set("binary_sensor.window", "off")
    await _tick(hass, freezer, 30)
    hass.states.async_set("binary_sensor.window", "on")
    await _tick(hass, freezer, 50)
    assert not room.window_open  # the delay started again
    await _tick(hass, freezer, 11)
    assert room.window_open
    await _tick(hass, freezer, 1)  # the evaluation the window asked for
    assert hass.states.get(decision).state == "window_open"
    assert calls[-1].data["temperature"] == 7.0  # frost protection (default action)

    # Closed: still open for the close delay, then the schedule again.
    hass.states.async_set("binary_sensor.window", "off")
    await _tick(hass, freezer, 20)
    assert room.window_open
    await _tick(hass, freezer, 11)
    assert not room.window_open
    await _tick(hass, freezer, 1)
    assert hass.states.get(decision).state != "window_open"
    assert calls[-1].data["temperature"] == 21.0

    # Open longer than 30 minutes while heating matters: an alert, until closed.
    hass.states.async_set("binary_sensor.window", "on")
    await _tick(hass, freezer, 65)
    assert f"window_{room.id}" not in house.active_alerts
    for _ in range(28):
        await _tick(hass, freezer, 60)
    assert f"window_{room.id}" not in house.active_alerts
    for _ in range(8):  # the next evaluation after 30 minutes
        await _tick(hass, freezer, 60)
    assert house.active_alerts[f"window_{room.id}"]["code"] == "window_long"
    hass.states.async_set("binary_sensor.window", "off")
    await _tick(hass, freezer, 35)
    assert f"window_{room.id}" not in house.active_alerts

    # Warm outside: with "Ignore windows above" an open window does not count.
    hass.states.async_set("sensor.outdoor", "22", {"unit_of_measurement": "°C"})
    house.options["outdoor_sensor"] = "sensor.outdoor"
    house.options["window_ignore_above"] = 18
    hass.states.async_set("binary_sensor.window", "on")
    await _tick(hass, freezer, 65)
    assert not room.window_open
    assert calls[-1].data["temperature"] == 21.0

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_mold_alert_needs_humidity_and_outdoor(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Mold risk: told after an hour of a humid cold wall, only with both sensors."""
    hass.states.async_set("sensor.outdoor", "0.0", {"unit_of_measurement": "°C"})
    hass.states.async_set("sensor.room_humidity", "70", {"unit_of_measurement": "%"})
    entry = await _setup(
        hass,
        freezer,
        house_options={"outdoor_sensor": "sensor.outdoor"},
        humidity_sensor="sensor.room_humidity",
    )
    house = entry.runtime_data
    room = next(iter(house.rooms.values()))
    # Room 18 °C, outdoor 0 °C: the coldest wall is 12.6 °C, about 99 % humidity.
    await _tick(hass, freezer, 15)
    assert hass.states.get("sensor.bedroom_decision").attributes["surface_humidity"] > 80
    assert hass.states.get("sensor.bedroom_decision").attributes["humidity"] == 70.0
    for _ in range(30):
        await _tick(hass, freezer, 60)
    assert f"mold_{room.id}" not in house.active_alerts  # not yet an hour
    for _ in range(32):
        await _tick(hass, freezer, 60)
    alert = house.active_alerts[f"mold_{room.id}"]
    assert alert["code"] == "mold_risk"

    # The humidity sensor or the outdoor sensor unavailable for a while: the risk
    # is not known, so the alert stays (it is not told as ended).
    hass.states.async_set("sensor.room_humidity", "unavailable")
    for _ in range(10):
        await _tick(hass, freezer, 60)
    assert f"mold_{room.id}" in house.active_alerts
    assert hass.states.get("sensor.bedroom_decision").attributes["surface_humidity"] is None
    hass.states.async_set("sensor.room_humidity", "70", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.outdoor", "unavailable")
    for _ in range(10):
        await _tick(hass, freezer, 60)
    assert f"mold_{room.id}" in house.active_alerts
    hass.states.async_set("sensor.outdoor", "0.0", {"unit_of_measurement": "°C"})

    # Drier air: the alert ends (at the next look, within the reevaluation interval).
    hass.states.async_set("sensor.room_humidity", "40", {"unit_of_measurement": "%"})
    for _ in range(6):
        await _tick(hass, freezer, 60)
    assert f"mold_{room.id}" not in house.active_alerts
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_no_mold_alert_without_outdoor_temperature(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A humid room in a house without an outdoor temperature: no mold alert."""
    hass.states.async_set("sensor.room_humidity", "70", {"unit_of_measurement": "%"})
    entry = await _setup(hass, freezer, humidity_sensor="sensor.room_humidity")
    house = entry.runtime_data
    for _ in range(65):
        await _tick(hass, freezer, 60)
    assert not any(key.startswith("mold_") for key in house.active_alerts)
    assert hass.states.get("sensor.bedroom_decision").attributes["surface_humidity"] is None
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_no_mold_alert_without_humidity_sensor(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Without a humidity sensor in the room, no mold alert is ever told."""
    hass.states.async_set("sensor.outdoor", "0.0", {"unit_of_measurement": "°C"})
    entry = await _setup(hass, freezer, house_options={"outdoor_sensor": "sensor.outdoor"})
    house = entry.runtime_data
    for _ in range(65):
        await _tick(hass, freezer, 60)
    assert not any(key.startswith("mold_") for key in house.active_alerts)
    assert hass.states.get("sensor.bedroom_decision").attributes["surface_humidity"] is None
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_old_reset_buttons_are_removed(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The two reset buttons of versions before 2.6 are removed from the registry."""
    from homeassistant.helpers import entity_registry as er

    entry = await _setup(hass, freezer)
    room = next(iter(entry.runtime_data.rooms.values()))
    registry = er.async_get(hass)
    old = [
        registry.async_get_or_create(
            "button", DOMAIN, f"{room.id}_{key}", config_entry=entry
        ).entity_id
        for key in ("reset_heating_learning", "reset_cooling_learning")
    ]
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert all(registry.async_get(entity_id) is None for entity_id in old)
    assert hass.states.get("button.bedroom_reset_learning") is not None
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_room_returns_from_eco_after_presence_time(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A room empty for 30 min goes to eco; it follows the schedule again only
    after 10 min of presence without a break (a short visit keeps it in eco)."""
    hass.states.async_set("binary_sensor.motion", "off")
    entry = await _setup(
        hass,
        freezer,
        occupancy_sensors=["binary_sensor.motion"],
        occupancy_minutes=30,
        occupancy_return_minutes=10,
    )

    async def minutes(count: int) -> None:
        for _ in range(count):
            await _tick(hass, freezer, 60)

    def state() -> str:
        return hass.states.get("sensor.bedroom_decision").state

    await minutes(31)
    assert state() == "room_unoccupied"
    # A short visit: 3 minutes of presence, then gone.
    hass.states.async_set("binary_sensor.motion", "on")
    await minutes(3)
    assert state() == "room_unoccupied"
    hass.states.async_set("binary_sensor.motion", "off")
    await minutes(1)
    assert state() == "room_unoccupied"
    # Present again: the count starts again, so 9 minutes are not enough.
    hass.states.async_set("binary_sensor.motion", "on")
    await minutes(9)
    assert state() == "room_unoccupied"
    await minutes(3)
    assert state() == "schedule"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_room_returns_from_eco_at_once_by_default(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Without a presence time (0, the default) the room follows the schedule at once."""
    hass.states.async_set("binary_sensor.motion", "off")
    entry = await _setup(
        hass, freezer, occupancy_sensors=["binary_sensor.motion"], occupancy_minutes=30
    )
    for _ in range(31):
        await _tick(hass, freezer, 60)
    assert hass.states.get("sensor.bedroom_decision").state == "room_unoccupied"
    hass.states.async_set("binary_sensor.motion", "on")
    await _tick(hass, freezer, 1)
    assert hass.states.get("sensor.bedroom_decision").state == "schedule"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def _started(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Home Assistant has started (the entry was set up while it was starting)."""
    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await _tick(hass, freezer, 15)


async def test_no_temperature_right_after_a_start_raises_no_alert_until_the_first_periodic_check(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Sensors that have not reported yet after Home Assistant starts are no failure
    (#48): eco at once, the alert only if they still have no value at the first
    periodic check."""
    hass.set_state(CoreState.not_running)
    entry = await _setup(hass, freezer)
    hass.states.async_set("sensor.room_temp", "unavailable")
    await _started(hass, freezer)
    house = entry.runtime_data
    room = next(iter(house.rooms.values()))
    assert hass.states.get("sensor.bedroom_decision").state == "sensor_fallback"
    assert f"sensor_{room.id}" not in house.active_alerts
    # It reports before the first periodic check: no alert at all.
    hass.states.async_set("sensor.room_temp", "18.0", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 60)
    assert hass.states.get("sensor.bedroom_decision").state != "sensor_fallback"
    await _tick(hass, freezer, 5 * 60)
    assert f"sensor_{room.id}" not in house.active_alerts
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_a_sensor_that_never_comes_back_after_a_start_is_told_at_the_first_periodic_check(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A sensor dead before the restart still gets its alert, at the first periodic check;
    set up while Home Assistant runs, at once."""
    hass.set_state(CoreState.not_running)
    entry = await _setup(hass, freezer)
    hass.states.async_set("sensor.room_temp", "unavailable")
    await _started(hass, freezer)
    house = entry.runtime_data
    room = next(iter(house.rooms.values()))
    assert f"sensor_{room.id}" not in house.active_alerts
    await _tick(hass, freezer, 5 * 60)
    assert house.active_alerts[f"sensor_{room.id}"]["code"] == "sensor_unavailable"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_the_heat_source_is_not_started_by_a_restored_state_after_a_start(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A TRV still showing its old "heating" after Home Assistant starts does not start
    the heat source for a few seconds (#48): it stays as found until the first
    periodic check, and follows the rooms from then on."""
    trv = {"hvac_modes": ["heat", "off"], "current_temperature": 22.0, "temperature": 21.0}
    hass.set_state(CoreState.not_running)
    hass.states.async_set("climate.trv", "heat", {**trv, "hvac_action": "heating"})
    entry = await _trv_house(hass, freezer)
    await _started(hass, freezer)
    house = entry.runtime_data
    room = next(iter(house.rooms.values()))
    assert room.heat_demand  # from the restored state
    assert hass.states.get("input_boolean.boiler").state == "off"
    # It reports: idle. Nothing ever started.
    hass.states.async_set("climate.trv", "heat", {**trv, "hvac_action": "idle"})
    await _tick(hass, freezer, 60)
    assert hass.states.get("input_boolean.boiler").state == "off"
    # Really heating later: the heat source follows, from the first periodic check.
    hass.states.async_set("climate.trv", "heat", {**trv, "hvac_action": "heating"})
    await _tick(hass, freezer, 60)
    assert hass.states.get("input_boolean.boiler").state == "off"
    await _tick(hass, freezer, 5 * 60)
    assert hass.states.get("input_boolean.boiler").state == "on"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_a_heat_source_found_running_after_a_start_is_left_until_the_first_periodic_check(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Found running and no room asking (yet): not stopped before the first periodic
    check; then stopped as usual."""
    trv = {"hvac_modes": ["heat", "off"], "current_temperature": 22.0, "temperature": 21.0}
    hass.set_state(CoreState.not_running)
    hass.states.async_set("climate.trv", "heat", {**trv, "hvac_action": "idle"})
    entry = await _trv_house(hass, freezer)
    await hass.services.async_call(
        "input_boolean", "turn_on", {"entity_id": "input_boolean.boiler"}, blocking=True
    )
    await _started(hass, freezer)
    assert hass.states.get("input_boolean.boiler").state == "on"
    await _tick(hass, freezer, 5 * 60)
    assert hass.states.get("input_boolean.boiler").state == "off"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_frost_protection_starts_the_heat_source_right_after_a_start(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Frost protection does not wait for the first periodic check."""
    cold = {"hvac_modes": ["heat", "off"], "current_temperature": 5.0, "temperature": 7.0}
    hass.set_state(CoreState.not_running)
    hass.states.async_set("climate.trv", "heat", {**cold, "hvac_action": "heating"})
    entry = await _trv_house(hass, freezer)
    # Mode off: only frost protection asks for heat.
    await hass.services.async_call(
        "select", "select_option", {"entity_id": "select.home_mode", "option": "off"}, blocking=True
    )
    await _started(hass, freezer)
    assert hass.states.get("input_boolean.boiler").state == "on"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_an_empty_room_stays_empty_over_a_restart(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The last presence is kept: empty before the restart, empty right after it, not
    30 more minutes on its schedule (#46); the count goes on from that presence."""
    hass.states.async_set("binary_sensor.motion", "off")
    entry = await _setup(
        hass, freezer, occupancy_sensors=["binary_sensor.motion"], occupancy_minutes=30
    )

    def state() -> str:
        return hass.states.get("sensor.bedroom_decision").state

    for _ in range(31):
        await _tick(hass, freezer, 60)
    assert state() == "room_unoccupied"
    assert await hass.config_entries.async_reload(entry.entry_id)
    await _tick(hass, freezer, 15)
    assert state() == "room_unoccupied"
    # Someone for a moment, gone 10 min before a restart: about 20 more minutes, not 30.
    hass.states.async_set("binary_sensor.motion", "on")
    await _tick(hass, freezer, 60)
    hass.states.async_set("binary_sensor.motion", "off")
    for _ in range(10):
        await _tick(hass, freezer, 60)
    assert state() == "schedule"
    assert await hass.config_entries.async_reload(entry.entry_id)
    for _ in range(14):
        await _tick(hass, freezer, 60)
    assert state() == "schedule"
    for _ in range(10):
        await _tick(hass, freezer, 60)
    assert state() == "room_unoccupied"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_a_presence_right_after_a_restart_counts_at_once(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Empty before the restart, someone there after it (or a sensor that was
    unavailable while the house started): no presence time to wait (#46)."""
    hass.states.async_set("binary_sensor.motion", "off")
    entry = await _setup(
        hass,
        freezer,
        occupancy_sensors=["binary_sensor.motion"],
        occupancy_minutes=30,
        occupancy_return_minutes=10,
    )
    for _ in range(31):
        await _tick(hass, freezer, 60)
    assert hass.states.get("sensor.bedroom_decision").state == "room_unoccupied"
    hass.states.async_set("binary_sensor.motion", "unavailable")
    assert await hass.config_entries.async_reload(entry.entry_id)
    await _tick(hass, freezer, 15)
    assert hass.states.get("sensor.bedroom_decision").state == "room_unoccupied"
    hass.states.async_set("binary_sensor.motion", "on")
    await _tick(hass, freezer, 15)
    assert hass.states.get("sensor.bedroom_decision").state == "schedule"
    # Later on, the presence time holds again.
    hass.states.async_set("binary_sensor.motion", "off")
    for _ in range(31):
        await _tick(hass, freezer, 60)
    hass.states.async_set("binary_sensor.motion", "on")
    for _ in range(3):
        await _tick(hass, freezer, 60)
    assert hass.states.get("sensor.bedroom_decision").state == "room_unoccupied"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_optimal_start_when_the_target_cannot_be_reached(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A heating too weak for the next level: the optimal start begins as early as it may."""
    from custom_components.advanced_climate.learning import ThermalModel

    entry = await _setup(
        hass,
        freezer,
        optimal_start=True,
        schedule="workday: 00:00 sleep, 13:00 home",
    )
    room = next(iter(entry.runtime_data.rooms.values()))
    # Learned: 0.5 °C/h of heating against 1 °C/h of loss, the room never warms.
    room.learner.constant_loss = True
    room.learner._model = ThermalModel(h=0.5, k=1.0, constant_loss=True, learned=True)
    await _tick(hass, freezer, 15)
    decision = hass.states.get("sensor.bedroom_decision")
    # Monday 12:00 local, home at 13:00: within the longest early start (120 min).
    assert decision.state == "optimal_start", decision.attributes["reason"]
    assert decision.attributes["next_estimate"]["minutes"] == 120
    assert decision.attributes["time_to_target"] is None
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_presence_time_with_two_sensors_and_before_eco(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Any occupancy sensor counts; the presence time applies only to a room in eco."""
    hass.states.async_set("binary_sensor.motion", "off")
    hass.states.async_set("binary_sensor.radar", "off")
    entry = await _setup(
        hass,
        freezer,
        occupancy_sensors=["binary_sensor.motion", "binary_sensor.radar"],
        occupancy_minutes=30,
        occupancy_return_minutes=10,
    )

    def state() -> str:
        return hass.states.get("sensor.bedroom_decision").state

    # Not in eco yet: a presence keeps the room on the schedule at once.
    for _ in range(20):
        await _tick(hass, freezer, 60)
    hass.states.async_set("binary_sensor.radar", "on")
    await _tick(hass, freezer, 60)
    hass.states.async_set("binary_sensor.radar", "off")
    await _tick(hass, freezer, 60)
    assert state() == "schedule"
    # 30 minutes empty: eco (the house wakes up for it).
    for _ in range(31):
        await _tick(hass, freezer, 60)
    assert state() == "room_unoccupied"
    # The other sensor counts too, after the presence time.
    hass.states.async_set("binary_sensor.motion", "on")
    for _ in range(9):
        await _tick(hass, freezer, 60)
    assert state() == "room_unoccupied"
    # The look at the change runs a second later, the wakeup a second after
    # the 10 minutes: by the next minute it is back on the schedule.
    for _ in range(3):
        await _tick(hass, freezer, 60)
    assert state() == "schedule"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


def _learned_cast_iron() -> object:
    """The learning of a room with cast iron radiators (inertia 60 min), as after a few days.

    No outdoor temperature in the test house: the loss is learned as a constant.
    """
    import math

    from custom_components.advanced_climate.learning import ThermalLearner

    learner = ThermalLearner()
    t0 = datetime(2026, 10, 1, tzinfo=dt_util.UTC)
    temp, q, on = 19.0, 0.0, False
    for i in range(4 * 1440):
        target = 21.0 if 360 <= i % 1440 < 1380 else 18.5
        u = 1.0 if on else 0.0
        q = u + (q - u) * math.exp(-1 / 60)
        temp += (2.0 * q - 0.05 * (temp - 5.0)) / 60
        reading = round(temp, 1)
        on = True if reading <= target - 0.3 else False if reading >= target + 0.3 else on
        if i % 5 == 0:
            learner.observe(t0 + timedelta(minutes=i), on, reading, None, False, False)
    assert learner.model.learned
    return learner


async def _cast_iron_afternoon(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, inertia: bool
) -> dict:
    """Three hours of a relay room with cast iron radiators, warming from 20.5 °C to 21 °C."""
    import math

    hass.states.async_set("sensor.room_temp", "20.5", {"unit_of_measurement": "°C"})
    entry = await _setup(hass, freezer, inertia_control=inertia)
    room = next(iter(entry.runtime_data.rooms.values()))
    room.learner = _learned_cast_iron()
    temp, q = 20.5, 0.0
    readings, stopped_at, reasons = [], None, set()
    for _ in range(180):
        on = hass.states.get("input_boolean.heater").state == "on"
        u = 1.0 if on else 0.0
        q = u + (q - u) * math.exp(-1 / 60)
        temp += (2.0 * q - 0.05 * (temp - 5.0)) / 60
        reading = round(temp, 1)
        readings.append(reading)
        hass.states.async_set("sensor.room_temp", str(reading), {"unit_of_measurement": "°C"})
        await _tick(hass, freezer, 60)
        if stopped_at is None and on and hass.states.get("input_boolean.heater").state == "off":
            stopped_at = reading
        reason = hass.states.get("sensor.bedroom_decision").attributes.get("no_heat_reason")
        if reason:
            reasons.add(reason["code"])
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    return {"peak": max(readings), "stopped_at": stopped_at, "reasons": reasons}


async def test_relay_band_alone_overshoots(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Cast iron radiators, inertia off: the band stops at 21.3 °C, the hot radiators go on."""
    band = await _cast_iron_afternoon(hass, freezer, inertia=False)
    assert band["stopped_at"] == 21.3
    assert band["peak"] >= 21.5
    assert "inertia" not in band["reasons"]


async def test_relay_stops_by_the_learned_inertia(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Cast iron radiators, inertia on: stopped early, the room ends at the top of the band.

    The same room without the inertia peaks at 21.6 °C (the test above).
    """
    model = await _cast_iron_afternoon(hass, freezer, inertia=True)
    assert model["stopped_at"] is not None and model["stopped_at"] <= 21.1
    assert model["peak"] <= 21.4


async def test_prediction_band_of_a_relay(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The card predicts a relay room by its hysteresis and the learned inertia."""
    entry = await _setup(hass, freezer)
    room = next(iter(entry.runtime_data.rooms.values()))
    room.learner = _learned_cast_iron()
    await hass.services.async_call(DOMAIN, "reevaluate", {}, blocking=True)
    await _tick(hass, freezer, 15)
    model = hass.states.get("sensor.bedroom_heating_rate").attributes["model"]
    assert model["band"] == [0.3, 0.3]
    assert model["inertia_control"] is True
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_prediction_band_of_a_trv_that_regulates_itself(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A TRV commanded by temperature, with hvac_action: no band, the card holds the target."""
    trv = {
        "hvac_modes": ["heat", "off"],
        "current_temperature": 20.0,
        "temperature": 21.0,
        "hvac_action": "heating",
    }
    hass.states.async_set("climate.trv", "heat", trv)
    hass.states.async_set("sensor.office_temp", "20.0", {"unit_of_measurement": "°C"})
    async_mock_service(hass, "climate", "set_temperature")
    entry = await _boost_house(hass, freezer, {"trv_boost": False})
    room = next(iter(entry.runtime_data.rooms.values()))
    room.learner = _learned_cast_iron()
    await hass.services.async_call(DOMAIN, "reevaluate", {}, blocking=True)
    await _tick(hass, freezer, 15)
    model = hass.states.get("sensor.office_heating_rate").attributes["model"]
    assert model["band"] is None
    assert model["inertia_control"] is False
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_explicit_house_occupancy_controls_room_presets(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    sensor = "binary_sensor.house_occupied"
    hass.states.async_set("binary_sensor.motion", "on")
    entry = await _setup(
        hass,
        freezer,
        house_options={
            "house_occupancy": sensor,
            "presence_sensors": ["binary_sensor.motion"],
            "departure_delay": 0,
        },
    )
    for state, expected in (
        (None, "home"),
        ("off", "far"),
        ("unknown", "home"),
        ("off", "far"),
        ("unavailable", "home"),
        ("off", "far"),
        ("on", "home"),
    ):
        if state is not None:
            hass.states.async_set(sensor, state)
        await _tick(hass, freezer, 15)
        assert hass.states.get("sensor.home_presence").state == expected
        decision = hass.states.get("sensor.bedroom_decision")
        assert decision.attributes["preset"] == ("away" if expected == "far" else "home")
    hass.states.async_set(sensor, "off")
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": "switch.home_guest_mode"}, blocking=True
    )
    await _tick(hass, freezer, 15)
    assert hass.states.get("sensor.home_presence").state == "home"
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": "switch.home_guest_mode"}, blocking=True
    )
    await _tick(hass, freezer, 15)
    assert hass.states.get("sensor.home_presence").state == "far"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_motion_alone_does_not_send_an_empty_people_list_away(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    sensor = "binary_sensor.motion"
    hass.states.async_set(sensor, "on")
    entry = await _setup(hass, freezer, house_options={"persons": [], "presence_sensors": [sensor]})
    await _tick(hass, freezer, 15)
    hass.states.async_set(sensor, "off")
    await _tick(hass, freezer, 12 * 60)
    assert hass.states.get("sensor.home_presence").state == "home"
    assert hass.states.get("sensor.bedroom_decision").attributes["preset"] == "home"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_house_occupancy_uses_its_own_departure_time(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    sensor = "binary_sensor.house_occupied"
    hass.states.async_set(sensor, "on")
    entry = await _setup(
        hass, freezer, house_options={"house_occupancy": sensor, "arrival_delay": 2}
    )
    await _tick(hass, freezer, 15)
    # The person has been home longer than the departure delay. Only the sensor decides.
    await _tick(hass, freezer, 12 * 60)
    hass.states.async_set(sensor, "off")
    await _tick(hass, freezer, 60)
    assert hass.states.get("sensor.home_presence").state == "home"
    await _tick(hass, freezer, 10 * 60)
    assert hass.states.get("sensor.home_presence").state == "far"
    hass.states.async_set(sensor, "on")
    await _tick(hass, freezer, 60)
    assert hass.states.get("sensor.home_presence").state == "far"
    await _tick(hass, freezer, 2 * 60 + 1)  # SHC wakes one second after the deadline.
    assert hass.states.get("sensor.home_presence").state == "home"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_clearing_house_occupancy_restores_people_and_presence_sensors(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    sensor = "binary_sensor.house_occupied"
    motion = "binary_sensor.motion"
    hass.states.async_set(sensor, "off")
    hass.states.async_set(motion, "off")
    entry = await _setup(
        hass,
        freezer,
        house_options={
            "house_occupancy": sensor,
            "presence_sensors": [motion],
            "departure_delay": 0,
        },
    )
    await _tick(hass, freezer, 15)
    assert hass.states.get("sensor.home_presence").state == "far"

    flow = hass.config_entries.options
    result = await flow.async_init(entry.entry_id)
    result = await flow.async_configure(result["flow_id"], {"next_step_id": "presence"})
    await flow.async_configure(
        result["flow_id"],
        {"persons": ["person.andrei"], "presence_sensors": [motion], "departure_delay": 0},
    )
    await _tick(hass, freezer, 15)
    assert "house_occupancy" not in entry.options
    assert hass.states.get("sensor.home_presence").state == "home"
    hass.states.async_set("person.andrei", "not_home")
    await _tick(hass, freezer, 15)
    assert hass.states.get("sensor.home_presence").state == "far"
    hass.states.async_set(motion, "on")
    await _tick(hass, freezer, 15)
    assert hass.states.get("sensor.home_presence").state == "home"
    assert await hass.config_entries.async_unload(entry.entry_id)
