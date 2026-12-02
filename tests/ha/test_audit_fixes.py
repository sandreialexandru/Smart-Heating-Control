"""The findings of the audit of 2 December 2026, each kept by a test."""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from tests.ha.test_ha_devices import TRV, _house, _tick, _unload

ROOM = {"source": "switch", "switches": ["input_boolean.heater"]}


# ------------------------------------------------- the departure delay (A3)
async def test_the_departure_delay_counts_from_the_presence_sensor_turned_off(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Everybody left an hour ago, but a presence sensor held the house home until
    now: the departure delay counts from now, not from when they left."""
    hass.states.async_set("input_boolean.heater", "off")
    hass.states.async_set("binary_sensor.mmwave", "on")
    entry = await _house(
        hass,
        freezer,
        [("Living", ROOM)],
        presence_sensors=["binary_sensor.mmwave"],
        departure_delay=10,
    )
    house = entry.runtime_data
    hass.states.async_set("person.andrei", "not_home")
    for _ in range(12):
        await _tick(hass, freezer, 300)
    assert house.presence.current == "home"  # the sensor holds it
    hass.states.async_set("binary_sensor.mmwave", "off")
    await _tick(hass, freezer, 60)
    assert house.presence.current == "home"  # the delay runs from now
    for _ in range(3):
        await _tick(hass, freezer, 300)
    assert house.presence.current != "home"
    await _unload(hass, entry)


async def test_the_end_of_guest_mode_is_not_a_new_departure(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The people left an hour ago; guest mode turned off on purpose: away at once."""
    hass.states.async_set("input_boolean.heater", "off")
    entry = await _house(hass, freezer, [("Living", ROOM)], departure_delay=10)
    house = entry.runtime_data
    await house.async_set_guest(True)
    hass.states.async_set("person.andrei", "not_home")
    for _ in range(12):
        await _tick(hass, freezer, 300)
    assert house.presence.current == "home"  # the guests hold it
    await house.async_set_guest(False)
    await _tick(hass, freezer, 60)
    assert house.presence.current != "home"
    await _unload(hass, entry)


# ------------------------------------------------- the offset calibration (A4)
async def test_the_offset_is_corrected_again_only_after_the_trv_reported(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A TRV that has not reported since the offset was written: its temperature
    does not have the offset in yet, so the same difference is not added again."""
    freezer.move_to("2026-10-12 08:59:00+00:00")  # the states below on the clock of the test
    zigbee = MockConfigEntry(domain="zha")
    zigbee.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=zigbee.entry_id, identifiers={("zha", "trv1")}, name="Office TRV"
    )
    registry = er.async_get(hass)
    registry.async_get_or_create(
        "climate", "zha", "trv1", device_id=device.id, suggested_object_id="trv"
    )
    registry.async_get_or_create(
        "number", "zha", "trv1_offset", device_id=device.id, suggested_object_id="trv_offset"
    )
    hass.states.async_set(
        "climate.trv", "heat", {**TRV, "current_temperature": 22.0, "hvac_action": "idle"}
    )
    hass.states.async_set("sensor.office_temp", "20.0", {"unit_of_measurement": "°C"})
    hass.states.async_set("number.trv_offset", "0.0", {"min": -5, "max": 5, "step": 0.1})
    async_mock_service(hass, "climate", "set_temperature")
    entry = await _house(
        hass,
        freezer,
        [
            (
                "Office",
                {
                    "source": "climate",
                    "climates": ["climate.trv"],
                    "command_mode": "temperature",
                    "temperature_sensors": ["sensor.office_temp"],
                    "calibration_mode": "offset",
                    "calibration_entities": ["number.trv_offset"],
                },
            )
        ],
    )
    written: list[float] = []

    @callback
    def _set_value(call: ServiceCall) -> None:
        written.append(call.data["value"])
        st = hass.states.get("number.trv_offset")
        hass.states.async_set("number.trv_offset", str(call.data["value"]), st.attributes)

    hass.services.async_register("number", "set_value", _set_value)
    # (The write at the start went to the number platform, not here.) The TRV
    # reports, still without an offset.
    await _tick(hass, freezer, 1)
    hass.states.async_set(
        "climate.trv", "heat", {**TRV, "current_temperature": 22.0, "hvac_action": "idle"}
    )
    await _tick(hass, freezer, 601)
    assert written == [-2.0]
    # Not reported since: nothing more (else −4, −6... up to the limit).
    for _ in range(6):
        await _tick(hass, freezer, 601)
    assert written == [-2.0]
    # It reports, with the offset in: right, nothing to correct.
    hass.states.async_set(
        "climate.trv", "heat", {**TRV, "current_temperature": 20.0, "hvac_action": "idle"}
    )
    await _tick(hass, freezer, 601)
    assert written == [-2.0]
    # The room changes: corrected again.
    hass.states.async_set("sensor.office_temp", "19.0", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 601)
    assert written == [-2.0, -3.0]
    await _unload(hass, entry)


# ------------------------------------------------- the removed house (A6)
async def test_a_removed_house_leaves_no_saved_state(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, hass_storage: dict
) -> None:
    hass.states.async_set("input_boolean.heater", "off")
    entry = await _house(hass, freezer, [("Living", ROOM)])
    await _tick(hass, freezer, 3600)  # saved by now
    key = f"advanced_climate.{entry.entry_id}"
    assert key in hass_storage
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert key not in hass_storage


# ------------------------------------------------- services on several rooms (A7)
async def test_a_refused_room_leaves_the_other_rooms_as_they_were(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A schedule for two rooms, one of which follows a helper: refused, and the
    first room keeps its schedule."""
    import pytest
    from homeassistant.exceptions import ServiceValidationError

    hass.states.async_set("climate.trv", "heat", TRV)
    hass.states.async_set("climate.trv2", "heat", TRV)
    hass.states.async_set("schedule.heating", "on", {})
    async_mock_service(hass, "climate", "set_temperature")
    entry = await _house(
        hass,
        freezer,
        [
            ("Office", {"source": "climate", "climates": ["climate.trv"]}),
            (
                "Kitchen",
                {
                    "source": "climate",
                    "climates": ["climate.trv2"],
                    "schedule_source": "helper",
                    "schedule_helper": "schedule.heating",
                },
            ),
        ],
    )
    house = entry.runtime_data
    office = next(r for r in house.rooms.values() if r.name == "Office")
    kitchen = next(r for r in house.rooms.values() if r.name == "Kitchen")
    kitchen_entity = next(
        e.entity_id
        for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        if e.config_subentry_id == kitchen.id
    )
    before = entry.subentries[office.id].data.get("schedule")
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            "advanced_climate",
            "set_schedule",
            {"room": "Office", "entity_id": [kitchen_entity], "schedule": "workday: 00:00 eco"},
            blocking=True,
        )
    await hass.async_block_till_done()
    assert entry.subentries[office.id].data.get("schedule") == before
    await _unload(hass, entry)


# ------------------------------------------------- the Workday days (A8)
async def test_days_already_read_from_workday_are_read_again(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A holiday added after the days were read is seen the next day, and at once
    when the Workday sensor changes."""
    from homeassistant.core import SupportsResponse

    holidays: set[str] = set()

    async def check_date(call: ServiceCall) -> dict:
        day = call.data["check_date"].isoformat()
        return {"binary_sensor.workday": {"workday": day not in holidays}}

    hass.services.async_register(
        "workday", "check_date", check_date, supports_response=SupportsResponse.ONLY
    )
    hass.states.async_set("binary_sensor.workday", "on")
    hass.states.async_set("input_boolean.heater", "off")
    entry = await _house(hass, freezer, [("Living", ROOM)], workday_sensor="binary_sensor.workday")
    house = entry.runtime_data
    assert house.workday_cache["2026-10-14"] is True
    holidays.add("2026-10-14")
    await _tick(hass, freezer, 3600)
    assert house.workday_cache["2026-10-14"] is True  # same day: not asked again
    hass.states.async_set("binary_sensor.workday", "on", {"changed": 1})
    await _tick(hass, freezer, 5)
    assert house.workday_cache["2026-10-14"] is False  # the sensor changed
    holidays.add("2026-10-15")
    for _ in range(24):
        await _tick(hass, freezer, 3600)
    assert house.workday_cache["2026-10-15"] is False  # a new day: asked again
    await _unload(hass, entry)


# ------------------------------------------------- relay on by hand at the maximum (B1)
async def test_a_relay_on_by_hand_ends_its_manual_change_at_the_maximum(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A relay turned on by hand is off at the maximum (25 °C by default), and the
    room follows its schedule again instead of staying in the manual change."""
    from homeassistant.core import Context

    from tests.ha.test_ha_setup import _setup
    from tests.ha.test_ha_setup import _tick as tick

    entry = await _setup(hass, freezer)
    hass.states.async_set("sensor.room_temp", "22.0", {"unit_of_measurement": "°C"})
    await tick(hass, freezer, 15)
    assert hass.states.get("input_boolean.heater").state == "off"  # home 21 °C
    await tick(hass, freezer, 120)
    hass.states.async_set("input_boolean.heater", "on", context=Context())
    await tick(hass, freezer, 15)
    assert hass.states.get("binary_sensor.bedroom_manual_change").state == "on"
    hass.states.async_set("sensor.room_temp", "30.0", {"unit_of_measurement": "°C"})
    await tick(hass, freezer, 15)
    assert hass.states.get("input_boolean.heater").state == "off"
    assert hass.states.get("binary_sensor.bedroom_manual_change").state == "off"
    assert hass.states.get("sensor.bedroom_decision").state == "schedule"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


# ------------------------------------------------- alerts over a restart (B2)
async def test_an_alert_sent_before_a_restart_is_not_sent_again_after_it(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Sent once, still applying after a restart: not sent again (no repeat), and
    the journal is read back."""
    sent = async_mock_service(hass, "notify", "phone")
    hass.states.async_set("input_boolean.heater", "off")
    entry = await _house(
        hass,
        freezer,
        [("Living", ROOM)],
        notify_warning="notify.phone",
        notify_critical="notify.phone",
    )
    entry.runtime_data.notifier.notify("test_alert", "Something", code="device_unavailable")
    await hass.async_block_till_done()
    assert len(sent) == 1
    await _unload(hass, entry)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await _tick(hass, freezer, 15)
    notifier = entry.runtime_data.notifier
    assert "test_alert" in notifier.sent_at
    assert any(e.get("key") == "test_alert" for e in notifier.journal)
    notifier.notify("test_alert", "Something", code="device_unavailable")
    await hass.async_block_till_done()
    assert len(sent) == 1
    await _unload(hass, entry)


# ------------------------------------------------- heating with no effect (B3)
async def test_no_effect_expects_with_the_outdoor_temperature_measured_meanwhile(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch
) -> None:
    """Started at 0 °C outside, then -10 °C: the expected rise is worked out with
    the mean measured over the watched hours, not with the start."""
    from custom_components.advanced_climate.learning import ThermalLearner, ThermalModel
    from tests.ha.test_ha_setup import _setup
    from tests.ha.test_ha_setup import _tick as tick

    asked: list[float | None] = []

    class Model(ThermalModel):
        def simulate(self, start, outdoor, *args, **kwargs):  # type: ignore[override]
            asked.append(outdoor)
            return start  # no rise expected: never told

    hass.states.async_set("sensor.outdoor", "0.0", {"unit_of_measurement": "°C"})
    entry = await _setup(
        hass,
        freezer,
        house_options={
            "alert_silent_hours": 0,
            "outdoor_sensor": "sensor.outdoor",
            "alert_no_effect_hours": 2,
        },
    )
    house = entry.runtime_data
    room = next(iter(house.rooms.values()))
    monkeypatch.setattr(ThermalLearner, "observe", lambda self, *a, **k: False)
    room.learner._model = Model(h=1.5, k=0.01, tau=0.0, learned=True)
    await tick(hass, freezer, 15)
    for step in range(13):
        hass.states.async_set("sensor.room_temp", "18.0", {"unit_of_measurement": "°C"})
        if step == 6:
            hass.states.async_set("sensor.outdoor", "-10.0", {"unit_of_measurement": "°C"})
        await tick(hass, freezer, 600)
    assert asked
    assert -6 < asked[-1] < -4  # half the time at 0, half at -10
    assert await hass.config_entries.async_unload(entry.entry_id)


# ------------------------------------------------- an unexpected device error (B5)
async def test_an_unexpected_error_of_one_device_does_not_stop_the_others(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, caplog
) -> None:
    async def turn(call: ServiceCall) -> None:
        ids = call.data["entity_id"]
        for entity_id in [ids] if isinstance(ids, str) else ids:
            if entity_id == "input_boolean.a":
                raise RuntimeError("broken")
            hass.states.async_set(entity_id, "on" if call.service == "turn_on" else "off")

    for service in ("turn_on", "turn_off"):
        hass.services.async_register("input_boolean", service, turn)
    hass.states.async_set("input_boolean.a", "off")
    hass.states.async_set("input_boolean.b", "off")
    hass.states.async_set("sensor.t", "18.0", {"unit_of_measurement": "°C"})
    entry = await _house(
        hass,
        freezer,
        [
            (
                "Living",
                {
                    "source": "switch",
                    "switches": ["input_boolean.a", "input_boolean.b"],
                    "temperature_sensors": ["sensor.t"],
                },
            )
        ],
    )
    await _tick(hass, freezer, 15)
    assert hass.states.get("input_boolean.b").state == "on"  # 18 °C, home 21 °C
    assert "Unexpected error of a device command" in caplog.text
    await _unload(hass, entry)


# ------------------------------------------------- the offset at its limit (A4)
async def test_an_offset_at_its_limit_is_told(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The offset is already −5 (its minimum) and the TRV still reads 10° more than
    the room sensor: told; once less is needed, the alert ends."""
    freezer.move_to("2026-10-12 08:59:00+00:00")
    zigbee = MockConfigEntry(domain="zha")
    zigbee.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=zigbee.entry_id, identifiers={("zha", "trv1")}, name="Office TRV"
    )
    registry = er.async_get(hass)
    registry.async_get_or_create(
        "climate", "zha", "trv1", device_id=device.id, suggested_object_id="trv"
    )
    registry.async_get_or_create(
        "number", "zha", "trv1_offset", device_id=device.id, suggested_object_id="trv_offset"
    )
    hass.states.async_set("climate.trv", "heat", {**TRV, "current_temperature": 30.0})
    hass.states.async_set("sensor.office_temp", "20.0", {"unit_of_measurement": "°C"})
    hass.states.async_set("number.trv_offset", "-5.0", {"min": -5, "max": 5, "step": 0.1})
    async_mock_service(hass, "climate", "set_temperature")
    async_mock_service(hass, "number", "set_value")
    entry = await _house(
        hass,
        freezer,
        [
            (
                "Office",
                {
                    "source": "climate",
                    "climates": ["climate.trv"],
                    "command_mode": "temperature",
                    "temperature_sensors": ["sensor.office_temp"],
                    "calibration_mode": "offset",
                    "calibration_entities": ["number.trv_offset"],
                },
            )
        ],
    )
    house = entry.runtime_data
    await _tick(hass, freezer, 601)
    alert = house.active_alerts["calibration_limit_number.trv_offset"]
    assert alert["code"] == "calibration_limit"
    assert alert["params"] == {"entity": "number.trv_offset", "value": "-5"}
    hass.states.async_set("climate.trv", "heat", {**TRV, "current_temperature": 19.0})
    await _tick(hass, freezer, 601)
    assert "calibration_limit_number.trv_offset" not in house.active_alerts
    await _unload(hass, entry)


# ------------------------------------------------- errors in a row (B6)
async def test_errors_in_a_row_of_a_room_are_told(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch
) -> None:
    """One error is not told; three in a row are; an evaluation without ends it."""
    hass.states.async_set("input_boolean.heater", "off")
    entry = await _house(hass, freezer, [("Living", ROOM)])
    house = entry.runtime_data
    room = next(iter(house.rooms.values()))
    key = f"room_errors_{room.id}"
    working = room.async_evaluate

    async def broken(now) -> None:
        raise RuntimeError("broken")

    monkeypatch.setattr(room, "async_evaluate", broken)
    await house.async_evaluate()
    assert key not in house.active_alerts
    await house.async_evaluate()
    await house.async_evaluate()
    alert = house.active_alerts[key]
    assert alert["code"] == "room_errors" and alert["params"] == {"count": 3}
    monkeypatch.setattr(room, "async_evaluate", working)
    await house.async_evaluate()
    assert key not in house.active_alerts
    await _unload(hass, entry)
