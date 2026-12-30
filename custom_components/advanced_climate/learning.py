"""Thermal model of a room, learned for optimal start and stop (pure Python).

The room is one thermal mass that gains heat from its heating and loses heat
to the outdoors in proportion to the difference between inside and outside:

    dT/dt = (h − c · T_out) · q − k · (T − T_out) + s · S

* ``h``: how fast the room warms with the heating fully on (°C per hour), at
  0 °C outdoors;
* ``c``: the weather curve: how much more the heating gives for each degree
  colder outdoors (°C per hour per °C). A boiler with a weather curve gives
  hotter water when it is colder (c > 0); a heat pump may give less (c < 0);
  a fixed flow temperature or an electric heater gives the same (c = 0);
* ``k``: how fast it loses heat per degree warmer than outdoors (per hour);
* ``s``: how much the sun warms the room (°C per hour at a sun signal of 1);
  ``S`` is the sun signal of now (0 … 1, ``sun.py``): the sun elevation
  times the share of its light coming through the clouds;
* ``q``: how much of the heating reaches the room now (0 … 1). It follows the
  heating on / off with a delay ``τ`` (the thermal inertia): the water, the
  radiators or the floor warm up first after a start, and keep giving heat
  for a while after a stop:

      dq/dt = (u − q) / τ        (u = 1 while the heating runs, else 0)

  The delay may differ: ``τ`` while q rises (water arriving with the pump
  running), ``τ_off`` while it falls (the radiators or the floor giving their
  heat away on their own), often longer.

The numbers are learned per room, continuously, from what the room does:
every stretch of ``WINDOW_MINUTES`` minutes with heating or without it is one
equation ``rise per hour = h · q̄ − c · (q·T_out)̄ − k · (T − T_out)̄ + s · S̄``
(the bars are the means over the stretch). ``h``, ``c``, ``k`` and ``s`` are
the least squares solution of those equations; older stretches weigh less (half of their weight after
``HALF_LIFE_DAYS`` days), so the model follows a room that changes. ``τ`` is
the candidate whose model predicted the stretches best (each one is judged
before it is learned from): one of ``TAU_GRID`` (the same delay both ways) or
of ``TAU_PAIRS`` (a shorter one while warming, a longer one while cooling). A stretch far from what the model says (a
door left open, cooking) weighs less: beyond ``ROBUST_LIMIT`` times
the usual error its weight shrinks in proportion (a Huber weight).

The weather curve is learned only once the stretches with heating saw outdoor
temperatures ``CURVE_MIN_SPREAD`` apart (their standard deviation); before
that, and when it would make the heating zero or less at an outdoor
temperature between ``CURVE_CHECK`` degrees, it is 0. The small pull towards
the default pulls it towards 0 as well.

The sun gain is learned only when it is clearly seen: the stretches saw
enough sun (``SUN_MIN``) and the gain is at least ``SUN_T_MIN`` times its
standard error away from 0. Otherwise (a room without sun, a house without a
weather entity, cooking at noon taken for sun) it is 0. Chosen by simulation
(docs/learning.md, section 10).

A second set of the same candidates also follows the **walls** (the heavy parts
of the room), a slow temperature ``W`` that moves towards the room temperature
with ``WALL_TAU``:

    dT/dt = ... − g · (T − W)          dW/dt = (T − W) / WALL_TAU

The air of a heavy room warms up fast at first, then the walls take the heat.
``g`` is used only when it is clearly seen (``WALL_T_MIN`` standard errors from
0), and such a candidate only when it predicts better than those without walls.

A thermostat or TRV that regulates by itself says that it heats also when it is
almost closed, holding its target: the heating would look far too weak. In such
rooms only the heating on the way to the target is learned from (``Approach``).

Stretches with a window or door sensor open, with an unknown state of the heat
source, during the valve exercise, or with the outdoor temperature unknown in a
house that has one, are not used. Without any outdoor temperature in the house
the loss is learned as a constant (``k`` then is degrees per hour).

Until the model has seen ``LEARNED_WINDOWS`` stretches with the heating on and
as many with it off, the room uses ``DEFAULT_RATE`` (60 minutes per degree)
and no inertia, as before any learning.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import datetime

# The sun signal (0 … 1) a given number of minutes from now.
SunAhead = Callable[[float], float]


def _finite(value: float | None) -> float | None:
    """The value, or None when it is not a real number (nan / inf from a broken sensor)."""
    return value if value is not None and math.isfinite(value) else None


DATA_VERSION = 8  # saved learning of 6 and 7 is converted, of other versions discarded
# One equation per stretch of this length (minutes): long enough that a 0.1 °C
# step of the sensor is small against the change, short enough to see a cycle.
WINDOW_MINUTES = 30.0
# Two observations further apart than this (minutes): the stretch is dropped.
MAX_GAP_MINUTES = 20.0
# Inertia candidates (minutes): 0 = none, up to 12 hours (underfloor heating in
# a screed, a heavy building: a room whose best candidate was the longest one).
# The long ones close together: an underfloor heating between two of them made
# the choice change between them several times a day (docs/learning.md, section 9).
TAU_GRID: tuple[float, ...] = (
    0.0, 10.0, 20.0, 30.0, 45.0, 60.0, 90.0, 120.0, 150.0, 180.0, 210.0, 240.0,
    300.0, 360.0, 480.0, 720.0,
)  # fmt: skip
# Candidates that warm up faster than they cool down (τ, τ_off), minutes. Only
# clear differences (τ_off at least 3 × τ): pairs closer than that also matched
# a heating state reported a minute or two late, and predicted worse with it.
TAU_PAIRS: tuple[tuple[float, float], ...] = (
    (10.0, 30.0), (10.0, 60.0), (15.0, 45.0), (20.0, 60.0), (30.0, 90.0),
    (60.0, 180.0), (120.0, 360.0), (180.0, 540.0),
)  # fmt: skip
# Every candidate, (τ, τ_off).
CANDIDATES: tuple[tuple[float, float], ...] = tuple((t, t) for t in TAU_GRID) + TAU_PAIRS
# A candidate added later (fewer stretches than the others) is chosen only once
# it learned this many stretches (a week of 30-minute stretches), or as many as
# the others when they have fewer: its error is not judged on a few stretches.
CATCH_UP_WINDOWS = 7 * 24 * 2
# Weight of a stretch halves after this many days (stretches of 30 minutes).
HALF_LIFE_DAYS = 7.0
FORGET = 0.5 ** (1.0 / (HALF_LIFE_DAYS * 24 * 60 / WINDOW_MINUTES))
# Stretches with the heating on (mean q ≥ 0.5) and off (mean q ≤ 0.2) needed
# before the learned model is used: 8 of 30 minutes = 4 hours of each.
LEARNED_WINDOWS = 8
HEAT_WINDOW_Q = 0.5
IDLE_WINDOW_Q = 0.2
# Before the model is learned: 1 °C per hour (60 minutes per degree), no loss.
DEFAULT_RATE = 1.0
# Stretches with an error beyond this many times the usual one weigh less.
ROBUST_LIMIT = 2.5
ROBUST_MIN_WINDOWS = 10
# A tiny pull towards the default, so a few stretches never give wild numbers.
RIDGE = 0.01
# The weather curve needs heating stretches whose outdoor temperatures have at
# least this standard deviation (°C); with less, it cannot be told from the
# heating itself. Chosen by simulation: learning a curve that is not there costs
# less than missing one that is (docs/learning.md, section 9).
CURVE_MIN_SPREAD = 1.0
# With the curve, the heating must stay above zero between these outdoor
# temperatures (°C), the range of a heating season; otherwise no curve.
CURVE_CHECK = (-20.0, 20.0)
# The sun gain needs a weighted sum of the squared mean sun signals of the
# stretches of at least this (12 stretches with a signal of 0.3: 12 × 0.09 =
# 1.08; a clear November late morning at 45° N) and must be SUN_T_MIN
# standard errors from 0.
SUN_MIN = 1.0
SUN_T_MIN = 5.0
# The highest / lowest temperature ahead (the inertia of the heating) is
# looked for at most this far (minutes: twice the longest inertia), and ends
# once the room turned by this much (°C).
EXTREME_MINUTES = 2 * int(TAU_GRID[-1])
TURN_MARGIN = 0.05
# The walls: a slow temperature that follows the room temperature with this delay
# (minutes). Several delays (3, 6 and 12 hours) learned beside each other did not
# predict better than this one. docs/learning.md, section 11.
WALL_TAU = 720.0
# How clearly the walls must be seen: standard errors away from 0, after this many stretches.
WALL_T_MIN = 3.0
WALL_MIN_WINDOWS = 16

# Rooms whose devices regulate by themselves: heating closer than this to the
# target (°C) is not learned from, nor any after it got there, until the room is
# APPROACH_AGAIN below the target or the target rises.
APPROACH_NEAR = 0.1
APPROACH_AGAIN = 1.0

# Predictions look at most this far ahead (minutes), in steps of one minute.
MAX_MINUTES = 24 * 60

# The expected optimal start of the card is looked for in steps of this many
# minutes, then to the minute between two of them.
START_SCAN_MINUTES = 15


def _fits() -> list[_Fit]:
    """A fresh fit for every candidate."""
    return [_Fit(tau, None if off == tau else off) for tau, off in CANDIDATES]


def _q_after(
    q: float, u: float, minutes: float, tau: float, tau_off: float | None = None
) -> tuple[float, float]:
    """q after ``minutes`` with input ``u``, and its mean over that time.

    ``tau`` while q rises towards ``u``, ``tau_off`` (default: the same) while it falls.
    """
    if tau_off is not None and u < q:
        tau = tau_off
    if tau <= 0:
        return u, u
    decay = math.exp(-minutes / tau)
    end = u + (q - u) * decay
    mean = u + (q - u) * tau * (1 - decay) / minutes if minutes > 0 else q
    return end, mean


def _wall_after(wall: float, indoor: float, minutes: float) -> tuple[float, float]:
    """The wall temperature after ``minutes`` with the room at ``indoor``, and its mean."""
    end, mean = _q_after(wall, indoor, minutes, WALL_TAU)
    return end, mean


# ---------------------------------------------------------------------------
# The model
# ---------------------------------------------------------------------------
@dataclass(slots=True)
class ThermalModel:
    """A learned (or default) room model; see the module docstring."""

    h: float = DEFAULT_RATE  # °C per hour at full heating, at 0 °C outdoors
    k: float = 0.0  # per hour (or °C per hour when ``constant_loss``)
    c: float = 0.0  # weather curve: °C per hour more per °C colder outdoors
    s: float = 0.0  # sun: °C per hour at a sun signal of 1
    tau: float = 0.0  # minutes of inertia while the heat arrives
    tau_off: float | None = None  # minutes while it fades (None: the same as tau)
    constant_loss: bool = False
    learned: bool = False
    outdoor_mean: float | None = None
    g: float = 0.0  # walls: °C per hour less for each degree the room is warmer than them

    @property
    def tau_fade(self) -> float:
        """Minutes of inertia while the heat fades (τ_off, or τ when the same)."""
        return self.tau if self.tau_off is None else self.tau_off

    def _outdoor(self, outdoor: float | None) -> float | None:
        return outdoor if outdoor is not None else self.outdoor_mean

    def heating(self, outdoor: float | None) -> float:
        """°C per hour the heating adds at full heat, at ``outdoor``."""
        out = None if self.constant_loss else self._outdoor(outdoor)
        if out is None:
            return self.h
        return max(0.0, self.h - self.c * out)

    def rate(
        self,
        indoor: float,
        outdoor: float | None,
        q: float,
        sun: float = 0.0,
        wall: float | None = None,
    ) -> float:
        """Degrees per hour the room changes with ``q`` of the heating and the sun signal ``sun``.

        ``wall``: the temperature of the walls (None: as warm as the room).
        """
        gain = self.s * sun
        if wall is not None:
            gain -= self.g * (indoor - wall)
        if self.constant_loss:
            return self.h * q - self.k + gain
        out = self._outdoor(outdoor)
        loss = 0.0 if out is None else self.k * (indoor - out)
        return self.heating(outdoor) * q - loss + gain

    def loss_rate(self, indoor: float, outdoor: float | None) -> float | None:
        """Degrees per hour the room falls without heating (positive), if known."""
        if not self.learned:
            return None
        if self.constant_loss:
            return self.k
        out = self._outdoor(outdoor)
        return None if out is None else self.k * (indoor - out)

    def minutes_per_degree(self, indoor: float, outdoor: float | None) -> float | None:
        """Minutes per degree with the heating fully on, at ``indoor`` (None: it cannot rise)."""
        if self.g > 0:
            # The walls take more and more of the heat: the whole degree is worked out.
            warm = replace(self, tau=0.0, tau_off=None, s=0.0)
            return warm.minutes_to_heat(indoor, indoor + 1.0, outdoor, 1.0)
        rate = self.rate(indoor, outdoor, 1.0)
        return 60.0 / rate if rate > 0 else None

    def simulate(
        self,
        indoor: float,
        outdoor: float | None,
        q: float,
        heating: bool,
        minutes: float,
        sun: SunAhead | None = None,
        wall: float | None = None,
    ) -> float:
        """Room temperature after ``minutes`` (heating on or off all the time).

        ``sun(minute)`` is the sun signal that many minutes from the start.
        ``wall``: the temperature of the walls at the start.
        """
        u = 1.0 if heating else 0.0
        t = indoor
        wall = self._wall(wall, indoor)
        steps = max(0, math.ceil(minutes))
        step = minutes / steps if steps else 0.0
        for index in range(steps):
            q, q_mean = _q_after(q, u, step, self.tau, self.tau_off)
            signal = self._sun(sun, (index + 0.5) * step)
            t += self.rate(t, outdoor, q_mean, signal, wall) * step / 60
            if wall is not None:
                wall, _ = _wall_after(wall, t, step)
        return t

    def _wall(self, wall: float | None, indoor: float) -> float | None:
        """Where the walls start: None when the model has none."""
        if self.g <= 0:
            return None
        return indoor if wall is None else wall

    def _sun(self, sun: SunAhead | None, minute: float) -> float:
        return 0.0 if sun is None or self.s == 0 else sun(minute)

    def minutes_to_heat(
        self,
        indoor: float,
        target: float,
        outdoor: float | None,
        q: float = 0.0,
        sun: SunAhead | None = None,
        wall: float | None = None,
    ) -> float | None:
        """Minutes until the room reaches ``target`` with the heating on (None: never)."""
        if indoor >= target:
            return 0.0
        return self._minutes_until(indoor, outdoor, q, True, target, sun, wall)

    def minutes_to_fall(
        self,
        indoor: float,
        floor: float,
        outdoor: float | None,
        q: float = 0.0,
        sun: SunAhead | None = None,
        wall: float | None = None,
    ) -> float | None:
        """Minutes until the room falls to ``floor`` without heating (None: not within a day)."""
        if not self.learned:
            return None
        if indoor <= floor:
            return 0.0
        return self._minutes_until(indoor, outdoor, q, False, floor, sun, wall)

    def extreme(
        self,
        indoor: float,
        outdoor: float | None,
        q: float,
        heating: bool,
        sun: SunAhead | None = None,
        wall: float | None = None,
    ) -> float:
        """Highest temperature ahead without heating, or the lowest one with heating.

        Without heating the room still rises while the radiators or the floor
        give the heat they hold (the inertia); with heating it still falls until
        the heat arrives. The simulation stops once the room turned (by
        ``TURN_MARGIN``) or after ``EXTREME_MINUTES``.
        """
        u = 1.0 if heating else 0.0
        t = best = indoor
        wall = self._wall(wall, indoor)
        for minute in range(1, EXTREME_MINUTES + 1):
            q, q_mean = _q_after(q, u, 1.0, self.tau, self.tau_off)
            t += self.rate(t, outdoor, q_mean, self._sun(sun, minute - 0.5), wall) / 60
            if wall is not None:
                wall, _ = _wall_after(wall, t, 1.0)
            if heating:
                best = min(best, t)
                if t > best + TURN_MARGIN:
                    break
            else:
                best = max(best, t)
                if t < best - TURN_MARGIN:
                    break
        return best

    def _minutes_until(
        self,
        indoor: float,
        outdoor: float | None,
        q: float,
        heating: bool,
        limit: float,
        sun: SunAhead | None = None,
        wall: float | None = None,
    ) -> float | None:
        """Minutes until the room crosses ``limit`` (up while heating, down without)."""
        u = 1.0 if heating else 0.0
        t = indoor
        wall = self._wall(wall, indoor)
        for minute in range(1, MAX_MINUTES + 1):
            q, q_mean = _q_after(q, u, 1.0, self.tau, self.tau_off)
            previous = t
            t += self.rate(t, outdoor, q_mean, self._sun(sun, minute - 0.5), wall) / 60
            if wall is not None:
                wall, _ = _wall_after(wall, t, 1.0)
            if (t >= limit) if heating else (t <= limit):
                # Within the last minute, in proportion.
                return minute - 1 + (limit - previous) / (t - previous)
        return None


def expected_start(
    model: ThermalModel,
    indoor: float,
    q: float,
    remaining: float,
    limit: float,
    hold: Callable[[float, bool], tuple[float | None, bool]],
    outdoor: Callable[[float], float | None],
    needed: Callable[..., float],
    sun: SunAhead | None = None,
    heating: bool = False,
    wall: float | None = None,
) -> float | None:
    """Minutes from now until the optimal start is expected to begin (None: not needed).

    The room is followed minute by minute until then: it cools down, and its
    heating holds the level of now. The start begins at the first moment when
    heating up takes as long as the time left (at most ``limit``): the rule the
    room starts by. For the card only; the start itself is worked out from the
    temperature of the moment.

    ``remaining``: minutes until the change. ``hold(t, heating)``: how the heating
    holds the level of now: the temperature a device that regulates by itself keeps
    (None: above it, or a device that only switches), and whether it heats.
    ``outdoor(minute)`` and ``sun(minute)``: expected that many minutes from now.
    ``needed(minute, t, q)``: minutes to heat up from ``t`` and ``q`` at that minute
    (a model with walls also gives it their temperature).
    ``heating``: whether it heats now. ``wall``: the temperature of the walls now.
    """
    step = max(1.0, remaining / MAX_MINUTES)
    earliest = max(0.0, remaining - limit)
    t, minute = indoor, 0.0
    wall = model._wall(wall, indoor)
    path: list[tuple[float, ...]] = []
    while True:
        if minute >= earliest - 1e-6:
            path.append((minute, t, q) if wall is None else (minute, t, q, wall))
        length = min(step, remaining - minute)
        if minute < earliest:
            length = min(length, earliest - minute)  # its first moment exactly
        if length <= 1e-6:
            break
        out = outdoor(minute)
        held, heating = hold(t, heating)
        signal = 0.0 if sun is None or model.s == 0 else sun(minute + length / 2)
        after_q, mean = _q_after(q, 1.0 if heating else 0.0, length, model.tau, model.tau_off)
        after = t + model.rate(t, out, mean, signal, wall) * length / 60
        if held is not None and after >= held:
            # Kept there by a device that regulates by itself: just the heat the room loses.
            full = model.rate(held, out, 1.0, signal, wall)
            idle = model.rate(held, out, 0.0, signal, wall)
            share = -idle / (full - idle) if full > idle else 0.0
            # (above it the sun or a warm day may still take the room.)
            after = held + max(0.0, idle) * length / 60
            after_q = min(1.0, max(0.0, share))
        t, q = after, after_q
        if wall is not None:
            wall, _ = _wall_after(wall, t, length)
        minute += length

    def due(index: int) -> bool:
        left = remaining - path[index][0]
        return left > 0 and needed(*path[index]) >= left

    # The first moment it is due: looked for in steps, then between two of them.
    stride = max(1, round(START_SCAN_MINUTES / step))
    previous = -1
    for index in [*range(0, len(path) - 1, stride), len(path) - 2]:
        if index < 0 or index <= previous or not due(index):
            previous = max(previous, index)
            continue
        low, high = previous, index
        while high - low > 1:
            middle = (low + high) // 2
            low, high = (low, middle) if due(middle) else (middle, high)
        return path[high][0]
    return None


# ---------------------------------------------------------------------------
# Learning
# ---------------------------------------------------------------------------
def _solve(m: list[list[float]], v: list[float]) -> list[float] | None:
    """Solve a small linear system (Gaussian elimination); None when singular."""
    n = len(v)
    a = [row[:] + [v[i]] for i, row in enumerate(m)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(a[r][col]))
        if abs(a[pivot][col]) < 1e-12:
            return None
        a[col], a[pivot] = a[pivot], a[col]
        for r in range(n):
            if r != col:
                f = a[r][col] / a[col][col]
                for j in range(col, n + 1):
                    a[r][j] -= f * a[col][j]
    return [a[i][n] / a[i][i] for i in range(n)]


# Order of the five unknowns: h (heating), k (loss), c (weather curve), s (sun), g (walls).
_PRIOR = (DEFAULT_RATE, 0.0, 0.0, 0.0, 0.0)
_N = 5


# Fields of a saved candidate, by data version (see _Fit._FIELDS).
_SAVED_FIELDS = {6: 14, 7: 19, 8: 20}


@dataclass(slots=True)
class _Fit:
    """Weighted least squares of one inertia candidate."""

    tau: float
    tau_off: float | None = None  # None: the same as tau
    q: float = 0.0
    # Normal equations of x = (q̄, −(T − T_out)̄, −(q·T_out)̄, S̄), upper triangle.
    a11: float = 0.0
    a12: float = 0.0
    a13: float = 0.0
    a22: float = 0.0
    a23: float = 0.0
    a33: float = 0.0
    b1: float = 0.0
    b2: float = 0.0
    b3: float = 0.0
    error: float = 0.0  # weighted sum of squared prediction errors
    weight: float = 0.0
    usual: float = 0.0  # weighted mean absolute prediction error
    a14: float = 0.0
    a24: float = 0.0
    a34: float = 0.0
    a44: float = 0.0
    b4: float = 0.0
    windows: int = 0
    # Window being collected: integrals of q and of q · T_out over it.
    q_area: float = 0.0
    q_out_area: float = 0.0
    # A candidate with walls: x5 = −(T − W)̄ beside the others.
    walls: bool = False
    a15: float = 0.0
    a25: float = 0.0
    a35: float = 0.0
    a45: float = 0.0
    a55: float = 0.0
    b5: float = 0.0
    # The solution of the sums as they are now (worked out once per stretch).
    _solved: tuple[float, ...] | None = None
    _solved_for: tuple[float, ...] | None = None

    def spread(self) -> float:
        """Standard deviation of the outdoor temperature of the heating (°C)."""
        if self.a11 <= 0:
            return 0.0
        # x3 / x1 is −T_out of a stretch: weighted by q², its mean and variance.
        variance = self.a33 / self.a11 - (self.a13 / self.a11) ** 2
        return math.sqrt(max(0.0, variance))

    def _matrix(self) -> tuple[list[list[float]], list[float]]:
        matrix = [
            [self.a11, self.a12, self.a13, self.a14, self.a15],
            [self.a12, self.a22, self.a23, self.a24, self.a25],
            [self.a13, self.a23, self.a33, self.a34, self.a35],
            [self.a14, self.a24, self.a34, self.a44, self.a45],
            [self.a15, self.a25, self.a35, self.a45, self.a55],
        ]
        return matrix, [self.b1, self.b2, self.b3, self.b4, self.b5]

    def solve(self) -> tuple[float, float, float, float] | None:
        """(h, k, c, s) with a small pull towards the default; None when impossible."""
        solved = self.solution()
        return None if solved is None else (solved[0], solved[1], solved[2], solved[3])

    def solution(self) -> tuple[float, ...] | None:
        """(h, k, c, s, g), as :meth:`solve`; kept until the sums change."""
        matrix, rhs = self._matrix()
        sums = (*(v for row in matrix for v in row), *rhs, self.error, self.weight)
        if self._solved_for != sums:
            self._solved, self._solved_for = self._solution(), sums
        return self._solved

    def _solution(self) -> tuple[float, ...] | None:
        matrix, rhs = self._matrix()
        use = [0, 1]
        if self.spread() >= CURVE_MIN_SPREAD:
            use.append(2)
        if self.a44 >= SUN_MIN:
            use.append(3)
        if self.walls and self.windows >= WALL_MIN_WINDOWS:
            use.append(4)
        for _ in range(_N + 1):
            solved = self._solve_for(matrix, rhs, use)
            if solved is None:
                return None
            h, k, c, sun, wall = solved
            if 4 in use and not self._seen(matrix, use, 4, wall, WALL_T_MIN):
                # The walls do not (clearly) take heat.
                use.remove(4)
                continue
            if k < 0 and 1 in use:
                # Without a loss the room would never cool: fit without it.
                use.remove(1)
                continue
            if 2 in use and any(h - c * t <= 0 for t in CURVE_CHECK):
                # The curve would leave no heating at some outdoor temperature.
                use.remove(2)
                continue
            if 3 in use and not self._sun_seen(matrix, use, sun):
                # The sun does not (clearly) warm the room.
                use.remove(3)
                continue
            break
        if h <= 0 or not all(math.isfinite(v) for v in (h, k, c, sun, wall)):
            return None
        return h, max(0.0, k), c, sun, wall

    def _sun_seen(self, matrix: list[list[float]], use: list[int], sun: float) -> bool:
        """The sun gain is positive and SUN_T_MIN standard errors from 0."""
        return self._seen(matrix, use, 3, sun, SUN_T_MIN)

    def _seen(
        self, matrix: list[list[float]], use: list[int], index: int, value: float, t_min: float
    ) -> bool:
        """The unknown ``index`` is positive and ``t_min`` standard errors from 0.

        Its variance is the usual squared prediction error times its element of
        the inverse of the normal equations (of least squares).
        """
        if value <= 0 or self.weight <= 0:
            return False
        m = [[matrix[i][j] + (RIDGE if i == j else 0.0) for j in use] for i in use]
        unit = [1.0 if i == index else 0.0 for i in use]
        column = _solve(m, unit)
        if column is None:
            return False
        variance = self.error / self.weight * column[use.index(index)]
        return variance > 0 and value >= t_min * math.sqrt(variance)

    @staticmethod
    def _solve_for(
        matrix: list[list[float]], rhs: list[float], use: list[int]
    ) -> tuple[float, float, float, float, float] | None:
        """Least squares for the unknowns in ``use``; the others are 0."""
        m = [[matrix[i][j] + (RIDGE if i == j else 0.0) for j in use] for i in use]
        v = [rhs[i] + RIDGE * _PRIOR[i] for i in use]
        solved = _solve(m, v)
        if solved is None:
            return None
        values = [0.0] * _N
        for i, value in zip(use, solved, strict=True):
            values[i] = value
        return values[0], values[1], values[2], values[3], values[4]

    def predict(
        self, x1: float, x2: float, x3: float, x4: float = 0.0, x5: float = 0.0
    ) -> float | None:
        solved = self.solution()
        if solved is None:
            return None
        h, k, c, sun, wall = solved
        return h * x1 + k * x2 + c * x3 + sun * x4 + wall * x5

    def add(
        self, x1: float, x2: float, x3: float, y: float, x4: float = 0.0, x5: float = 0.0
    ) -> None:
        """Learn one stretch (judged first by the model so far)."""
        predicted = self.predict(x1, x2, x3, x4, x5) if self.windows >= 1 else None
        residual = y - (predicted if predicted is not None else DEFAULT_RATE * x1)
        weight = 1.0
        if self.windows >= ROBUST_MIN_WINDOWS and self.usual > 0:
            limit = ROBUST_LIMIT * self.usual
            if abs(residual) > limit:
                weight = limit / abs(residual)
        f = FORGET
        self.a11 = f * self.a11 + weight * x1 * x1
        self.a12 = f * self.a12 + weight * x1 * x2
        self.a13 = f * self.a13 + weight * x1 * x3
        self.a14 = f * self.a14 + weight * x1 * x4
        self.a22 = f * self.a22 + weight * x2 * x2
        self.a23 = f * self.a23 + weight * x2 * x3
        self.a24 = f * self.a24 + weight * x2 * x4
        self.a33 = f * self.a33 + weight * x3 * x3
        self.a34 = f * self.a34 + weight * x3 * x4
        self.a44 = f * self.a44 + weight * x4 * x4
        self.b1 = f * self.b1 + weight * x1 * y
        self.b2 = f * self.b2 + weight * x2 * y
        self.b3 = f * self.b3 + weight * x3 * y
        self.b4 = f * self.b4 + weight * x4 * y
        if self.walls:
            self.a15 = f * self.a15 + weight * x1 * x5
            self.a25 = f * self.a25 + weight * x2 * x5
            self.a35 = f * self.a35 + weight * x3 * x5
            self.a45 = f * self.a45 + weight * x4 * x5
            self.a55 = f * self.a55 + weight * x5 * x5
            self.b5 = f * self.b5 + weight * x5 * y
        self.error = f * self.error + weight * residual * residual
        self.usual = (
            abs(residual)
            if self.windows == 0
            else (f * self.weight * self.usual + weight * abs(residual))
            / (f * self.weight + weight)
        )
        self.weight = f * self.weight + weight
        self.windows += 1

    @property
    def pair(self) -> tuple[float, float]:
        """(τ, τ_off) of the candidate."""
        return (self.tau, self.tau if self.tau_off is None else self.tau_off)

    # Saved in this order: the first 14 are the ones of data version 6, the
    # first 19 of version 7 (both without tau_off: the same delay both ways).
    _FIELDS = (
        "tau", "q", "a11", "a12", "a13", "a22", "a23", "a33",
        "b1", "b2", "b3", "error", "weight", "usual",
        "a14", "a24", "a34", "a44", "b4", "tau_off",
    )  # fmt: skip

    def as_list(self) -> list[float]:
        values = [
            self.pair[1] if name == "tau_off" else getattr(self, name) for name in self._FIELDS
        ]
        return [float(v) for v in values] + [float(self.windows)]

    @classmethod
    def from_list(cls, item: list, version: int = DATA_VERSION) -> _Fit:
        values = [float(v) for v in item]
        count = _SAVED_FIELDS[version]
        if len(values) != count + 1 or not all(math.isfinite(v) for v in values):
            raise ValueError("bad fit")
        fit = cls(tau=values[0])
        # Data version 6 had no sun: its sums stay 0.
        for name, value in zip(cls._FIELDS[:count], values[:count], strict=True):
            setattr(fit, name, value)
        if fit.tau_off == fit.tau:
            fit.tau_off = None
        fit.windows = int(values[-1])
        return fit

    # The sums of the walls, saved after the others of a candidate with walls.
    _WALL_FIELDS = ("a15", "a25", "a35", "a45", "a55", "b5")

    def wall_list(self) -> list[float]:
        """A candidate with walls, saved apart from the others (rounded: 24 more per room)."""
        values = self.as_list() + [getattr(self, name) for name in self._WALL_FIELDS]
        return [float(f"{v:.10g}") for v in values]

    @classmethod
    def from_wall_list(cls, item: list) -> _Fit:
        count = len(cls._WALL_FIELDS)
        fit = cls.from_list(item[:-count])
        values = [float(v) for v in item[-count:]]
        if not all(math.isfinite(v) for v in values):
            raise ValueError("bad fit")
        for name, value in zip(cls._WALL_FIELDS, values, strict=True):
            setattr(fit, name, value)
        fit.walls = True
        return fit


def _saved_q_time(data: dict) -> tuple[datetime | None, float]:
    """When the saved q was worked out and the heating then; (None, 0) when not saved."""
    try:
        at = datetime.fromisoformat(data["q_at"])
        heating = float(data["q_input"])
    except (KeyError, TypeError, ValueError):
        return None, 0.0
    if at.tzinfo is None or heating not in (0.0, 1.0):
        return None, 0.0
    return at, heating


def _wall_fits() -> list[_Fit]:
    """The candidates with walls, in the order of the ones without."""
    fits = _fits()
    for fit in fits:
        fit.walls = True
    return fits


@dataclass(slots=True)
class Approach:
    """Which heating of a device that regulates by itself says how fast the room warms.

    Such a device reports heating also while it is almost closed. Only the way
    to the target counts: not within ``APPROACH_NEAR`` of it, nor after it got
    there, until the room is ``APPROACH_AGAIN`` below or the target rises.
    """

    arrived: bool = False
    target: float | None = None

    def holding(self, heating: bool, current: float | None, target: float | None) -> bool:
        """The heating of now only holds the target."""
        if target is None or current is None:
            self.arrived, self.target = False, None
            return False
        if self.target is not None and target > self.target + 0.01:
            self.arrived = False
        self.target = target
        if current >= target - APPROACH_NEAR - 1e-6:
            self.arrived = True
        elif current < target - APPROACH_AGAIN:
            self.arrived = False
        return heating and self.arrived


@dataclass(slots=True)
class ThermalLearner:
    """Learn the thermal model of a room (see the module docstring)."""

    constant_loss: bool = False
    fits: list[_Fit] = field(default_factory=lambda: _fits())
    heat_windows: float = 0.0  # forgotten like the stretches
    idle_windows: float = 0.0
    outdoor_sum: float = 0.0  # weighted, for the mean outdoor temperature
    outdoor_weight: float = 0.0
    # Last observation and the stretch being collected.
    _last: tuple[datetime, float, float | None, float, float] | None = None
    _start: datetime | None = None
    _start_temp: float = 0.0
    _area_loss: float = 0.0  # integral of (T − T_out), or of 1 with a constant loss
    _area_sun: float = 0.0  # integral of the sun signal
    _minutes: float = 0.0
    _disturbed: bool = False
    _model: ThermalModel | None = None
    # When the q of the candidates was worked out last, and the heating since then
    # (1 on, 0 off): after a pause q follows it over the time that passed.
    _q_at: datetime | None = None
    _q_input: float = 0.0
    # The candidates with walls (their q is the one of the candidate without), the
    # temperature of the walls, and the room temperature it was worked out with last.
    wall_fits: list[_Fit] = field(default_factory=lambda: _wall_fits())
    _wall_temp: float | None = None
    _wall_seen: tuple[datetime, float] | None = None
    _area_wall: float = 0.0

    # ------------------------------------------------------------------ model
    @property
    def learned(self) -> bool:
        """Enough stretches with and without heating."""
        return self.heat_windows >= LEARNED_WINDOWS and self.idle_windows >= LEARNED_WINDOWS

    def stay_learned(self) -> None:
        """Keep a learned model in use while the room heats only a little.

        Weeks at one target (devices that regulate by themselves), a mild spell or
        heating in short runs add few stretches with heating, and their count fades
        away. What was learned is still there, and better than the default.
        """
        if self.fits[0].windows and not self.learned:
            self.heat_windows = max(self.heat_windows, float(LEARNED_WINDOWS))
            self.idle_windows = max(self.idle_windows, float(LEARNED_WINDOWS))
            self._model = None

    def _best(self) -> tuple[_Fit, tuple[float, ...]] | None:
        best = None
        enough = min(CATCH_UP_WINDOWS, max((fit.windows for fit in self.fits), default=0))
        for fit in (*self.fits, *self.wall_fits):
            if fit.windows < enough or fit.weight <= 0:
                continue
            solved = fit.solution()
            if solved is None or (fit.walls and solved[4] <= 0):
                continue
            score = fit.error / fit.weight
            if best is None or score < best[0]:
                best = (score, fit, solved)
        return None if best is None else (best[1], best[2])

    @property
    def model(self) -> ThermalModel:
        """The learned model, or the default one until it is learned."""
        if self._model is None:
            mean = self.outdoor_sum / self.outdoor_weight if self.outdoor_weight > 0 else None
            best = self._best() if self.learned else None
            if best is None:
                self._model = ThermalModel(constant_loss=self.constant_loss, outdoor_mean=mean)
            else:
                fit, (h, k, c, sun, wall) = best
                self._model = ThermalModel(
                    h=round(h, 4),
                    k=round(k, 5),
                    c=round(c, 5),
                    s=round(sun, 4),
                    tau=fit.tau,
                    tau_off=fit.tau_off,
                    constant_loss=self.constant_loss,
                    learned=True,
                    outdoor_mean=mean,
                    g=round(wall, 5),
                )
        return self._model

    @property
    def q(self) -> float:
        """How much of the heating reaches the room now (of the model in use)."""
        model = self.model
        for fit in self.fits:
            if fit.pair == (model.tau, model.tau_fade):
                return fit.q
        return 0.0

    @property
    def wall(self) -> float | None:
        """The temperature of the walls now (None: the model in use has none)."""
        return self._wall_temp if self.model.g > 0 else None

    @property
    def error(self) -> float | None:
        """Usual prediction error of the model in use (°C per hour), once learned."""
        best = self._best() if self.learned else None
        if best is None or best[0].weight <= 0:
            return None
        return math.sqrt(best[0].error / best[0].weight)

    # -------------------------------------------------------------- learning
    def observe(
        self,
        now: datetime,
        heating: bool,
        current: float | None,
        outdoor: float | None,
        disturbed: bool = False,
        outdoor_configured: bool = True,
        sun: float | None = 0.0,
    ) -> bool:
        """Feed an observation. Returns True when a stretch was learned.

        ``sun`` is the sun signal of now (0 without a weather entity; None in
        daylight with the clouds unknown: the stretch is not used).
        """
        current, outdoor = _finite(current), _finite(outdoor)
        sun_now = _finite(sun)
        if sun_now is None:
            disturbed = True
        sun_now = max(0.0, sun_now or 0.0)
        if self.constant_loss == outdoor_configured:
            # The house got (or lost) its outdoor temperature: learn anew.
            self.reset(constant_loss=not outdoor_configured)
        u = 1.0 if heating else 0.0
        last = self._last
        if current is None:
            self.follow(now, heating)
            return False
        if last is None:
            # The first one after a pause (off, summer, a restart, no temperature).
            self._advance_q(now, u)
            self._advance_wall(now, current)
            self._last = (now, current, outdoor, u, sun_now)
            self._begin(now, current)
            return False
        then, t0, o0, u0, s0 = last
        minutes = (now - then).total_seconds() / 60
        if minutes <= 0:
            self._last = (then, t0, o0, u, s0)
            return False
        # The heating reaches the room with its inertia, also across a gap.
        out_mid = None if o0 is None or outdoor is None else (o0 + outdoor) / 2
        for fit in self.fits:
            fit.q, mean = _q_after(fit.q, u0, minutes, fit.tau, fit.tau_off)
            fit.q_area += mean * minutes
            if out_mid is not None and not self.constant_loss:
                fit.q_out_area += mean * out_mid * minutes
            if fit.pair == (0.0, 0.0):
                # Without inertia, the heating reaches the room as it starts.
                fit.q = u
        self._last = (now, current, outdoor, u, sun_now)
        self._q_at, self._q_input = now, u
        self._area_wall += self._advance_wall(now, current)
        if minutes > MAX_GAP_MINUTES:
            self._begin(now, current)
            return False
        if disturbed:
            self._disturbed = True
        if self.constant_loss:
            self._area_loss += minutes
        elif o0 is None or outdoor is None:
            self._disturbed = True
        else:
            self._area_loss += minutes * ((t0 - o0) + (current - outdoor)) / 2
            # Forgotten by the time that passed (FORGET is per stretch), not per
            # observation: the half-life stays HALF_LIFE_DAYS however often it is fed.
            forget = FORGET ** (minutes / WINDOW_MINUTES)
            self.outdoor_sum = forget * self.outdoor_sum + (o0 + outdoor) / 2 * minutes / 60
            self.outdoor_weight = forget * self.outdoor_weight + minutes / 60
        self._area_sun += minutes * (s0 + sun_now) / 2
        self._minutes += minutes
        if self._minutes < WINDOW_MINUTES:
            return False
        learned = False
        if not self._disturbed:
            hours = self._minutes / 60
            y = (current - self._start_temp) / hours
            x2 = -self._area_loss / self._minutes
            x4 = self._area_sun / self._minutes
            q_mean = 0.0
            for fit in self.fits:
                x1 = fit.q_area / self._minutes
                x3 = -fit.q_out_area / self._minutes
                fit.add(x1, x2, x3, y, x4)
                if fit.pair == (0.0, 0.0):
                    q_mean = x1
            if not self.constant_loss:
                x5 = -self._area_wall / self._minutes
                for fit, base in zip(self.wall_fits, self.fits, strict=True):
                    x1 = base.q_area / self._minutes
                    x3 = -base.q_out_area / self._minutes
                    fit.add(x1, x2, x3, y, x4, x5)
            f = FORGET
            self.heat_windows = f * self.heat_windows + (1.0 if q_mean >= HEAT_WINDOW_Q else 0.0)
            self.idle_windows = f * self.idle_windows + (1.0 if q_mean <= IDLE_WINDOW_Q else 0.0)
            self._model = None
            learned = True
        self._begin(now, current)
        return learned

    def _begin(self, now: datetime, current: float) -> None:
        self._start = now
        self._start_temp = current
        self._area_loss = 0.0
        self._area_sun = 0.0
        self._area_wall = 0.0
        self._minutes = 0.0
        self._disturbed = False
        for fit in self.fits:
            fit.q_area = 0.0
            fit.q_out_area = 0.0

    def _drop(self) -> None:
        self._start = None
        self._minutes = 0.0
        self._area_loss = 0.0
        self._area_sun = 0.0
        self._area_wall = 0.0
        self._disturbed = False
        for fit in self.fits:
            fit.q_area = 0.0
            fit.q_out_area = 0.0

    def _advance_q(self, now: datetime, u: float) -> None:
        """Bring q to ``now``, with the heating as it was since the last time; ``u`` from now on."""
        if self._q_at is not None:
            minutes = (now - self._q_at).total_seconds() / 60
            if minutes > 0:
                for fit in self.fits:
                    fit.q, _ = _q_after(fit.q, self._q_input, minutes, fit.tau, fit.tau_off)
        for fit in self.fits:
            if fit.pair == (0.0, 0.0):
                fit.q = u
        self._q_at, self._q_input = now, u

    def _advance_wall(self, now: datetime, current: float) -> float:
        """Bring the walls to ``now`` (the room at ``current``); the integral of (T − W) since."""
        area = 0.0
        if self._wall_temp is None or self._wall_seen is None:
            self._wall_temp = current
        else:
            then, before = self._wall_seen
            minutes = (now - then).total_seconds() / 60
            if minutes > 0:
                middle = (before + current) / 2
                self._wall_temp, mean = _wall_after(self._wall_temp, middle, minutes)
                area = (middle - mean) * minutes
        self._wall_seen = (now, current)
        return area

    def follow(self, now: datetime, heating: bool, current: float | None = None) -> None:
        """Learn nothing, but keep following how warm the radiators (or the floor) are.

        For the time that is not learned from (mode Off or Summer, outside the
        heating season, no room temperature): they cool down then as well, or
        warm up when the frost protection heats. The walls follow the room
        temperature ``current``, once it is known again also over the time it was not.
        """
        if self._last is not None:
            self._drop()
            self._last = None
        self._advance_q(now, 1.0 if heating else 0.0)
        if (current := _finite(current)) is not None:
            self._advance_wall(now, current)

    def cancel(self) -> None:
        """Drop the stretch being collected (e.g. outside the heating season)."""
        self._drop()
        self._last = None

    def reset(self, constant_loss: bool | None = None) -> None:
        """Forget everything learned."""
        if constant_loss is not None:
            self.constant_loss = constant_loss
        self.fits = _fits()
        self.wall_fits = _wall_fits()
        self.heat_windows = self.idle_windows = 0.0
        self.outdoor_sum = self.outdoor_weight = 0.0
        self._model = None
        self.cancel()

    # ----------------------------------------------------------- persistence
    def as_dict(self) -> dict:
        """Serialize (the stretch being collected is not kept)."""
        return {
            "version": DATA_VERSION,
            "constant_loss": self.constant_loss,
            "fits": [fit.as_list() for fit in self.fits],
            "heat_windows": self.heat_windows,
            "idle_windows": self.idle_windows,
            "outdoor": [self.outdoor_sum, self.outdoor_weight],
            # Not in the older data: read apart, so what was learned stays valid.
            "q_at": None if self._q_at is None else self._q_at.isoformat(),
            "q_input": self._q_input,
            "walls": self._walls_as_dict(),
        }

    def _walls_as_dict(self) -> dict | None:
        if self._wall_temp is None or self._wall_seen is None:
            return None
        return {
            "temperature": self._wall_temp,
            "at": self._wall_seen[0].isoformat(),
            "room": self._wall_seen[1],
            "fits": [fit.wall_list() for fit in self.wall_fits],
        }

    def _load_walls(self, data: object) -> None:
        """The walls, saved apart: when they are missing or broken, only they start anew."""
        try:
            temp, room = float(data["temperature"]), float(data["room"])  # type: ignore[index]
            at = datetime.fromisoformat(data["at"])  # type: ignore[index]
            saved: dict[tuple[float, float], _Fit] = {}
            for item in data["fits"]:  # type: ignore[index]
                fit = _Fit.from_wall_list(item)
                saved.setdefault(fit.pair, fit)
        except (KeyError, TypeError, ValueError):
            return
        if at.tzinfo is None or not (math.isfinite(temp) and math.isfinite(room)):
            return
        self.wall_fits = [saved.get(fit.pair, fit) for fit in self.wall_fits]
        self._wall_temp, self._wall_seen = temp, (at, room)

    @classmethod
    def from_dict(cls, data: dict | None) -> ThermalLearner:
        """Restore (learning of other versions is discarded: it is learned again).

        Versions 6 (before the sun: its sun sums start at 0) and 7 (before
        τ_off) are kept. Each saved candidate is matched by its (τ, τ_off):
        candidates added since start now, ones no longer used are dropped.
        """
        obj = cls()
        if not isinstance(data, dict) or data.get("version") not in _SAVED_FIELDS:
            return obj
        version = int(data["version"])
        try:
            saved: dict[tuple[float, float], _Fit] = {}
            for item in data.get("fits") or []:
                fit = _Fit.from_list(item, version)
                saved.setdefault(fit.pair, fit)
            fits = [saved.get(fit.pair, fit) for fit in _fits()]
            heat = float(data.get("heat_windows", 0.0))
            idle = float(data.get("idle_windows", 0.0))
            outdoor_sum, outdoor_weight = (float(v) for v in data.get("outdoor") or [0, 0])
        except (TypeError, ValueError):
            return obj
        if not all(math.isfinite(v) for v in (heat, idle, outdoor_sum, outdoor_weight)):
            return obj
        obj.constant_loss = bool(data.get("constant_loss", False))
        obj.fits = fits
        obj.heat_windows, obj.idle_windows = heat, idle
        obj.outdoor_sum, obj.outdoor_weight = outdoor_sum, outdoor_weight
        obj._q_at, obj._q_input = _saved_q_time(data)
        obj._load_walls(data.get("walls"))
        return obj
