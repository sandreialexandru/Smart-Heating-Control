"""The learned inertia below the band, and a learned room that heats only a little (#129).

A strong floor heating (much heat in a few minutes, given to the room for hours)
warms up from the night level: the heating must stop once the floor holds enough,
not only when the room is back in its band. In rooms where that does not happen
(electric, ordinary radiators) nothing changes.
"""

from __future__ import annotations

import math
import random
import unittest
from datetime import UTC, datetime, timedelta

from tests.pure import engine, learning

T0 = datetime(2026, 11, 1, tzinfo=UTC)


def _days(
    *, h: float, k: float, tau: float, below: bool, seed: int = 1, days: int = 12, dead: int = 0
) -> dict:
    """A relay room, 20 °C from 06:30 to 22:30 and 19 °C at night, learned from nothing."""
    rnd = random.Random(seed)
    daily = [rnd.uniform(-2, 9) for _ in range(days)]
    learner = learning.ThermalLearner()
    temp, q, on, before = 19.0, 0.0, False, None
    asked = [False] * (dead + 1)
    peak, cold, minutes, starts, trace = 0.0, 0, 0, 0, []
    for i in range(days * 1440):
        day, minute = divmod(i, 1440)
        out = daily[day] + 3 * math.sin(2 * math.pi * (minute / 1440 - 0.375))
        asked.append(on)
        q += ((1.0 if asked[-1 - dead] else 0.0) - q) * (1 - math.exp(-1 / tau))
        temp += (h * q - k * (temp - out) + rnd.gauss(0, 0.1)) / 60
        reading = round(temp, 1)
        if reading != before or i % 5 == 0:
            before = reading
            learned = learner.learned
            learner.observe(T0 + timedelta(minutes=i), on, reading, round(out, 1))
            if learned:
                learner.stay_learned()
            model, extreme = learner.model, None
            if model.learned:

                def extreme(heating: bool, m=model, r=reading, o=out) -> float:
                    return m.extreme(r, o, learner.q, heating, None, learner.wall)

            target = 20.0 if 390 <= minute < 1350 else 19.0
            was = on
            on, _ = engine.on_off_wanted(on, reading, target, 0.3, extreme, below_too=below)
            starts += on and not was
        trace.append(on)
        if day >= 5 and 390 <= minute < 1350:
            peak = max(peak, temp)
            if minute >= 600:
                minutes += 1
                cold += temp < 19.5
    return {"peak": peak, "cold": cold / minutes, "starts": starts / days, "trace": trace}


class BelowTheBandTest(unittest.TestCase):
    """The decision itself (target 21, band 20.7 – 21.3)."""

    def _wanted(self, on: bool, current: float, peak: float, **kw) -> tuple[bool, bool]:
        return engine.on_off_wanted(
            on, current, 21.0, 0.3, lambda heating: -99.0 if heating else peak, **kw
        )

    def test_only_when_asked_for(self) -> None:
        self.assertEqual(self._wanted(True, 19.0, 25.0), (True, False))
        self.assertEqual(self._wanted(False, 19.0, 25.0), (True, False))

    def test_stops_when_the_heat_on_its_way_reaches_the_top(self) -> None:
        self.assertEqual(self._wanted(True, 19.0, 21.3, below_too=True), (False, True))
        self.assertEqual(self._wanted(True, 19.0, 21.29, below_too=True), (True, False))

    def test_starts_again_when_it_no_longer_reaches_the_target(self) -> None:
        # Between the target and the top it stays as it was: no switching to and fro.
        self.assertEqual(self._wanted(False, 19.0, 21.1, below_too=True), (False, True))
        self.assertEqual(self._wanted(True, 19.0, 21.1, below_too=True), (True, False))
        self.assertEqual(self._wanted(False, 19.0, 21.0, below_too=True), (False, True))
        self.assertEqual(self._wanted(False, 19.0, 20.99, below_too=True), (True, False))

    def test_also_right_at_the_bottom(self) -> None:
        self.assertEqual(self._wanted(True, 20.7, 21.4, below_too=True), (False, True))

    def test_the_top_and_a_room_without_a_model_as_before(self) -> None:
        self.assertEqual(self._wanted(True, 21.3, -99.0, below_too=True), (False, False))
        self.assertEqual(
            engine.on_off_wanted(True, 19.0, 21.0, 0.3, None, below_too=True), (True, False)
        )
        self.assertEqual(
            engine.on_off_wanted(False, 19.0, 21.0, 0.3, None, below_too=True), (True, False)
        )

    def test_a_hot_tolerance_of_0(self) -> None:
        self.assertEqual(self._wanted(True, 19.0, 21.0, above=0.0, below_too=True), (False, True))
        self.assertEqual(self._wanted(False, 19.0, 20.9, above=0.0, below_too=True), (True, False))


