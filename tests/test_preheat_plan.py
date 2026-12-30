"""The prediction kept beside how an optimal start ended."""

from __future__ import annotations

import unittest
from datetime import UTC, datetime, timedelta

from tests.pure import preheat

T = datetime(2026, 11, 25, 7, 0, tzinfo=UTC)
PLAN = {"predicted": 74, "limit": 60, "learned": True, "outdoor": 2.5}


def _run(steps) -> dict:
    tracker = preheat.PreheatTracker(None, 10)
    for minutes, preheating, current, holding, plan in steps:
        now = T + timedelta(minutes=minutes)
        tracker.observe(now, preheating, T, "home", 21.0, current, holding, plan)
    return tracker.results[0]


class PlanTest(unittest.TestCase):
    def test_the_minutes_predicted_and_the_ones_it_took(self) -> None:
        late = _run([
            (-60, True, 19.8, None, PLAN),
            (-30, True, 20.4, None, {**PLAN, "predicted": 30}),  # what it started with stays
            (0, False, 20.8, "home", None),
            (20, False, 21.0, "home", None),
        ])  # fmt: skip
        self.assertEqual(late["offset"], 20)
        self.assertEqual(late["took"], 80)
        self.assertEqual({k: late[k] for k in PLAN}, PLAN)
        self.assertEqual((late["from"], late["to"]), (19.8, 21.0))

    def test_reached_early_and_not_reached(self) -> None:
        early = _run([(-60, True, 20.0, None, PLAN), (-15, True, 21.0, None, PLAN),
                      (0, False, 21.0, "home", None)])  # fmt: skip
        self.assertEqual((early["offset"], early["took"]), (-15, 45))
        missed = _run([(-60, True, 19.0, None, PLAN), (0, False, 20.0, "home", None),
                       (90, False, 20.5, "eco", None)])  # fmt: skip
        self.assertEqual((missed["offset"], missed["took"]), (None, None))
        self.assertEqual(missed["predicted"], 74)


if __name__ == "__main__":
    unittest.main()
