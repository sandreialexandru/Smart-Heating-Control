"""The values the card and the diagnostics read: rounding, units, the branches.

Each test checks exact values (the rounding of each attribute, °C and °F), so a
changed number of decimals or a wrong conversion is noticed.
"""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.advanced_climate.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.advanced_climate.learning import LEARNED_WINDOWS, WINDOW_MINUTES
from tests.ha.test_ha_setup import _learned_cast_iron, _setup, _tick

FAHRENHEIT = {"temperature_unit": "°F"}


def _entity(hass: HomeAssistant, entity_id: str):
    """The entity object of ``entity_id`` (its values without a state write)."""
    return hass.data[entity_id.split(".")[0]].get_entity(entity_id)


def _f(celsius: float) -> float:
    return celsius * 1.8 + 32


async def _room(hass: HomeAssistant, freezer: FrozenDateTimeFactory, house=None, **extra):
    entry = await _setup(hass, freezer, house, **extra)
    await _tick(hass, freezer, 15)
    room = next(iter(entry.runtime_data.rooms.values()))
    entities = hass.states.get("sensor.bedroom_decision").attributes["entities"]
    return entry, room, entities


async def _unload(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


# ---------------------------------------------------------------- heating model
async def test_heating_rate_attributes_of_a_learned_room_in_celsius(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Every value of the learned model, with the decimals the card shows."""
    entry, room, entities = await _room(hass, freezer)
    room.learner = learner = _learned_cast_iron()
    learner.heat_windows += 0.123
    learner.idle_windows += 0.456
    model = learner.model
    sensor = _entity(hass, entities["heating_rate"])
    attrs = sensor.extra_state_attributes
    hours = WINDOW_MINUTES / 60

    assert attrs["learned"] is True
    assert attrs["heating_per_hour"] == round(model.h, 2)
    assert attrs["weather_curve"] == round(model.c, 3)
    assert attrs["sun_gain"] == round(model.s, 2)
    # No outdoor temperature in the test house: the loss is a constant (°C/h).
    assert attrs["constant_loss"] is True
    assert attrs["loss_per_hour"] == round(model.k, 3)
    assert attrs["inertia_minutes"] == round(model.tau)
    assert attrs["inertia_fade_minutes"] == round(model.tau_fade)
    assert attrs["heat_reaching_now"] == round(learner.q, 2)
    assert attrs["error_per_hour"] == round(learner.error, 2)
    assert attrs["hours_heating"] == round(learner.heat_windows * hours, 1)
    assert attrs["hours_idle"] == round(learner.idle_windows * hours, 1)
    assert attrs["hours_needed"] == LEARNED_WINDOWS * hours
    # A constant loss: no estimate for the outdoor temperatures.
    assert attrs["minutes_per_degree"] == {}
    assert attrs["model"]["q"] == round(learner.q, 4)
    assert attrs["model"]["h"] == model.h
    assert attrs["model"]["tau"] == model.tau
    assert attrs["model"]["tau_off"] == model.tau_fade
    # The minutes per degree of now, one decimal.
    expected = model.minutes_per_degree(room.current_temp, entry.runtime_data.outdoor_now)
    assert sensor.native_value == round(expected, 1)
    assert sensor.suggested_display_precision == 0
    await _unload(hass, entry)


async def test_heating_rate_with_the_outdoor_loss_in_fahrenheit(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """°F: the rates in °F per hour, the estimates at round °F outdoor temperatures."""
    from custom_components.advanced_climate.learning import ThermalModel

    entry, room, entities = await _room(hass, freezer, FAHRENHEIT)
    room.learner = learner = _learned_cast_iron()
    learner.constant_loss = False
    model = ThermalModel(h=2.34567, k=0.0456789, c=0.0123456, s=0.345678, tau=45.0, learned=True)
    learner._model = model
    attrs = _entity(hass, entities["heating_rate"]).extra_state_attributes

    assert attrs["heating_per_hour"] == round(model.h * 1.8, 2)
    assert attrs["sun_gain"] == round(model.s * 1.8, 2)
    assert attrs["weather_curve"] == round(model.c, 3)
    # Not constant: per hour and per degree of difference, the same in °F.
    assert attrs["loss_per_hour"] == model.k
    indoor = room.current_temp
    assert attrs["minutes_per_degree"] == {
        f"{t}°F": round(model.minutes_per_degree(indoor, (t - 32) / 1.8) / 1.8, 1)
        for t in (14, 32, 50, 68)
    }
    await _unload(hass, entry)


async def test_minutes_per_degree_at_round_celsius_outdoor_temperatures(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """°C: the estimates at −10, 0, 10 and 20 °C outdoors; none before it is learned."""
    from custom_components.advanced_climate.learning import ThermalModel

    entry, room, entities = await _room(hass, freezer)
    sensor = _entity(hass, entities["heating_rate"])
    # Not learned yet: no estimates, no error.
    assert sensor.extra_state_attributes["minutes_per_degree"] == {}
    assert sensor.extra_state_attributes["error_per_hour"] is None
    room.learner = learner = _learned_cast_iron()
    learner.constant_loss = False
    model = ThermalModel(h=2.34567, k=0.0456789, c=0.0123456, tau=45.0, learned=True)
    learner._model = model
    attrs = sensor.extra_state_attributes
    assert attrs["minutes_per_degree"] == {
        f"{t}°C": round(model.minutes_per_degree(room.current_temp, t), 1) for t in (-10, 0, 10, 20)
    }
    room.current_temp = None
    assert sensor.extra_state_attributes["minutes_per_degree"] == {}
    await _unload(hass, entry)


async def test_cooling_rate_values(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """The fall per hour of now (3 decimals), a constant loss in the unit of the house."""
    entry, room, entities = await _room(hass, freezer, FAHRENHEIT)
    sensor = _entity(hass, entities["cooling_rate"])
    room.learner = learner = _learned_cast_iron()
    model = learner.model
    assert sensor.native_value == round(model.k * 1.8, 3)
    assert sensor.extra_state_attributes["loss_per_hour"] == round(model.k * 1.8, 3)
    assert sensor.extra_state_attributes["inertia_minutes"] == round(model.tau)
    assert sensor.extra_state_attributes["inertia_fade_minutes"] == round(model.tau_fade)
    assert sensor.suggested_display_precision == 2
    room.current_temp = None
    assert sensor.native_value is None
    await _unload(hass, entry)


# ---------------------------------------------------------------- heating time
async def test_heating_time_in_hours_with_three_decimals(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The heating time of the house and of a room: seconds shown as hours."""
    entry, room, entities = await _room(hass, freezer)
    house = entry.runtime_data
    house_runtime = _entity(
        hass,
        hass.states.get("sensor.bedroom_decision").attributes["house_entities"]["heating_runtime"],
    )
    room_runtime = _entity(hass, entities["heating_runtime"])
    # 20 hours: exactly 20.0 (a wrong number of seconds per hour gives 19.994).
    house.boiler_runtime_s = 72000.0
    room.runtime_s = 72000.0
    assert house_runtime.native_value == 20.0
    assert room_runtime.native_value == 20.0
    house.boiler_runtime_s = 4567.0
    room.runtime_s = 9876.0
    assert house_runtime.native_value == 1.269
    assert room_runtime.native_value == 2.743
    assert house_runtime.suggested_display_precision == 2
    assert room_runtime.suggested_display_precision == 2
    await _unload(hass, entry)


# ---------------------------------------------------------------- decision sensor
async def test_decision_levels_and_limits_in_fahrenheit_with_one_decimal(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The levels, the frost protection and the maximum: °F with one decimal."""
    entry, room, _ = await _room(
        hass, freezer, {**FAHRENHEIT, "max_temp": 25.37, "frost_temp": 7.37}
    )
    room.levels["home"] = 20.37
    room.levels["eco"] = 17.13
    attrs = _entity(hass, "sensor.bedroom_decision").extra_state_attributes
    assert attrs["levels"]["home"] == round(_f(20.37), 1)
    assert attrs["levels"]["eco"] == round(_f(17.13), 1)
    assert attrs["min_temperature"] == round(_f(room.frost_temp()), 1)
    assert attrs["max_temperature"] == round(_f(room.max_temp()), 1)
    assert attrs["min_temperature"] == 45.3
    assert attrs["max_temperature"] == 77.7
    assert attrs["temperature_unit"] == "°F"
    # The sensors of the room show one decimal.
    entities = attrs["entities"]
    assert _entity(hass, entities["target_temperature"]).suggested_display_precision == 1
    assert _entity(hass, entities["room_temperature"]).suggested_display_precision == 1
    await _unload(hass, entry)


async def test_decision_longest_optimal_start(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The longest optimal start in minutes (the card marks the warm-up on the
    schedule), None while the optimal start is off."""
    entry, room, _ = await _room(hass, freezer)
    attrs = _entity(hass, "sensor.bedroom_decision").extra_state_attributes
    assert room.config["optimal_start"] is False
    assert attrs["optimal_start_max"] is None
    room.config["optimal_start"] = True
    room.config["optimal_start_max_minutes"] = 90
    attrs = _entity(hass, "sensor.bedroom_decision").extra_state_attributes
    assert attrs["optimal_start_max"] == 90.0
    # The longest optimal stop the same way (the card marks the early stop).
    assert attrs["optimal_stop_max"] is None
    room.config["optimal_stop"] = True
    room.config["optimal_stop_minutes"] = 45
    attrs = _entity(hass, "sensor.bedroom_decision").extra_state_attributes
    assert attrs["optimal_stop_max"] == 45.0
    # The version served (the card asks for a reload when it runs another one).
    assert "integration_version" in attrs
    await _unload(hass, entry)


async def test_outdoor_sensor_cutoff_in_fahrenheit(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The cutoff and its resume temperature, °F with one decimal."""
    entry, _, _ = await _room(
        hass,
        freezer,
        {**FAHRENHEIT, "cutoff_enabled": True, "cutoff_temp": 15.37, "cutoff_hysteresis": 1.0},
    )
    house_entities = hass.states.get("sensor.bedroom_decision").attributes["house_entities"]
    outdoor = _entity(hass, house_entities["outdoor_average"])
    attrs = outdoor.extra_state_attributes
    assert attrs["cutoff_enabled"] is True
    assert attrs["cutoff_temperature"] == 59.7
    assert attrs["cutoff_resume_temperature"] == 57.9
    assert outdoor.suggested_display_precision == 1
    await _unload(hass, entry)


async def test_next_estimate_in_fahrenheit(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The level of the next change of an optimal start, °F with one decimal."""
    entry, room, _ = await _room(
        hass,
        freezer,
        FAHRENHEIT,
        optimal_start=True,
        schedule="workday: 00:00 sleep, 13:00 home",
    )
    room.levels["home"] = 20.37
    estimate = _entity(hass, "sensor.bedroom_decision").extra_state_attributes["next_estimate"]
    assert estimate is not None
    assert estimate["kind"] == "optimal_start"
    assert estimate["temperature"] == 68.7
    await _unload(hass, entry)


# ---------------------------------------------------------------- level numbers
async def test_level_numbers_in_fahrenheit(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Limits on the 0.1 step inside the frost protection and the maximum; °F kept as °C."""
    entry, room, entities = await _room(hass, freezer, {**FAHRENHEIT, "max_temp": 25.3})
    number = _entity(hass, entities["level_home"])
    assert number.native_step == 0.1
    assert number.native_unit_of_measurement == "°F"
    # Frost protection 7 °C = 44.6 °F: 44.6 (not 44.7 from 446.00000000000006);
    # maximum 25.3 °C = 77.54 °F: down to 77.5.
    assert room.frost_temp() == 7.0
    assert number.native_min_value == 44.6
    assert number.native_max_value == 77.5
    room.levels["home"] = 20.37
    assert number.native_value == round(_f(20.37), 1)
    await number.async_set_native_value(70.0)
    await hass.async_block_till_done()
    # 70 °F = 21.111 °C, kept with two decimals.
    assert room.levels["home"] == 21.11
    await _unload(hass, entry)


async def test_level_numbers_on_a_tenth(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Steps of 0.1: 19.8 is kept as it is (#45)."""
    entry, room, entities = await _room(hass, freezer)
    number = _entity(hass, entities["level_home"])
    assert number.native_step == 0.1
    assert number.native_min_value == room.frost_temp()
    await number.async_set_native_value(19.8)
    await hass.async_block_till_done()
    assert room.levels["home"] == 19.8
    assert number.native_value == 19.8
    await _unload(hass, entry)


async def test_level_number_of_a_renamed_level_and_the_nearby_one(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A renamed level shows its name; the nearby temperature has its own number."""
    entry, room, entities = await _room(
        hass,
        freezer,
        preset_names={"home": "Acasă"},
        nearby_mode="temperature",
    )
    home = _entity(hass, entities["level_home"])
    eco = _entity(hass, entities["level_eco"])
    assert home.translation_key == "level_custom"
    assert home.translation_placeholders == {"name": "Acasă"}
    assert eco.translation_key == "level_eco"
    assert "level_nearby" in entities
    nearby = _entity(hass, entities["level_nearby"])
    assert nearby.native_value == round(room.nearby_temp, 1)
    await _unload(hass, entry)


# ---------------------------------------------------------------- why no heat
async def test_no_heat_reason_of_a_relay_room(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A relay room below its target that does not heat: the hysteresis, in °F, or the inertia."""
    entry, room, _ = await _room(hass, freezer, FAHRENHEIT, hysteresis=0.37)
    room.heating = False
    room.current_temp = room.target_temperature - 0.1
    room.heat_demand = False
    room.inertia_stop = None
    assert room.no_heat_reason() == {"code": "hysteresis", "value": round(0.37 * 1.8, 2)}
    room.inertia_stop = 21.234
    assert room.no_heat_reason() == {"code": "inertia", "value": round(_f(21.234), 1)}
    # At the target (or above it) there is nothing to tell.
    room.current_temp = room.target_temperature
    assert room.no_heat_reason() is None
    await _unload(hass, entry)


async def test_no_heat_reason_waits_for_the_rooms_needed(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A room that wants heat while the house source waits for more rooms."""
    entry, room, _ = await _room(hass, freezer, {"boiler_min_rooms": 2})
    house = entry.runtime_data
    room.heating = False
    room.current_temp = room.target_temperature - 1
    room.heat_demand = True
    house.heat_source_state = lambda: (True, False)
    house.source_waiting = None
    assert room.no_heat_reason() == {"code": "rooms_needed", "count": 1, "needed": 2}
    house.options = {**house.options, "boiler_min_rooms": 1}
    assert room.no_heat_reason() == {"code": "source_off"}
    # The state of the heat source is unknown.
    house.heat_source_state = lambda: (True, None)
    assert room.no_heat_reason() == {"code": "source_unknown"}
    # A reference room left in the options of an older version is ignored.
    house.heat_source_state = lambda: (True, False)
    house.options = {**house.options, "reference_room": room.id, "boiler_min_rooms": 3}
    assert room.no_heat_reason() == {"code": "rooms_needed", "count": 1, "needed": 3}
    await _unload(hass, entry)


async def test_no_heat_reason_of_a_secondary_room(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A secondary room (it cannot start the heat source) waits for another room."""
    entry, room, _ = await _room(hass, freezer, {"boiler_entity": "switch.boiler"})
    house = entry.runtime_data
    room.config = {**room.config, "starts_house_source": False}
    room.heating = False
    room.current_temp = room.target_temperature - 1
    room.heat_demand = True
    house.heat_source_state = lambda: (True, False)
    house.source_waiting = None
    assert room.no_heat_reason() == {"code": "secondary"}
    # Without a heat source the room cannot be secondary (the form does not ask).
    house.options = {k: v for k, v in house.options.items() if k != "boiler_entity"}
    assert room.starts_house_source
    await _unload(hass, entry)


# ---------------------------------------------------------------- diagnostics
async def test_diagnostics_leave_out_the_people_and_the_recipients(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Diagnostics get attached to public issues: no names, places or addresses."""
    house = {
        "notify_critical": "notify.me_gmail_com: ana@example.com",
        "notify_warning": "notify.mobile_app_ana",
        "notify_info": "notify.mobile_app_ion",
        "notify_service": "notify.mobile_app_old",
        "nearby_zones": ["zone.bucharest"],
        "proximity_distance": "sensor.home_ana_distance",
        "proximity_direction": "sensor.home_ana_direction",
        "travel_time": "sensor.waze_ana",
    }
    # Who a room is heated for, and (below) when the house stood empty.
    entry, room, _ = await _room(hass, freezer, house, room_users=["person.maria"])
    entry.runtime_data.calendar_message = "Holiday at grandma's"
    entry.runtime_data.presence.history.append(("2026-10-12T08:00:00+00:00", "far"))
    data = await async_get_config_entry_diagnostics(hass, entry)
    text = repr(data)
    for secret in (
        "andrei",
        "ana@example.com",
        "mobile_app",
        "bucharest",
        "waze",
        "_ana_",
        "grandma",
        "maria",
        "2026-10-12T08:00:00",
    ):
        assert secret not in text, secret
    opts = data["options"]
    for key in house:
        assert opts[key] == "**REDACTED**", key
    assert opts["persons"] == "**REDACTED**"
    assert data["state"]["person_classes"] == "**REDACTED**"
    assert data["state"]["calendar_message"] == "**REDACTED**"
    assert data["state"]["presence_history"] == "**REDACTED**"
    assert next(iter(data["rooms"].values()))["data"]["room_users"] == "**REDACTED**"
    # What helps to find a problem is still there.
    assert data["state"]["presence"] == "home"
    assert data["state"]["rooms"][room.name]["id"] == room.id
    assert next(iter(data["rooms"].values()))["data"]["source"] == "switch"
    await _unload(hass, entry)


async def test_diagnostics_of_the_learned_model(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The model and every candidate inertia, with their decimals."""
    entry, room, _ = await _room(hass, freezer)
    room.learner = learner = _learned_cast_iron()
    room.runtime_s = 72000.0
    data = await async_get_config_entry_diagnostics(hass, entry)
    info = data["state"]["rooms"][room.name]
    assert info["id"] == room.id
    assert info["runtime_hours"] == 20.0
    model = info["thermal_model"]
    assert model["heat_reaching_now"] == round(learner.q, 3)
    assert model["error_per_hour"] == round(learner.error, 3)
    assert model["heating_stretches"] == round(learner.heat_windows, 1)
    assert model["idle_stretches"] == round(learner.idle_windows, 1)
    assert len(model["candidates"]) == len(learner.fits)
    for fit, cand in zip(learner.fits, model["candidates"], strict=True):
        sol = fit.solve()
        assert cand["inertia_minutes"] == fit.tau
        assert cand["inertia_fade_minutes"] == fit.pair[1]
        if sol is None:
            assert cand["heating_per_hour"] is None
            assert cand["loss"] is None
            assert cand["weather_curve"] is None
            assert cand["sun_gain"] is None
        else:
            assert cand["heating_per_hour"] == round(sol[0], 4)
            assert cand["loss"] == round(sol[1], 5)
            assert cand["weather_curve"] == round(sol[2], 5)
            assert cand["sun_gain"] == round(sol[3], 4)
        assert cand["sun_seen"] == round(fit.a44, 3)
        assert cand["outdoor_spread"] == round(fit.spread(), 2)
        expected = round(fit.error / fit.weight, 5) if fit.weight > 0 else None
        assert cand["error"] == expected
    await _unload(hass, entry)


# ---------------------------------------------------------------- devices
async def test_devices_of_a_room_with_their_role(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The card lists every entity of the room once, in a fixed order, with its role."""
    hass.states.async_set("binary_sensor.window", "off")
    hass.states.async_set("binary_sensor.motion", "off")
    hass.states.async_set("sensor.humidity", "55", {"unit_of_measurement": "%"})
    entry, _, _ = await _room(
        hass,
        freezer,
        window_sensors=["binary_sensor.window"],
        occupancy_sensors=["binary_sensor.motion"],
        humidity_sensor="sensor.humidity",
        # The window is also a linked window: shown once.
        linked_window_sensors=["binary_sensor.window"],
    )
    devices = hass.states.get("sensor.bedroom_decision").attributes["devices"]
    assert devices == [
        ["input_boolean.heater", "switch"],
        ["sensor.room_temp", "temperature"],
        ["sensor.humidity", "humidity"],
        ["binary_sensor.window", "window"],
        ["binary_sensor.motion", "occupancy"],
    ]
    await _unload(hass, entry)


async def test_a_secondary_room_is_never_the_cold_room_of_the_difference_alert(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A secondary room waits for the others by design: no "rooms heated unevenly" for it."""
    from types import SimpleNamespace

    entry, _, _ = await _room(hass, freezer, {"boiler_entity": "switch.boiler"})
    house = entry.runtime_data

    def fake(name: str, gap: float, starts: bool) -> SimpleNamespace:
        return SimpleNamespace(
            name=name,
            temperature_gap=lambda: gap,
            uses_house_source=True,
            starts_house_source=starts,
        )

    sent: list[str] = []
    house.notify = lambda key, *a, **k: sent.append(key)
    house.clear_alert = lambda key: None
    house.options = {**house.options, "room_diff_alert": 2.0}
    real = house.rooms
    house.rooms = {"a": fake("Living", -0.2, True), "b": fake("Balcony", 4.0, False)}
    house._check_room_difference()
    assert sent == []
    house.rooms = {"a": fake("Living", -0.2, True), "b": fake("Office", 4.0, True)}
    house._check_room_difference()
    assert sent == ["room_difference"]
    house.rooms = real
    await _unload(hass, entry)


async def test_since_when_a_room_asks_for_heat_heats_and_the_heat_source_runs(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The details of the heat demand (#30): since when the room asks for heat and
    heats; on the heat demand of the house, its heat source on or off since when,
    and how long its minimum off time still holds it."""
    from homeassistant.util import dt as dt_util

    from tests.ha.test_ha_setup import _trv_house

    trv = {"hvac_modes": ["heat", "off"], "current_temperature": 18.0, "temperature": 21.0}
    hass.states.async_set("climate.trv", "heat", {**trv, "hvac_action": "heating"})
    entry = await _trv_house(hass, freezer, boiler_min_off=5)
    await _tick(hass, freezer, 15)
    # The boiler started: the room heats from the evaluation that follows.
    await _tick(hass, freezer, 5)

    def attrs() -> dict:
        return hass.states.get("sensor.office_decision").attributes

    def source() -> dict:
        # The heat source is of the house: with its heat demand.
        return hass.states.get("binary_sensor.home_heat_demand").attributes["heat_source"]

    # 18 °C under 21 °C: asks for heat, the boiler started, the room heats.
    assert hass.states.get("input_boolean.boiler").state == "on"
    started = attrs()
    assert started["heat_demand"] is True and started["heating"] is True
    assert started["demand_since"] is not None and started["heating_since"] is not None
    assert "heat_source" not in started
    running = source()
    assert (running["entity_id"], running["on"], running["waiting"]) == (
        "input_boolean.boiler",
        True,
        None,
    )
    assert running["since"] is not None
    # Warm: no heat asked any more, the boiler stopped.
    await _tick(hass, freezer, 60)
    hass.states.async_set(
        "climate.trv", "heat", {**trv, "current_temperature": 21.0, "hvac_action": "idle"}
    )
    await _tick(hass, freezer, 5)
    stopped_at = dt_util.utcnow()
    assert hass.states.get("input_boolean.boiler").state == "off"
    stopped = attrs()
    assert stopped["heat_demand"] is False and stopped["heating"] is False
    assert source()["on"] is False
    # Cold again a minute later: the boiler waits for its 5 minutes off.
    await _tick(hass, freezer, 60)
    hass.states.async_set("climate.trv", "heat", {**trv, "hvac_action": "heating"})
    await _tick(hass, freezer, 5)
    assert hass.states.get("input_boolean.boiler").state == "off"
    assert attrs()["heat_demand"] is True
    held = source()
    assert held["on"] is False
    assert held["waiting"] == "min_off"
    until = dt_util.parse_datetime(held["until"])
    assert abs((until - stopped_at).total_seconds() - 5 * 60) < 60
    await _unload(hass, entry)


async def test_the_temperature_from_which_a_room_heats(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The room temperature when the heating began stays while it heats, and is
    taken again at the next start; none while the room does not heat."""
    from tests.ha.test_ha_setup import _trv_house

    trv = {"hvac_modes": ["heat", "off"], "temperature": 21.0}

    async def report(temp: float, action: str) -> dict:
        hass.states.async_set(
            "climate.trv", "heat", {**trv, "current_temperature": temp, "hvac_action": action}
        )
        await _tick(hass, freezer, 5)
        await _tick(hass, freezer, 5)
        return hass.states.get("sensor.office_decision").attributes

    hass.states.async_set(
        "climate.trv", "heat", {**trv, "current_temperature": 18.0, "hvac_action": "heating"}
    )
    entry = await _trv_house(hass, freezer)
    await _tick(hass, freezer, 15)
    seen = await report(18.0, "heating")
    assert (seen["heating"], seen["heating_from"]) == (True, 18.0)
    seen = await report(18.6, "heating")
    assert (seen["current_temperature"], seen["heating_from"]) == (18.6, 18.0)
    seen = await report(21.0, "idle")
    assert (seen["heating"], seen["heating_from"]) == (False, None)
    seen = await report(20.2, "heating")
    assert (seen["heating"], seen["heating_from"]) == (True, 20.2)
    await _unload(hass, entry)
