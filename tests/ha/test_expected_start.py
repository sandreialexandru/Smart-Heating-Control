"""The start shown in the evening: only shown. The room starts and wakes up as before."""

from __future__ import annotations

import math
from datetime import timedelta
from itertools import pairwise

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.advanced_climate.diagnostics import async_get_config_entry_diagnostics
from custom_components.advanced_climate.learning import ThermalLearner, ThermalModel
from tests.ha.test_ha_setup import _setup, _tick

MODEL = ThermalModel(h=2.0, k=0.05, tau=30.0, learned=True)


async def _night(hass, freezer, monkeypatch, limit: int):
    """A learned room from the evening on; per 5 minutes what it did and what it showed."""
    monkeypatch.setattr(ThermalLearner, "model", property(lambda _self: MODEL))
    hass.states.async_set("weather.home", "cloudy", {"temperature": 5.0, "temperature_unit": "°C"})
    entry = await _setup(
        hass,
        freezer,
        house_options={"weather": "weather.home", "forecast_enabled": False},
        optimal_start=True,
        optimal_start_max_minutes=limit,
    )
    # Sleep since 22:00 (19:00 UTC); home at 06:00 (03:00 UTC).
    freezer.move_to("2026-10-12 19:05:00+00:00")
    room = next(iter(entry.runtime_data.rooms.values()))
    temp, q, trace = 21.0, 0.0, []
    for _ in range(130):
        hass.states.async_set(
            "sensor.room_temp", str(round(temp, 2)), {"unit_of_measurement": "°C"}
        )
        await _tick(hass, freezer, 300)
        decision = hass.states.get("sensor.bedroom_decision")
        heating = hass.states.get("input_boolean.heater").state == "on"
        trace.append(
            (dt_util.utcnow(), decision.state, heating, room.next_wakeup,
             room.next_estimate, decision.attributes["next_estimate"])
        )  # fmt: skip
        for _ in range(5):
            q = float(heating) + (q - float(heating)) * math.exp(-1 / 30)
            temp += (2.0 * q - 0.05 * (temp - 5.0)) / 60
    return entry, room, trace


# The moments the room started and its heater switched, worked out by the version
# before this one (2.7.4rc6) on the same night (UTC).
GOLDEN: dict[int, tuple[str, list[str]]] = {
    60: ("02:00", ["23:45 on", "00:40 off", "02:00 on", "05:10 off"]),
    240: ("23:45", ["23:45 on", "03:10 off", "04:50 on", "05:50 off"]),
}


@pytest.mark.parametrize("limit", [60, 240])
async def test_the_start_itself_is_not_moved(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch, limit: int
) -> None:
    """The estimate of the evening shows the morning; the room does what it did before."""
    entry, _room, trace = await _night(hass, freezer, monkeypatch, limit)
    began = next(at for at, rule, *_ in trace if rule == "optimal_start")
    switched = [
        f"{now[0]:%H:%M} {'on' if now[2] else 'off'}"
        for before, now in pairwise(trace)
        if before[2] != now[2]
    ]
    assert (f"{began:%H:%M}", switched) == GOLDEN[limit]
    ahead = [t for t in trace if t[0] < began]
    for _at, _rule, _heating, wakeup, estimate, _shown in ahead:
        # It wakes up by the estimate of the moment, not by the one shown.
        if estimate["minutes"]:
            assert wakeup == estimate["change"] - timedelta(minutes=estimate["minutes"])
    # At 22:10 the estimate of the moment is hours off, the one shown is not.
    first = ahead[0]
    assert first[4]["minutes"] < 30
    shown = dt_util.parse_datetime(first[5]["starts_at"])
    assert abs((shown - began).total_seconds()) <= 10 * 60
    assert first[5]["minutes"] == round((first[4]["change"] - shown).total_seconds() / 60)
    # Once it runs, what it started with stands.
    running = next(t for t in trace if t[0] == began)
    assert running[5]["started_at"] is not None
    assert running[5]["minutes"] == round(running[4]["minutes"])

    # How it ended, with the prediction beside it, in the diagnostics.
    data = await async_get_config_entry_diagnostics(hass, entry)
    (done,) = data["state"]["rooms"]["Bedroom"]["optimal_starts"]
    assert done["limit"] == limit
    assert done["learned"] is True
    assert done["predicted"] > 60
    if limit == 240:
        assert abs(done["took"] - done["predicted"]) <= 10
        assert abs(done["offset"]) <= 10
    else:
        # Late because of the limit, not of the model.
        assert done["took"] == 60 + done["offset"]
        assert abs(done["took"] - done["predicted"]) <= 10

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_the_radiators_cool_down_in_mode_off(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """After a day in mode Off the model does not take the radiators for warm."""
    entry = await _setup(hass, freezer)
    room = next(iter(entry.runtime_data.rooms.values()))
    await _tick(hass, freezer, 15)
    await _tick(hass, freezer, 900)
    fit = next(f for f in room.learner.fits if f.pair == (180.0, 540.0))
    fit.q = 1.0
    await hass.services.async_call(
        "select", "select_option", {"entity_id": "select.home_mode", "option": "off"}, blocking=True
    )
    await _tick(hass, freezer, 60)
    assert hass.states.get("input_boolean.heater").state == "off"
    for _ in range(24):
        await _tick(hass, freezer, 3600)
    assert fit.q == pytest.approx(math.exp(-1440 / 540), abs=0.01)
    assert room.as_dict()["thermal"]["q_input"] == 0.0

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
