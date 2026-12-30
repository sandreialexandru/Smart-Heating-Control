"""A cold room does not wait for the sun: below its band only the heat already given stops the heating."""

from __future__ import annotations

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.advanced_climate.learning import ThermalLearner, ThermalModel
from tests.ha.test_ha_setup import _setup, _tick

TEMP = {"unit_of_measurement": "°C"}


async def _sunny_room(hass, freezer, monkeypatch, start: float):
    """Plain radiators on a relay with a learned sun, on a clear March morning (10:00), target 21."""
    hass.config.latitude, hass.config.longitude = 45.0, 26.0
    hass.states.async_set("sensor.out", "7", TEMP)
    hass.states.async_set(
        "weather.home",
        "sunny",
        {"temperature": 7, "temperature_unit": "°C", "cloud_coverage": 5},
    )
    entry = await _setup(hass, freezer, {"weather": "weather.home", "outdoor_sensor": "sensor.out"})
    room = next(iter(entry.runtime_data.rooms.values()))
    freezer.move_to("2027-03-10 08:00:00+00:00")
    monkeypatch.setattr(ThermalLearner, "observe", lambda self, *a, **k: False)
    monkeypatch.setattr(ThermalLearner, "stay_learned", lambda self: None)
    monkeypatch.setattr(ThermalLearner, "q", property(lambda self: 0.0))
    room.learner._model = ThermalModel(
        h=1.9, k=0.02, s=1.2, tau=10.0, learned=True, outdoor_mean=7.0
    )
    hass.states.async_set("sensor.room_temp", str(start), TEMP)
    await _tick(hass, freezer, 300)
    assert entry.runtime_data.sun_now > 0.4
    assert room.target_temperature == 21
    return entry, room


def _on(hass: HomeAssistant) -> bool:
    return hass.states.get("input_boolean.heater").state == "on"


@pytest.mark.parametrize("temp", [19.0, 20.0, 20.7])
async def test_a_cold_room_heats_though_the_sun_would_warm_it(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    monkeypatch: pytest.MonkeyPatch,
    temp: float,
) -> None:
    """The sun alone would take the room to 21 °C in some hours: it is heated now."""
    entry, room = await _sunny_room(hass, freezer, monkeypatch, temp)
    sun = entry.runtime_data.sun_ahead(dt_util.utcnow())
    # The case is real: with the sun counted, the peak ahead reaches the target.
    assert room.learner.model.extreme(temp, 7.0, 0.0, False, sun) > 21
    for _ in range(4):
        assert _on(hass)
        await _tick(hass, freezer, 300)


async def test_inside_the_band_the_sun_still_counts(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """At 20.9 °C, heating: the sun is enough for the rest, the heating stops (as before)."""
    await _sunny_room(hass, freezer, monkeypatch, 20.0)
    assert _on(hass)
    hass.states.async_set("sensor.room_temp", "20.9", TEMP)
    await _tick(hass, freezer, 60)
    assert not _on(hass)
