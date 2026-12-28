"""The learned inertia stops the heating below the band too (#129), in a running house."""

from __future__ import annotations

import math

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant

from custom_components.advanced_climate.learning import ThermalLearner, ThermalModel
from tests.ha.test_ha_setup import _setup, _tick

TEMP = {"unit_of_measurement": "°C"}
TAU = 90.0


def _floor(room, monkeypatch: pytest.MonkeyPatch, h: float = 6.0) -> None:
    """A learned strong floor heating; only its heat (q) follows the heating."""

    def observe(self, now, heating, *args, **kwargs) -> bool:
        before = getattr(room, "_test_seen", None)
        if before is not None:
            minutes = (now - before[0]).total_seconds() / 60
            u = 1.0 if before[1] else 0.0
            room._test_q = u + (room._test_q - u) * math.exp(-minutes / TAU)
        room._test_seen = (now, heating)
        return False

    room._test_q = 0.0
    room._test_seen = None
    monkeypatch.setattr(ThermalLearner, "observe", observe)
    monkeypatch.setattr(ThermalLearner, "stay_learned", lambda self: None)
    monkeypatch.setattr(ThermalLearner, "q", property(lambda self: room._test_q))
    room.learner._model = ThermalModel(
        h=h, k=0.2, tau=TAU, learned=True, constant_loss=True, outdoor_mean=None
    )


def _on(hass: HomeAssistant) -> bool:
    return hass.states.get("input_boolean.heater").state == "on"


async def _room(hass, freezer, monkeypatch, start: float, **extra):
    hass.states.async_set("sensor.room_temp", str(start), TEMP)
    entry = await _setup(hass, freezer, **extra)
    room = next(iter(entry.runtime_data.rooms.values()))
    _floor(room, monkeypatch)
    return entry, room


async def _live(hass, freezer, minutes: int, temp: float, works: bool = True) -> dict:
    """The room minute by minute, with a floor that heats (or a dead source)."""
    q, readings, stops, reasons, was = 0.0, [], [], set(), _on(hass)
    for _ in range(minutes):
        on = _on(hass)
        if was and not on:
            stops.append(readings[-1])
        was = on
        q += ((1.0 if on and works else 0.0) - q) * (1 - math.exp(-1 / TAU))
        temp += (6.0 * q - 0.2) / 60 if works else 0.0
        readings.append(round(temp, 1))
        hass.states.async_set("sensor.room_temp", str(readings[-1]), TEMP)
        await _tick(hass, freezer, 60)
        reason = hass.states.get("sensor.bedroom_decision").attributes.get("no_heat_reason")
        if reason:
            reasons.add(reason["code"])
    return {"peak": max(readings), "last": readings[-1], "stops": stops, "reasons": reasons}


async def test_stopped_far_below_the_target(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Target 21, from 19.5: stopped below 20.7, and the floor still takes the room there."""
    await _room(hass, freezer, monkeypatch, 19.5)
    result = await _live(hass, freezer, 240, 19.5)
    assert result["stops"] and result["stops"][0] < 20.7
    assert "inertia" in result["reasons"]
    assert 20.7 <= result["peak"] <= 21.5


async def test_with_the_inertia_off_only_the_band_decides(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The same room without *Use the learned inertia*: heated up to 21.3, far too warm after."""
    await _room(hass, freezer, monkeypatch, 19.5, inertia_control=False)
    result = await _live(hass, freezer, 240, 19.5)
    assert result["stops"][0] >= 21.3
    assert result["peak"] > 22


async def test_never_at_the_frost_protection(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """At the frost protection, and in a room as cold as it, the heating always runs."""
    _entry, room = await _room(hass, freezer, monkeypatch, 19.5)
    frost = room.frost_temp()
    room.current_temp = 19.5
    assert room._inertia_below(21.0)
    assert not room._inertia_below(frost)
    room.current_temp = frost
    assert not room._inertia_below(21.0)
    room.current_temp = frost + 0.1
    assert room._inertia_below(21.0)


async def test_a_dead_source_is_still_told(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The source gives no heat: SHC stops and starts by the inertia, the alert still comes."""
    entry, room = await _room(hass, freezer, monkeypatch, 19.5)
    result = await _live(hass, freezer, 180, 19.5, works=False)
    assert result["stops"]  # the inertia did stop it meanwhile
    alert = entry.runtime_data.active_alerts[f"no_effect_{room.id}"]
    assert alert["code"] == "no_effect"
    # And the heating goes on trying: the heat that never came fades in the model too.
    assert room.heating or _on(hass) or len(result["stops"]) >= 2


async def test_a_working_floor_is_not_told(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The same stops with a floor that heats: no alert."""
    entry, room = await _room(hass, freezer, monkeypatch, 18.0)
    result = await _live(hass, freezer, 240, 18.0)
    assert result["stops"]
    assert f"no_effect_{room.id}" not in entry.runtime_data.active_alerts


async def test_a_learned_relay_room_stays_learned(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Learned with just enough heating, then hours without: still learned (#129)."""
    hass.states.async_set("sensor.room_temp", "23.0", TEMP)
    entry = await _setup(hass, freezer)
    room = next(iter(entry.runtime_data.rooms.values()))
    learner = room.learner
    for fit in learner.fits:
        fit.windows, fit.weight, fit.error, fit.usual = 500, 300.0, 3.0, 0.1
        fit.a11, fit.a12, fit.a22 = 100.0, -100.0, 300.0
        fit.b1, fit.b2 = 100 * 1.0 - 100 * 0.2, -100 * 1.0 + 300 * 0.2
    learner.constant_loss = True
    learner.heat_windows, learner.idle_windows = 8.0, 50.0
    learner._model = None
    assert learner.model.learned
    windows = learner.fits[0].windows
    for _ in range(40):
        await _tick(hass, freezer, 300)
    assert room.learner.fits[0].windows > windows  # it did learn meanwhile
    assert room.learner.model.learned
