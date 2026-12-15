"""How far a thermostat's own report is believed, in one place.

A room heated by TRVs or thermostats commanded with a temperature asks for heat
by what they report (``hvac_action``). Each thermostat gets one verdict at each
evaluation, with the reason, and the room's heat demand is built from them:

- ``skip``: unavailable, it counts for nothing.
- ``fallback``: it did not take the target (#104); the room's own temperature
  and target decide, with the hysteresis.
- ``off``: it is off, it asks for nothing, whatever it reports (#109).
- ``ignored``: it says heating while its own reading is over a degree above its
  own target (#111); it contradicts itself, an old report.
- ``trusted``: what it reports is believed (heating or not).
- ``own``: it reports no ``hvac_action``; its own reading and target decide,
  with the hysteresis, like a relay.

The checks run in this order and the first that applies decides. Pure: no Home
Assistant here, the room passes the values (temperatures in °C).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

SKIP: Final = "skip"
FALLBACK: Final = "fallback"
OFF: Final = "off"
IGNORED: Final = "ignored"
TRUSTED: Final = "trusted"
OWN: Final = "own"

# A thermostat that says "heating" while its own reading is more than this above
# its own target contradicts itself: it regulates within a few tenths around the
# target, so over a degree above it is an old report, not heat asked for (#111).
# Up to a degree above is still believed (#104).
STALE_HEATING_MARGIN: Final = 1.0


@dataclass(frozen=True, slots=True)
class Verdict:
    """What the room makes of one thermostat now."""

    kind: str
    reason: str
    heating: bool = False  # trusted: what it reports
    current: float | None = None  # own: its reading (°C)
    target: float | None = None  # own: its target (°C)


def stale_heating(current: float | None, target: float | None) -> bool:
    """Its own reading is over a degree above its own target."""
    return current is not None and target is not None and current > target + STALE_HEATING_MARGIN


def judge(
    *,
    available: bool,
    is_off: bool,
    action: str | None,
    current: float | None,
    target: float | None,
    not_accepted: bool,
) -> Verdict:
    """The verdict on one thermostat (see the module docstring for the order)."""
    if not available:
        return Verdict(SKIP, "unavailable")
    if not_accepted:
        return Verdict(FALLBACK, "did not take the target")
    if action is not None:
        if is_off:
            return Verdict(OFF, "off")
        if action == "heating" and stale_heating(current, target):
            return Verdict(IGNORED, "says heating over a degree above its own target")
        return Verdict(TRUSTED, f"reports {action}", heating=action == "heating")
    if is_off:
        return Verdict(OFF, "off")
    if current is None or target is None:
        return Verdict(SKIP, "no reading or target")
    return Verdict(OWN, "no hvac_action: its own reading", current=current, target=target)
