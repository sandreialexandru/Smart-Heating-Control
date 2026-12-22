"""The heat source chosen survives an unknown criterion and a source that was
unavailable for a while; the time the criterion is unknown is no waiting (2.7.3rc19)."""

from __future__ import annotations

import unittest
from datetime import UTC, datetime, timedelta

from tests.pure import source_choice as choice

SourceChooser = choice.SourceChooser
T0 = datetime(2026, 11, 13, 12, 0, tzinfo=UTC)
DELAY = timedelta(minutes=15)


class UnknownCriterionTest(unittest.TestCase):
    def test_the_chosen_source_comes_back_after_the_other_one_stood_in(self) -> None:
        chooser = SourceChooser("auto", "primary")
        self.assertEqual(chooser.wanted(T0, False, True, DELAY), "primary")
        # The primary one is unavailable: the house puts the secondary one in use.
        chooser.active = "secondary"
        # The criterion becomes unknown: the source chosen stays the primary one,
        # so the house uses it again as soon as it is back.
        later = T0 + timedelta(hours=3)
        self.assertEqual(chooser.wanted(later, None, True, DELAY), "primary")
        self.assertEqual(chooser.decided, "primary")

    def test_the_unknown_time_does_not_count_for_the_delay(self) -> None:
        chooser = SourceChooser("auto", "primary")
        self.assertEqual(chooser.wanted(T0, False, True, DELAY), "primary")
        on = T0 + timedelta(minutes=1)
        self.assertEqual(chooser.wanted(on, True, True, DELAY), "primary")
        # Unknown for 30 minutes, then on again: the 15 minutes start again.
        self.assertEqual(chooser.wanted(on + timedelta(minutes=1), None, True, DELAY), "primary")
        back = on + timedelta(minutes=31)
        self.assertEqual(chooser.wanted(back + timedelta(seconds=10), True, True, DELAY), "primary")
        self.assertEqual(chooser.switch_at(True, DELAY), back + timedelta(seconds=10) + DELAY)
        self.assertEqual(
            chooser.wanted(back + timedelta(minutes=16), True, True, DELAY), "secondary"
        )

    def test_saved_and_read_back(self) -> None:
        chooser = SourceChooser("auto", "secondary", "primary")
        self.assertEqual((chooser.active, chooser.decided), ("secondary", "primary"))
        self.assertEqual(chooser.wanted(T0, None, True, DELAY), "primary")
        self.assertIsNone(SourceChooser("auto", "secondary", "pump").decided)


if __name__ == "__main__":
    unittest.main()
