"""A criterion that drops out for a few seconds does not hold the source back; one
gone for at least the switching time starts the waiting again (after 2.7.3)."""

from __future__ import annotations

import unittest
from datetime import UTC, datetime, timedelta

from tests.pure import source_choice as choice

SourceChooser = choice.SourceChooser
T0 = datetime(2026, 11, 13, 12, 0, tzinfo=UTC)
DELAY = timedelta(minutes=15)
MIN = timedelta(minutes=1)
SEC = timedelta(seconds=1)


class ShortGapsTest(unittest.TestCase):
    def _on_with_drops(self, gap: timedelta) -> datetime | None:
        """On from T0, gone for ``gap`` every 10 minutes: when the secondary one is chosen."""
        chooser = SourceChooser("auto", "primary")
        chooser.wanted(T0 - MIN, False, True, DELAY)
        t = T0
        while t < T0 + timedelta(hours=3):
            criterion = None if (t - T0) % (10 * MIN) < gap and t > T0 else True
            if chooser.wanted(t, criterion, True, DELAY) == "secondary":
                return t
            chooser.active = chooser.decided
            t += 5 * SEC
        return None

    def test_drops_of_ten_seconds_every_ten_minutes_do_not_hold_it_back(self) -> None:
        self.assertEqual(self._on_with_drops(10 * SEC), T0 + DELAY)

    def test_a_drop_as_long_as_the_switching_time_starts_the_waiting_again(self) -> None:
        chooser = SourceChooser("auto", "primary")
        chooser.wanted(T0, True, True, DELAY)
        chooser.wanted(T0 + MIN, None, True, DELAY)
        back = T0 + MIN + DELAY
        self.assertEqual(chooser.wanted(back, True, True, DELAY), "primary")
        self.assertEqual(chooser.switch_at(True, DELAY), back + DELAY)

    def test_a_shorter_drop_keeps_the_waiting(self) -> None:
        chooser = SourceChooser("auto", "primary")
        chooser.wanted(T0, True, True, DELAY)
        chooser.wanted(T0 + MIN, None, True, DELAY)
        back = T0 + 11 * MIN  # gone 10 minutes, less than the 15
        self.assertEqual(chooser.wanted(back, True, True, DELAY), "primary")
        self.assertEqual(chooser.switch_at(True, DELAY), T0 + DELAY)
        self.assertEqual(chooser.wanted(T0 + DELAY, True, True, DELAY), "secondary")

    def test_back_with_the_other_value_waits_from_then(self) -> None:
        chooser = SourceChooser("auto", "secondary")
        chooser.wanted(T0, True, True, DELAY)
        chooser.wanted(T0 + MIN, None, True, DELAY)
        back = T0 + 2 * MIN
        self.assertEqual(chooser.wanted(back, False, True, DELAY), "secondary")
        self.assertEqual(chooser.switch_at(False, DELAY), back + DELAY)


if __name__ == "__main__":
    unittest.main()
