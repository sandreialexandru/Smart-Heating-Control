"""How warm the radiators are (q) after a pause of the learning, and the learning kept by an update."""

from __future__ import annotations

import json
import math
import unittest
from datetime import UTC, datetime, timedelta

from tests.pure import learning

T0 = datetime(2026, 11, 2, tzinfo=UTC)
FLOOR = (180.0, 540.0)


def _heated(minutes: int = 3 * 1440) -> tuple[learning.ThermalLearner, datetime]:
    """A learner that saw a room heat and cool, the heating on at the end."""
    learner = learning.ThermalLearner()
    temp, q, now = 19.0, 0.0, T0
    for i in range(0, minutes + 1, 5):
        now = T0 + timedelta(minutes=i)
        heating = (i // 360) % 2 == 1 or i == minutes
        learner.observe(now, heating, round(temp, 2), 5.0)
        for _ in range(5):
            q = float(heating) + (q - float(heating)) * math.exp(-1 / 30)
            temp += (2.0 * q - 0.05 * (temp - 5.0)) / 60
    return learner, now


def _q(learner: learning.ThermalLearner, pair: tuple[float, float]) -> float:
    return next(fit.q for fit in learner.fits if fit.pair == pair)


def _learned(learner: learning.ThermalLearner) -> list:
    """All that was learned (without q)."""
    return [
        [value for name, value in zip(fit._FIELDS, fit.as_list(), strict=False) if name != "q"]
        + [fit.windows]
        for fit in learner.fits
    ] + [learner.heat_windows, learner.idle_windows, learner.outdoor_sum, learner.outdoor_weight]


class PauseTest(unittest.TestCase):
    def test_the_radiators_cool_down_in_mode_off(self) -> None:
        learner, now = _heated()
        for fit in learner.fits:
            fit.q = 1.0
        before = _learned(learner)
        learner.follow(now, False)
        for hour in range(1, 73):
            learner.follow(now + timedelta(hours=hour), False)
        after = now + timedelta(hours=72)
        for pair in ((30.0, 30.0), FLOOR):
            self.assertAlmostEqual(_q(learner, pair), math.exp(-72 * 60 / pair[1]), places=9)
        self.assertEqual(_q(learner, (0.0, 0.0)), 0.0)
        # Back on: the prediction starts from cold radiators, and nothing learned was lost.
        learner.observe(after, False, 17.0, 5.0)
        self.assertLess(_q(learner, FLOOR), 0.001)
        self.assertEqual(_learned(learner), before)

    def test_looked_at_often_or_once_it_cools_the_same(self) -> None:
        often, now = _heated()
        once, _ = _heated()
        for minute in range(601):
            often.follow(now + timedelta(minutes=minute), False)
        once.follow(now, False)
        once.follow(now + timedelta(minutes=600), False)
        for a, b in zip(often.fits, once.fits, strict=True):
            self.assertAlmostEqual(a.q, b.q, places=9)

    def test_the_frost_protection_warms_them_in_mode_off(self) -> None:
        learner, now = _heated()
        learner.follow(now, False)
        learner.follow(now + timedelta(days=10), True)
        self.assertLess(_q(learner, FLOOR), 0.01)
        learner.follow(now + timedelta(days=10, minutes=180), True)
        self.assertAlmostEqual(_q(learner, FLOOR), 1 - math.exp(-1), places=2)

    def test_after_a_restart_the_last_state_goes_on(self) -> None:
        """The devices keep their target while Home Assistant is off."""
        for heating in (True, False):
            learner, now = _heated()
            now += timedelta(minutes=5)
            learner.observe(now, heating, 20.0, 5.0)
            before = {fit.pair: fit.q for fit in learner.fits}
            again = learning.ThermalLearner.from_dict(json.loads(json.dumps(learner.as_dict())))
            again.observe(now + timedelta(hours=6), heating, 20.0, 5.0)
            for pair in ((30.0, 30.0), (180.0, 180.0), FLOOR):
                u = float(heating)
                tau = pair[0] if u > before[pair] else pair[1]
                expected = u + (before[pair] - u) * math.exp(-360 / tau)
                self.assertAlmostEqual(_q(again, pair), expected, places=9)

    def test_without_a_temperature_they_are_followed_too(self) -> None:
        learner, now = _heated()
        learner.observe(now + timedelta(minutes=1), False, None, 5.0)
        learner.observe(now + timedelta(hours=60), False, 18.0, 5.0)
        self.assertLess(_q(learner, FLOOR), 0.01)

    def test_a_clock_set_back_changes_nothing(self) -> None:
        learner, now = _heated()
        before = [fit.q for fit in learner.fits[1:]]
        again = learning.ThermalLearner.from_dict(learner.as_dict())
        again.observe(now - timedelta(days=1), True, 20.0, 5.0)
        self.assertEqual([fit.q for fit in again.fits[1:]], before)


class UpdateTest(unittest.TestCase):
    def test_the_learning_of_the_version_before_goes_on(self) -> None:
        """Data saved without the time of q loads whole, and learns on as before the update."""
        learner, now = _heated()
        saved = learner.as_dict()
        del saved["q_at"], saved["q_input"]
        self.assertEqual(saved["version"], 8)
        updated = learning.ThermalLearner.from_dict(json.loads(json.dumps(saved)))
        self.assertTrue(updated.learned)
        self.assertEqual(updated.model, learner.model)
        self.assertEqual(_learned(updated), _learned(learner))
        self.assertEqual([f.q for f in updated.fits], [f.q for f in learner.fits])
        windows = updated.fits[0].windows
        for minute in range(5, 66, 5):
            updated.observe(now + timedelta(minutes=minute), False, 20.0 - minute / 100, 5.0)
        self.assertEqual(updated.fits[0].windows, windows + 2)

    def test_a_broken_time_does_not_lose_the_learning(self) -> None:
        learner, _ = _heated()
        for bad in (
            {"q_at": "yesterday"},
            {"q_at": 5},
            {"q_at": "2026-11-05T00:00:00"},  # no time zone
            {"q_input": "x"},
            {"q_input": float("nan")},
        ):
            again = learning.ThermalLearner.from_dict({**learner.as_dict(), **bad})
            self.assertEqual(again.model, learner.model, bad)
            self.assertIsNone(again._q_at, bad)
            again.observe(T0 + timedelta(days=30), False, 18.0, 5.0)


if __name__ == "__main__":
    unittest.main()