class RealLifeTest(unittest.TestCase):
    """Whole days of a room, with and without it."""

    def test_a_strong_floor_no_longer_overheats(self) -> None:
        for seed in (1, 2, 3):
            floor = {"h": 6.0, "k": 0.02, "tau": 90.0, "seed": seed, "dead": 3}
            old, new = _days(below=False, **floor), _days(below=True, **floor)
            self.assertGreater(old["peak"], 21.5)
            self.assertLess(new["peak"], old["peak"] - 0.5)
            self.assertLess(new["cold"], 0.03)
            self.assertLess(new["starts"], old["starts"] + 4)

    def test_a_slow_floor(self) -> None:
        for seed in (1, 2):
            floor = {"h": 1.6, "k": 0.04, "tau": 180.0, "seed": seed, "dead": 5}
            old, new = _days(below=False, **floor), _days(below=True, **floor)
            self.assertLess(new["peak"], old["peak"])
            self.assertLess(new["cold"], old["cold"] + 0.03)

    def test_an_electric_heater_exactly_as_before(self) -> None:
        heater = {"h": 3.0, "k": 0.05, "tau": 0.5}
        self.assertEqual(
            _days(below=False, **heater)["trace"], _days(below=True, **heater)["trace"]
        )

    def test_radiators_as_warm_as_before(self) -> None:
        radiators = {"h": 2.0, "k": 0.05, "tau": 30.0, "dead": 3}
        old, new = _days(below=False, **radiators), _days(below=True, **radiators)
        self.assertLessEqual(new["peak"], old["peak"] + 0.05)
        self.assertLess(new["cold"], old["cold"] + 0.01)


class StaysLearnedTest(unittest.TestCase):
    """A strong floor that needs a few minutes of heating a day."""

    def _learner(self, keep: bool) -> tuple[learning.ThermalLearner, int]:
        learner, now, lost = learning.ThermalLearner(), T0, 0
        temp, q = 19.0, 0.0
        for day in range(30):
            for minute in range(0, 1440, 5):
                # Three days with long runs, then 10 minutes in the morning.
                on = minute % 360 < 60 if day < 3 else 360 <= minute < 370
                q += ((1.0 if on else 0.0) - q) * (1 - math.exp(-5 / 90))
                temp += (6.0 * q - 0.02 * (temp - 5.0)) * 5 / 60
                was = learner.learned
                learner.observe(now, on, round(temp, 1), 5.0)
                if was and keep:
                    learner.stay_learned()
                lost += was and not learner.learned
                now += timedelta(minutes=5)
        return learner, lost

    def test_it_is_not_sent_back_to_learning(self) -> None:
        without, lost = self._learner(keep=False)
        self.assertGreater(lost, 0)
        self.assertFalse(without.learned)
        kept, lost = self._learner(keep=True)
        self.assertEqual(lost, 0)
        self.assertTrue(kept.model.learned)
        self.assertGreater(kept.model.tau, 0)

    def test_reset_still_starts_anew(self) -> None:
        kept, _ = self._learner(keep=True)
        kept.reset()
        kept.stay_learned()
        self.assertFalse(kept.learned)


if __name__ == "__main__":
    unittest.main()
