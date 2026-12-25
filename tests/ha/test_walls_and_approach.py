"""The walls and the TRV rule of the learning, in a running house."""

from __future__ import annotations

import json
import math

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.advanced_climate.diagnostics import async_get_config_entry_diagnostics
from custom_components.advanced_climate.learning import WALL_TAU, ThermalLearner, ThermalModel
from tests.ha.test_ha_setup import _setup, _tick

TRV = {
    "hvac_modes": ["heat", "off"],
    "min_temp": 5,
    "max_temp": 30,
    "supported_features": 1,
    "temperature": 21.0,
}
ROOM = {"source": "climate", "climates": ["climate.trv"], "command_mode": "temperature"}


def _learned() -> dict:
    """What the version before saved: learned, without walls nor the TRV rule."""
    learner = ThermalLearner()
    for fit in learner.fits:
        fit.windows, fit.weight, fit.error, fit.usual = 500, 300.0, 3.0, 0.1
        fit.a11, fit.a12, fit.a22 = 100.0, -1500.0, 60000.0
        fit.b1, fit.b2 = 100 * 0.3 - 1500 * 0.01, -1500 * 0.3 + 60000 * 0.01
    learner.heat_windows = learner.idle_windows = 100.0
    data = learner.as_dict()
    for key in ("walls", "q_at", "q_input"):
        data.pop(key)
    return json.loads(json.dumps(data))


class Trv:
    """A TRV room: the valve opens in proportion, and says heating while it is open."""

    def __init__(self, hass, freezer) -> None:
        self.hass, self.freezer = hass, freezer
        self.temp, self.q, self.target = 18.0, 0.0, 21.0
        hass.services.async_register("climate", "set_temperature", self._set)
        hass.services.async_register("climate", "set_hvac_mode", lambda call: None)
        self.show()

    def _set(self, call) -> None:
        self.target = call.data["temperature"]
        self.show()

    @property
    def opened(self) -> float:
        return min(1.0, max(0.0, self.target + 0.5 - self.temp))

    def show(self) -> None:
        action = "heating" if self.opened > 0.03 else "idle"
        attributes = {**TRV, "temperature": self.target, "current_temperature": self.temp}
        self.hass.states.async_set("climate.trv", "heat", {**attributes, "hvac_action": action})
        self.hass.states.async_set(
            "sensor.room_temp", str(round(self.temp, 1)), {"unit_of_measurement": "°C"}
        )

    async def live(self, hours: float) -> None:
        for _ in range(int(hours * 12)):
            for _ in range(5):
                self.q = self.opened + (self.q - self.opened) * math.exp(-1 / 20)
                self.temp += (2.5 * self.q - 0.05 * (self.temp - 5.0)) / 60
            self.show()
            await _tick(self.hass, self.freezer, 300)


async def _trv_house(hass, freezer, **extra):
    hass.states.async_set("weather.home", "cloudy", {"temperature": 5.0, "temperature_unit": "°C"})
    trv = Trv(hass, freezer)
    options = {"weather": "weather.home", "forecast_enabled": False}
    entry = await _setup(hass, freezer, options, **{**ROOM, **extra})
    return trv, entry, next(iter(entry.runtime_data.rooms.values()))


