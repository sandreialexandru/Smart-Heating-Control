"""Thermostats that regulate by themselves: which of their heating is learned from."""

from __future__ import annotations

import math
import random
import unittest
from datetime import UTC, datetime, timedelta

from tests.pure import learning

T0 = datetime(2026, 11, 1, tzinfo=UTC)


class ApproachTest(unittest.TestCase):
    def test_only_the_way_to_the_target_counts(self) -> None:
        approach = learning.Approach()
        for temp, held in (
            (18.0, False),
            (20.8, False),
            (20.9, True),  # 0.1 °C below: holding
            (21.2, True),
            (20.5, True),  # still holding: not a new way up
            (20.0, True),
            (19.9, False),  # more than 1 °C below: heating up again
            (20.5, False),
            (20.95, True),
        ):
            with self.subTest(temp=temp):
                self.assertEqual(approach.holding(True, temp, 21.0), held)

    def test_a_higher_target_is_a_new_way_up(self) -> None:
        approach = learning.Approach()
        self.assertTrue(approach.holding(True, 18.0, 18.0))
        self.assertFalse(approach.holding(True, 18.0, 21.0))
        self.assertTrue(approach.holding(True, 21.0, 21.0))
        # A lower one is not: the room is above it.
        self.assertTrue(approach.holding(True, 21.0, 20.0))

    def test_without_heating_everything_counts(self) -> None:
        approach = learning.Approach()
        self.assertFalse(approach.holding(False, 21.0, 21.0))
        self.assertTrue(approach.arrived)
        self.assertTrue(approach.holding(True, 20.6, 21.0))

    def test_unknown_values_start_again(self) -> None:
        for current, target in ((None, 21.0), (20.0, None), (None, None)):
            approach = learning.Approach(arrived=True, target=21.0)
            self.assertFalse(approach.holding(True, current, target))
            self.assertFalse(approach.arrived)

    def test_a_trv_room_learns_its_real_speed(self) -> None:
        """A TRV opening in proportion (band 1 °C) that always says it heats while open."""
        room = learning.ThermalModel(h=2.6, k=0.05, tau=25.0)
        old, new, approach = (
            learning.ThermalLearner(),
            learning.ThermalLearner(),
            learning.Approach(),
        )
        dice, temp, q = random.Random(4), 20.0, 0.0
        errors = {"old": [], "new": []}
        for minute in range(21 * 1440):
            clock = minute % 1440
            outdoor = 4 + 4 * math.sin(minute / 3000)
            target = 21.0 if 420 <= clock < 1380 else 18.0
            opened = min(1.0, max(0.0, target + 0.5 - temp))
            if minute % 5 == 0:
                now, seen = T0 + timedelta(minutes=minute), round(temp + dice.gauss(0, 0.02), 1)
                heating = opened > 0.03
                holding = approach.holding(heating, seen, target)
                old.observe(now, heating, seen, outdoor)
                new.observe(now, heating, seen, outdoor, holding)
                if clock == 300 and minute > 10 * 1440:
                    real = room.minutes_to_heat(seen, 20.5, outdoor, q)
                    for name, one in (("old", old), ("new", new)):
                        found = one.model.minutes_to_heat(
                            seen, 20.5, outdoor, one.q, None, one.wall
                        )
                        errors[name].append(abs((found or 1440) - real))
            q, mean = learning._q_after(q, opened, 1.0, 25.0)
            temp += room.rate(temp, outdoor, mean) / 60
        self.assertGreater(sum(errors["old"]) / len(errors["old"]), 100)
        self.assertLess(sum(errors["new"]) / len(errors["new"]), 25)


if __name__ == "__main__":
    unittest.main()


def test_a_learned_model_stays_in_use_through_weeks_at_one_target() -> None:
    """Only stretches without heating: the count of those with it fades below what is asked."""
    learner = learning.ThermalLearner()
    learner.stay_learned()
    assert not learner.learned, "nothing learned yet, nothing kept"
    now, temp, q = T0, 18.0, 0.0
    for step in range(12 * 24 * 4):
        heating = step % 24 < 12
        learner.observe(now, heating, round(temp, 2), 5.0)
        q = float(heating)
        temp += (2.0 * q - 0.05 * (temp - 5.0)) / 12
        now += timedelta(minutes=5)
    assert learner.learned
    before = learner.model.h
    learner.heat_windows = learning.LEARNED_WINDOWS
    for _ in range(12 * 24):
        was = learner.learned
        learner.observe(now, False, round(temp, 2), 5.0)
        if was:
            learner.stay_learned()
        temp -= 0.05 * (temp - 5.0) / 12
        now += timedelta(minutes=5)
        assert learner.learned
    assert learner.heat_windows == learning.LEARNED_WINDOWS
    assert abs(learner.model.h - before) < 0.3
    # The house gets rid of its outdoor temperature: everything starts anew.
    learner.observe(now, False, round(temp, 2), None, False, False)
    learner.stay_learned()
    assert not learner.learned
