"""The band around the target with a cold and a hot tolerance (``engine.on_off_wanted``).

The cold tolerance is how far below the target the heating starts, the hot one
how far above it it stops; without a hot one the band is the same on both sides
(the hysteresis before). The limits are compared to the hundredth.
"""

from __future__ import annotations

import unittest

from tests.pure import engine


class ColdAndHotToleranceTest(unittest.TestCase):
    def test_starts_at_the_cold_and_stops_at_the_hot_tolerance(self) -> None:
        # Target 22, cold 0.5, hot 0: on at 21.5, off at 22.
        self.assertEqual(engine.on_off_wanted(False, 21.6, 22.0, 0.5, above=0.0), (False, False))
        self.assertEqual(engine.on_off_wanted(False, 21.5, 22.0, 0.5, above=0.0), (True, False))
        self.assertEqual(engine.on_off_wanted(True, 21.9, 22.0, 0.5, above=0.0), (True, False))
        self.assertEqual(engine.on_off_wanted(True, 22.0, 22.0, 0.5, above=0.0), (False, False))

    def test_a_hot_tolerance_above_the_target(self) -> None:
        self.assertEqual(engine.on_off_wanted(True, 22.0, 22.0, 0.5, above=0.1), (True, False))
        self.assertEqual(engine.on_off_wanted(True, 22.1, 22.0, 0.5, above=0.1), (False, False))

    def test_without_a_hot_tolerance_the_band_is_the_same_on_both_sides(self) -> None:
        self.assertEqual(engine.on_off_wanted(True, 22.2, 22.0, 0.3), (True, False))
        self.assertEqual(engine.on_off_wanted(True, 22.3, 22.0, 0.3), (False, False))
        self.assertEqual(engine.on_off_wanted(False, 21.7, 22.0, 0.3), (True, False))

    def test_the_limits_are_compared_to_the_hundredth(self) -> None:
        # 22 - 0.3 is 21.699999... in floating point: 21.7 still starts it.
        self.assertEqual(engine.on_off_wanted(False, 21.7, 22.0, 0.3, above=0.0), (True, False))
        # 21.4 + 0.7 is 22.099999...: 22.1 still stops it.
        self.assertEqual(engine.on_off_wanted(True, 22.1, 21.4, 0.3, above=0.7), (False, False))

    def test_the_learned_inertia_stops_before_the_hot_tolerance(self) -> None:
        # The heat on its way takes the room to 22.0: with a hot tolerance of 0 it stops now.
        self.assertEqual(
            engine.on_off_wanted(True, 21.8, 22.0, 0.5, lambda heating: 22.0, above=0.0),
            (False, True),
        )
        self.assertEqual(
            engine.on_off_wanted(True, 21.8, 22.0, 0.5, lambda heating: 21.9, above=0.0),
            (True, False),
        )


if __name__ == "__main__":
    unittest.main()