async def test_a_new_trv_room_learns_on_the_way_to_the_target(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    trv, _entry, room = await _trv_house(hass, freezer)
    await trv.live(1)
    assert room.learned_on_approach
    assert room.learner_next is None
    windows = room.learner.fits[0].windows
    assert windows > 0
    await trv.live(4)  # it got there and holds: heating, but nothing to learn
    assert trv.opened > 0.03
    held = room.learner.fits[0].windows
    await trv.live(3)
    assert room.learner.fits[0].windows == held


async def test_the_old_model_of_a_trv_room_stays_until_the_next_is_ready(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    trv, entry, room = await _trv_house(hass, freezer)
    old = room.learner = ThermalLearner.from_dict(_learned())
    room.learned_on_approach = False
    model = old.model
    assert model.learned
    await trv.live(2)
    # Learning beside it, and saved with the room.
    assert room.learner is old
    assert old.fits[0].windows > 500
    assert room.learner_next is not None
    assert 0 < room.learner_next.fits[0].windows < 10
    saved = json.loads(json.dumps(room.as_dict()))
    assert saved["thermal_next"]["fits"]
    assert saved["thermal_approach"] is False
    info = room._model_info()
    assert info["next_model"]["heating_stretches"] > 0
    assert info["learned_on_approach"] is False
    assert len(info["wall_candidates"]) == len(info["candidates"])
    assert str(info) in str(await async_get_config_entry_diagnostics(hass, entry))
    coming = room.learner_next
    coming.heat_windows = coming.idle_windows = 7.9
    assert not coming.learned
    await trv.live(0.25)
    assert room.learner is old
    coming.heat_windows = coming.idle_windows = 20.0
    await trv.live(0.25)
    assert room.learner is coming
    assert room.learner_next is None
    assert room.learned_on_approach


async def test_a_restart_keeps_both_models(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, hass_storage: dict
) -> None:
    trv, entry, room = await _trv_house(hass, freezer)
    room.learner = ThermalLearner.from_dict(_learned())
    room.learned_on_approach = False
    await trv.live(3)
    before = room.learner.fits[0].windows, room.learner_next.fits[0].windows
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    again = next(iter(entry.runtime_data.rooms.values()))
    assert again is not room
    assert (again.learner.fits[0].windows, again.learner_next.fits[0].windows) == before
    assert again.learner.learned
    assert not again.learned_on_approach


@pytest.mark.parametrize("extra", [{}, {"trv_boost": True}], ids=["a relay", "the TRV boost"])
async def test_heating_fully_or_not_learns_from_all_of_it(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, extra: dict
) -> None:
    if extra:
        _trv, _entry, room = await _trv_house(hass, freezer, **extra)
        assert room.boost
    else:
        entry = await _setup(hass, freezer)
        room = next(iter(entry.runtime_data.rooms.values()))
    room.learner = learner = ThermalLearner.from_dict(_learned())
    for _ in range(14):
        await _tick(hass, freezer, 300)
    assert not room._regulates_itself()
    assert room.learner is learner
    assert room.learner_next is None
    assert not room.learned_on_approach


async def test_reset_forgets_both(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    trv, _entry, room = await _trv_house(hass, freezer)
    room.learner, room.learned_on_approach = ThermalLearner.from_dict(_learned()), False
    await trv.live(1)
    assert room.learner_next is not None
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.bedroom_reset_learning"}, blocking=True
    )
    assert room.learner_next is None
    assert room.learner.fits[0].windows == 0
    await trv.live(0.5)
    assert room.learner_next is None
    assert room.learned_on_approach


async def test_mode_off_lets_the_walls_follow(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    trv, entry, room = await _trv_house(hass, freezer)
    await trv.live(0.5)
    house = entry.runtime_data
    house.mode = "off"
    room.learner._wall_temp = 25.0
    windows = room.learner.fits[0].windows
    hass.states.async_set("sensor.room_temp", "18.0", {"unit_of_measurement": "°C"})
    for _ in range(12):
        await _tick(hass, freezer, 600)
    assert room.learner.fits[0].windows == windows
    assert room.learner._wall_temp == pytest.approx(18 + 7 * math.exp(-120 / WALL_TAU), abs=0.2)


async def test_the_predictions_of_a_room_count_its_walls(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch
) -> None:
    hass.states.async_set("weather.home", "cloudy", {"temperature": 5.0, "temperature_unit": "°C"})
    entry = await _setup(
        hass, freezer, {"weather": "weather.home", "forecast_enabled": False}, optimal_start=True
    )
    room = next(iter(entry.runtime_data.rooms.values()))
    model = ThermalModel(h=2.5, k=0.03, g=0.5, tau=20.0, learned=True)
    monkeypatch.setattr(ThermalLearner, "model", property(lambda _self: model))
    await _tick(hass, freezer, 60)
    minutes = {}
    for wall in (15.0, 18.0):
        room.learner._wall_temp = wall
        minutes[wall] = room._minutes_to_heat(21.0, 5.0)
        assert minutes[wall] == pytest.approx(
            model.minutes_to_heat(18.0, 21.0, 5.0, room.learner.q, None, wall)
        )
        assert room.time_to_target(5.0) == max(1, round(minutes[wall]))
        extreme = room._inertia_extreme(dt_util.utcnow())(True)
        assert extreme == pytest.approx(model.extreme(18.0, 5.0, room.learner.q, True, None, wall))
    assert minutes[15.0] > minutes[18.0]
    # The card gets the walls beside the rest of the model.
    await _tick(hass, freezer, 60)
    shown = hass.states.get("sensor.bedroom_heating_rate").attributes["model"]
    assert (shown["g"], shown["tau_wall"]) == (0.5, WALL_TAU)
    assert shown["wall"] == pytest.approx(18.0, abs=0.1)


async def test_weeks_at_one_target_do_not_unlearn_the_room(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    trv, _entry, room = await _trv_house(hass, freezer)
    room.learner, room.learned_on_approach = ThermalLearner.from_dict(_learned()), True
    room.learner.heat_windows = 8.01
    trv.temp = 24.0  # above its target: nothing but stretches without heating
    windows = room.learner.fits[0].windows
    await trv.live(3)
    assert room.learner.fits[0].windows > windows
    assert room.learner.heat_windows == 8.0
    assert room.learner.model.learned
