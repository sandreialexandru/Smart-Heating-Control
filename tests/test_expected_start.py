"""The start of the optimal start shown hours ahead, against the moment the room really starts."""

from __future__ import annotations

import math
import unittest

from tests.pure import learning

NIGHT = 18.0
MORNING = 21.0


def _relay(low: float, high: float):
    def hold(temp: float, heating: bool) -> tuple[float | None, bool]:
        if temp <= low:
            return None, True
        return None, heating and temp < high

    return hold


def _regulated(level: float):
    def hold(temp: float, heating: bool) -> tuple[float | None, bool]:
        return (None, False) if temp > level else (level, True)

    return hold


def _model(h: float, k: float, tau: float, tau_off: float | None = None) -> learning.ThermalModel:
    return learning.ThermalModel(h=h, k=k, tau=tau, tau_off=tau_off, learned=True)


def _needed(model, outdoor: float, limit: float, target: float = MORNING):
    def needed(_minute: float, temp: float, q: float) -> float:
        found = model.minutes_to_heat(temp, target, outdoor, q)
        return limit if found is None else min(found, limit)

    return needed


def _night(model, outdoor, temp, q, minutes, limit, hold):
    """The room minute by minute: its states, and the minute the rule of the room starts it."""
    needed = _needed(model, outdoor, limit)
    states, heating = [], False
    for minute in range(minutes):
        states.append((temp, q, heating))
        if temp < MORNING and minutes - minute <= needed(minute, temp, q):
            return states, minute
        held, heating = hold(temp, heating)
        q, mean = learning._q_after(q, float(heating), 1.0, model.tau, model.tau_off)
        after = temp + model.rate(temp, outdoor, mean) / 60
        if held is not None and after >= held:
            after, q = held, model.k * (held - outdoor) / model.h
        temp = after
    return states, None


ROOMS = {
    "average house": _model(2.8, 0.07, 30.0),
    "insulated flat": _model(1.6, 0.035, 20.0),
    "old house": _model(4.5, 0.12, 30.0),
    "floor": _model(1.6, 0.04, 180.0),
    "floor, slow to fade": _model(1.6, 0.04, 180.0, 540.0),
}


class ExpectedStartTest(unittest.TestCase):
    def test_the_evening_shows_the_start_of_the_morning(self) -> None:
        for name, model in ROOMS.items():
            for hold_name, hold in (("relay", _relay(17.7, 18.3)), ("TRV", _regulated(NIGHT))):
                for outdoor in (-5.0, 5.0):
                    for limit in (60.0, 120.0, 360.0):
                        with self.subTest(room=name, hold=hold_name, out=outdoor, limit=limit):
                            states, real = _night(model, outdoor, 21.0, 0.5, 540, limit, hold)
                            for at in (0, 60, 180):
                                if real is not None and at >= real:
                                    continue
                                shown = learning.expected_start(
                                    model, *states[at][:2], 540 - at, limit, hold,
                                    lambda _m, o=outdoor: o, _needed(model, outdoor, limit),
                                    None, states[at][2],
                                )  # fmt: skip
                                if real is None:
                                    self.assertIsNone(shown)
                                    continue
                                self.assertIsNotNone(shown)
                                self.assertAlmostEqual(at + shown, real, delta=2)

    def test_the_temperature_of_now_was_hours_off(self) -> None:
        """At 22:00 the room is at the level of the morning: it seemed to need nothing."""
        model = _model(2.0, 0.05, 30.0)
        hold = _relay(17.7, 18.3)
        self.assertEqual(model.minutes_to_heat(21.0, 21.0, 5.0, 1.0), 0.0)
        shown = learning.expected_start(
            model, 21.0, 1.0, 540, 240, hold, lambda _m: 5.0, _needed(model, 5.0, 240)
        )
        _, real = _night(model, 5.0, 21.0, 1.0, 540, 240, hold)
        assert shown is not None and real is not None
        self.assertAlmostEqual(shown, real, delta=1)
        self.assertGreater(540 - shown, 150)

    def test_a_room_that_stays_warm_needs_no_start(self) -> None:
        model = _model(2.0, 0.001, 0.0)
        hold = _relay(17.7, 18.3)
        for limit in (30.0, 240.0):
            self.assertIsNone(
                learning.expected_start(
                    model, 21.5, 0.0, 480, limit, hold, lambda _m: 15.0, _needed(model, 15.0, limit)
                )
            )

    def test_never_before_the_longest_start_and_never_in_the_past(self) -> None:
        weak = _model(0.5, 0.05, 0.0)  # never gets to 21 °C
        hold = _relay(17.7, 18.3)
        needed = _needed(weak, -5.0, 90.0)
        self.assertEqual(
            learning.expected_start(weak, 18.0, 0.0, 480, 90, hold, lambda _m: -5.0, needed), 390
        )
        self.assertEqual(
            learning.expected_start(weak, 18.0, 0.0, 40, 90, hold, lambda _m: -5.0, needed), 0
        )

    def test_short_and_long_waits(self) -> None:
        model = _model(2.0, 0.05, 30.0)
        for remaining in (0.0, 0.4, 1.0, 1.5, 3000.0, 10080.0):
            shown = learning.expected_start(
                model, 18.0, 0.0, remaining, 120, _relay(17.7, 18.3), lambda _m: 5.0,
                _needed(model, 5.0, 120),
            )  # fmt: skip
            if shown is not None:
                self.assertTrue(math.isfinite(shown))
                self.assertGreaterEqual(shown, max(0.0, remaining - 120) - 1e-6)
                self.assertLessEqual(shown, remaining)

    def test_a_heating_that_gives_nothing_does_not_break_it(self) -> None:
        """A weather curve that leaves no heat on a warm day, with the sun holding the room."""
        model = learning.ThermalModel(h=0.2, k=0.01, c=0.01, s=3.0, learned=True)
        needed = _needed(model, 25.0, 120)
        shown = learning.expected_start(
            model, NIGHT, 0.0, 480, 120, _regulated(NIGHT), lambda _m: 25.0, needed, lambda _m: 0.5
        )
        self.assertIsNone(shown)

    def test_the_forecast_and_the_sun_count(self) -> None:
        model = learning.ThermalModel(h=2.0, k=0.05, s=2.0, learned=True)
        hold = _regulated(NIGHT)

        def start(out, sun=None) -> float:
            shown = learning.expected_start(
                model, 21.0, 0.0, 540, 400, hold, out, _needed(model, 0.0, 400), sun
            )
            assert shown is not None
            return shown

        # Without the night cooling it down, it starts later.
        self.assertGreater(start(lambda _m: 12.0), start(lambda _m: -10.0))
        self.assertGreater(start(lambda _m: 0.0, lambda _m: 0.3), start(lambda _m: 0.0))


if __name__ == "__main__":
    unittest.main()
