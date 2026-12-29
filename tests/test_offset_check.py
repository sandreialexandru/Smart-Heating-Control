"""A TRV that does not take its offset into account: found out by the corrections and a probe."""

from __future__ import annotations

import random
import unittest
from datetime import UTC, datetime, timedelta

from tests.pure import offset_check as oc

T0 = datetime(2026, 11, 3, 6, 0, tzinfo=UTC)


class Trv:
    """A TRV by the radiator, corrected every 10 minutes as the room does it."""

    def __init__(self, *, applied: bool, room: float = 21.0, limit: float = 10.0) -> None:
        self.applied, self.room, self.limit = applied, room, limit
        self.offset = 0.0
        self.check = oc.OffsetCheck()
        self.now = T0
        self.written: list[float] = []

    def reading(self, raw: float) -> float:
        return round(raw + (self.offset if self.applied else 0), 1)

    def step(self, raw: float, minutes: int = 10) -> str | None:
        """The TRV reports ``raw`` (and its offset); then a correction or the probe."""
        self.now += timedelta(minutes=minutes)
        seen = self.reading(raw)
        verdict = self.check.report(self.offset, seen) or self.check.judge(
            self.offset, seen, self.now
        )
        if self.check.verdict == oc.IGNORED:
            return verdict
        value = round(self.offset + self.room - seen, 1)
        kept = max(-self.limit, min(self.limit, value))
        back = self.check.probe(self.offset, at_limit=kept == self.offset and value != kept)
        if back is None and (self.check.probing or abs(kept - self.offset) < 0.1 - 1e-6):
            return verdict
        new = kept if back is None else back
        self.check.written(new, self.offset, seen, self.now, probe=back is not None)
        self.offset = new
        self.written.append(new)
        return verdict


class OffsetCheckTest(unittest.TestCase):
    def test_ignored_after_three_corrections_and_three_jumps(self) -> None:
        trv = Trv(applied=False)
        # The TRV reads 23 (a little noise), the room 21: −2, −4, −6, then back to 0,
        # −6 and 0 again, none of them seen.
        raws = [23.0, 23.1, 23.0, 23.1, 23.0, 23.1, 23.0]
        verdicts = [trv.step(raw) for raw in raws]
        self.assertEqual(verdicts, [None] * 6 + [oc.IGNORED])
        self.assertEqual(trv.written, [-2.0, -4.1, -6.1, 0.0, -6.1, 0.0])
        self.assertEqual(trv.offset, 0.0)
        self.assertIsNone(trv.check.as_dict())

    def test_the_same_reading_may_be_an_old_one(self) -> None:
        trv = Trv(applied=False)
        for _ in range(4):
            trv.step(23.0)
        self.assertTrue(trv.check.probing)
        for _ in range(5):  # 50 minutes: still not told from a TRV that measures seldom
            self.assertIsNone(trv.step(23.0))
        self.assertEqual(trv.written[-1], 0.0)
        trv.step(23.0)  # an hour: that jump was not seen
        self.assertEqual(trv.written[-1], -6.0)

    def test_a_working_offset_needs_no_probe(self) -> None:
        trv = Trv(applied=True)
        for raw in (23.0, 23.5, 23.2, 24.0, 23.6, 22.8, 22.0):
            trv.step(raw)
            self.assertFalse(trv.check.probing)
        self.assertAlmostEqual(trv.offset, -1.0)

    def test_a_radiator_hides_a_working_offset(self) -> None:
        trv = Trv(applied=True)
        # Warming as fast as it is corrected: the TRV says 23 all the time.
        for raw in (23.0, 25.0, 27.0):
            trv.step(raw)
        self.assertEqual(trv.offset, -6.0)
        trv.step(29.0)
        self.assertTrue(trv.check.probing)
        self.assertEqual(trv.offset, 0.0)
        # The first report tells it, well before 10 minutes; corrected again.
        self.assertEqual(trv.step(29.2, minutes=1), oc.WORKS)
        self.assertAlmostEqual(trv.offset, -8.2)
        # Never probed again.
        for raw in (31.0, 33.0, 35.0, 37.0):
            trv.step(raw)
        self.assertFalse(trv.check.probing)

    def test_small_corrections_wait_for_a_jump_that_can_be_seen(self) -> None:
        trv = Trv(applied=False)
        for _ in range(9):
            trv.step(21.1)
        self.assertFalse(trv.check.probing)
        for _ in range(3):
            trv.step(21.1)
        self.assertTrue(trv.check.probing)

    def test_a_short_range_is_probed_at_its_limit(self) -> None:
        trv = Trv(applied=False, limit=2.5)
        verdicts = [trv.step(23.0 + 0.1 * (i % 2)) for i in range(7)]
        self.assertIn(oc.IGNORED, verdicts)
        self.assertEqual(trv.offset, 0.0)

    def test_a_write_the_entity_does_not_show_counts_for_nothing(self) -> None:
        check = oc.OffsetCheck()
        for i in range(6):
            now = T0 + timedelta(minutes=10 * i)
            check.report(0.0, 23.0)
            check.judge(0.0, 23.0, now)
            self.assertIsNone(check.probe(0.0, at_limit=False))
            check.written(-2.0, 0.0, 23.0, now)
        self.assertEqual(check.count, 0)

    def test_the_corrections_are_kept_over_a_restart(self) -> None:
        trv = Trv(applied=False)
        trv.step(23.0)
        trv.step(23.0)
        self.assertEqual(trv.check.as_dict(), {"start": 0.0, "last": -4.0, "count": 1})
        trv.check = oc.OffsetCheck(trv.check.as_dict())
        for _ in range(3):
            trv.step(23.0)
        self.assertEqual(trv.written[-1], 0.0)  # back to the real start
        # The offset changed meanwhile: a new run.
        check = oc.OffsetCheck({"start": 0.0, "last": -4.0, "count": 2})
        check.judge(-1.0, 23.0, T0)
        self.assertIsNone(check.as_dict())
        self.assertIsNone(oc.OffsetCheck({"start": "x"}).as_dict())

    def test_random_rooms(self) -> None:
        """A working offset is not stopped, one ignored is, whatever the radiator does."""
        for applied in (True, False):
            wrong = 0
            for seed in range(150):
                r = random.Random(seed)
                trv = Trv(applied=applied)
                gain, tau, near = r.uniform(1, 6), r.uniform(10, 40), 0.0
                bias = r.choice((-1, 1)) * r.uniform(0.3, 2)
                for minute in range(24 * 60):
                    heat = (minute // r.randint(20, 90)) % 2
                    near += (gain * heat - near) / tau
                    raw = 21 + bias + near + r.gauss(0, 0.03)
                    trv.check.report(trv.offset, trv.reading(raw))
                    if minute % 10 == 9:
                        trv.step(raw)
                wrong += (trv.check.verdict == oc.IGNORED) == applied
            self.assertLessEqual(wrong, 3 if applied else 8, f"applied={applied}")


if __name__ == "__main__":
    unittest.main()
