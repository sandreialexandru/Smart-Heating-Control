"""Does a TRV take its temperature offset into account?

The offset calibration writes ``offset + (room − what the TRV reports)``. A device
that reports its temperature without the offset shows the same difference after each
correction, so the offset would walk to its limit. Seen here: the corrections in a row
that did not move the reported temperature. A radiator that warms up can hide one that
works, so after them comes a probe: the offset goes back to where it was before those
corrections, a jump the device must show if the offset counts. The device ignores the
offset only when the jump back, the one forth and the one back again all stay unseen;
the offset is then where it was at the start.

The offset shows at once in what a device reports, a radiator needs minutes: any report
after a write that follows the offset is enough, not only the last one.

No Home Assistant here: temperatures and offsets in the unit of the offset.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

# This many corrections in a row without effect, then the probe.
CORRECTIONS_WITHOUT_EFFECT = 3
# The probe moves the offset at least this much (°C): a smaller jump is lost in the
# step of the TRV's own reading (0.5 on many) and in what the radiator does meanwhile.
PROBE_JUMP = 1.0
# The jumps of the probe (back, forth, back) that must all stay unseen.
PROBE_JUMPS = 3
# A reading still exactly the same may be an old one (some TRVs measure seldom but
# report other things meanwhile): a jump counts as unseen only after this long.
PROBE_SAME_READING = timedelta(minutes=60)
# Two offsets (or readings) nearer than this are the same one (floating point).
_SAME = 1e-6

WORKS = "works"
IGNORED = "ignored"


def _follows(moved: float, change: float) -> bool:
    """The reported temperature moved nearer to the change of the offset than to none."""
    return abs(moved - change) < abs(moved) - _SAME


class OffsetCheck:
    """The corrections of one offset entity, and what came of them."""

    def __init__(self, stored: Any = None) -> None:
        """``stored``: the corrections without effect kept over a restart (:meth:`as_dict`)."""
        # Known until the room starts again: the offset works, or the device ignores it.
        self.verdict: str | None = None
        # The offset before the first of the corrections without effect.
        self.start: float | None = None
        self.count = 0
        # The offset the last write left (to pick the corrections up after a restart).
        self._last: float | None = None
        # The last write, not judged yet: the offset and the reading before it, when.
        self._before: tuple[float, float, datetime] | None = None
        self._followed = False
        self._restored = False
        # The probe: its jump now (0: none), and the offset it left.
        self._jump = 0
        self._held = 0.0
        if isinstance(stored, dict):
            try:
                start, last = float(stored["start"]), float(stored["last"])
                count = int(stored["count"])
            except (KeyError, TypeError, ValueError):
                return
            self.start, self._last, self.count = start, last, count
            self._restored = True

    def as_dict(self) -> dict[str, Any] | None:
        """The corrections to go on from after a restart; None when there are none."""
        if self.verdict is not None or self._jump or self.start is None or self._last is None:
            return None
        return {"start": self.start, "last": self._last, "count": self.count}

    @property
    def probing(self) -> bool:
        """The probe runs: the offset is not corrected meanwhile."""
        return self._jump > 0

    def _forget(self) -> None:
        self.start = self._last = self._before = None
        self.count = self._jump = 0

    def _decided(self, verdict: str) -> str:
        self._forget()
        self.verdict = verdict
        return verdict

    def report(self, offset: float, reading: float) -> str | None:
        """The device reported after the last write (any report, as soon as it comes).

        Returns ``WORKS`` when that ends the probe.
        """
        if self.verdict is not None or self._before is None:
            return None
        before, seen, _at = self._before
        change = offset - before
        if abs(change) > _SAME and _follows(reading - seen, change):
            self._followed = True
            if self._jump:
                return self._decided(WORKS)
        return None

    def judge(self, offset: float, reading: float, now: datetime) -> str | None:
        """The pause after a write is over: what the reports since then said.

        Returns ``IGNORED`` when the last jump of the probe stayed unseen too.
        """
        if self.verdict is not None:
            return None
        if self._before is None:
            if self._restored and self._last is not None and abs(offset - self._last) > _SAME:
                self._forget()  # changed while Home Assistant was off
            self._restored = False
            return None
        before, seen, at = self._before
        if abs(offset - before) <= _SAME:
            # The entity does not show the write (not taken, or not reported yet):
            # nothing to see. A probe stuck like this ends without a verdict.
            if self._jump and now - at >= PROBE_SAME_READING:
                self._forget()
            return None
        if self._jump:
            if abs(reading - seen) <= _SAME and now - at < PROBE_SAME_READING:
                return None
            if self._jump >= PROBE_JUMPS:
                return self._decided(IGNORED)
            self._jump += 1
            self._before = None
            return None
        self._before = None
        if self._followed:
            self._forget()
        else:
            self.count += 1
            self._last = offset  # the entity may round it to its own step
        return None

    def probe(self, offset: float, *, at_limit: bool, jump: float = PROBE_JUMP) -> float | None:
        """The offset to write for the probe instead of the correction due, or None.

        ``at_limit``: the offset can go no further, so there are no more corrections
        to wait for. ``jump``: ``PROBE_JUMP`` in the unit of the offset.
        """
        if self.verdict is not None or self.start is None:
            return None
        if self._jump:
            if self._before is not None:
                return None  # the last jump is still looked at
            return self._held if self._jump % 2 == 0 else self.start
        if not self.count or (self.count < CORRECTIONS_WITHOUT_EFFECT and not at_limit):
            return None
        return self.start if abs(offset - self.start) >= jump - _SAME else None

    def written(
        self, value: float, offset: float, reading: float, now: datetime, *, probe: bool = False
    ) -> None:
        """``value`` was written in place of ``offset``, while the device reported ``reading``."""
        if self.verdict is not None:
            return
        if self.start is None:
            self.start = offset
        if probe and not self._jump:
            self._jump = 1
            self._held = offset
        self._before = (offset, reading, now)
        self._last = value
        self._followed = self._restored = False
