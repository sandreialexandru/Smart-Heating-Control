"""The device trust model gives the same heat demand as the checks it replaced.

``_update_demand`` used to decide in place: not accepted (#104), off (#109),
heating over a degree above its own target (#111), no hvac_action (hysteresis).
The same rules now live in ``device_trust.judge``. ``old_demand`` below is the
former loop, copied as it was; on every combination of states the verdicts must
give the same demand, so nothing fixed before changes.
"""

from __future__ import annotations

import importlib
import itertools
import unittest

import tests.pure  # noqa: F401  (registers the stand-alone package)

trust = importlib.import_module("advanced_climate_pure.device_trust")

HYST = 0.3


def old_demand(devices, room_current, room_target, heat_demand):
    """The loop of _update_demand before the trust model (2.7.3rc2)."""
    demand = False
    for d in devices:
        if not d["available"]:
            continue
        action = d["action"]
        if d["not_accepted"]:
            current, target = room_current, room_target
            if current is None or target is None:
                continue
            if current <= target - HYST or (current < target + HYST and heat_demand):
                demand = True
            continue
        if action is not None:
            stale = (
                d["current"] is not None
                and d["target"] is not None
                and d["current"] > d["target"] + 1.0
            )
            if not d["off"] and not stale:
                demand = demand or action == "heating"
            continue
        current, target = d["current"], d["target"]
        if d["off"] or current is None or target is None:
            continue
        if current <= target - HYST or current < target + HYST and heat_demand:
            demand = True
    return demand


def new_demand(devices, room_current, room_target, heat_demand):
    """The same loop built from the verdicts, as in room.py."""
    demand = False
    for d in devices:
        v = trust.judge(
            available=d["available"],
            is_off=d["available"] and d["off"],
            action=d["action"] if d["available"] else None,
            current=d["current"] if d["available"] else None,
            target=d["target"] if d["available"] else None,
            not_accepted=d["not_accepted"],
        )
        if v.kind == trust.TRUSTED:
            demand = demand or v.heating
        elif v.kind == trust.FALLBACK:
            c, t = room_current, room_target
            if (
                c is not None
                and t is not None
                and (c <= t - HYST or (c < t + HYST and heat_demand))
            ):
                demand = True
        elif v.kind == trust.OWN and (
            v.current <= v.target - HYST or (v.current < v.target + HYST and heat_demand)
        ):
            demand = True
    return demand


TEMPS = [None, 6.9, 7.0, 18.0, 20.6, 20.7, 20.8, 21.0, 21.2, 21.3, 22.0, 22.1, 23.0]
DEVICE_TEMPS = [None, 7.0, 20.0, 21.0, 21.2, 22.0, 22.05, 22.1, 30.0]
ACTIONS = [None, "heating", "idle", "off", "preheating"]


def devices_of():
    for available, off, action, current, target, not_accepted in itertools.product(
        [True, False], [True, False], ACTIONS, DEVICE_TEMPS, [None, 7.0, 21.0], [True, False]
    ):
        yield {
            "available": available,
            "off": off,
            "action": action,
            "current": current,
            "target": target,
            "not_accepted": not_accepted,
        }


class EquivalenceTest(unittest.TestCase):
    def test_one_thermostat_every_combination(self) -> None:
        count = 0
        for d in devices_of():
            for room_current, room_target, heat_demand in itertools.product(
                TEMPS, [None, 7.0, 21.0], [True, False]
            ):
                args = ([d], room_current, room_target, heat_demand)
                self.assertEqual(old_demand(*args), new_demand(*args), args)
                count += 1
        self.assertEqual(count, 1080 * 13 * 3 * 2)  # every combination: 84,240

    def test_two_thermostats_in_a_room(self) -> None:
        sample = list(devices_of())[::7]
        for a, b in itertools.product(sample, repeat=2):
            for room_current, heat_demand in itertools.product(
                [None, 18.0, 21.0, 22.0], [True, False]
            ):
                args = ([a, b], room_current, 21.0, heat_demand)
                self.assertEqual(old_demand(*args), new_demand(*args), args)


class VerdictTest(unittest.TestCase):
    """The verdict of each case named in the issues, with its reason."""

    def v(self, **kw):
        base = {
            "available": True,
            "is_off": False,
            "action": "heating",
            "current": 19.0,
            "target": 21.0,
            "not_accepted": False,
        }
        return trust.judge(**{**base, **kw})

    def test_the_issues(self) -> None:
        self.assertEqual(self.v(not_accepted=True).kind, trust.FALLBACK)  # #104
        self.assertEqual(self.v(is_off=True).kind, trust.OFF)  # #109
        self.assertEqual(self.v(current=18.0, target=7.0).kind, trust.IGNORED)  # #111
        # #104 keeps first: a TRV that did not take the target and is off
        self.assertEqual(self.v(not_accepted=True, is_off=True).kind, trust.FALLBACK)

    def test_trusted_and_the_margin(self) -> None:
        v = self.v()
        self.assertEqual((v.kind, v.heating), (trust.TRUSTED, True))
        self.assertEqual(
            self.v(current=22.0, target=21.0).kind, trust.TRUSTED
        )  # a degree: believed
        self.assertEqual(self.v(current=22.1, target=21.0).kind, trust.IGNORED)
        # Idle above its target is believed: no contradiction.
        v = self.v(action="idle", current=30.0, target=7.0)
        self.assertEqual((v.kind, v.heating), (trust.TRUSTED, False))

    def test_without_hvac_action(self) -> None:
        v = self.v(action=None)
        self.assertEqual((v.kind, v.current, v.target), (trust.OWN, 19.0, 21.0))
        self.assertEqual(self.v(action=None, current=None).kind, trust.SKIP)
        self.assertEqual(self.v(action=None, is_off=True).kind, trust.OFF)
        self.assertEqual(self.v(available=False).kind, trust.SKIP)

    def test_every_verdict_has_a_reason(self) -> None:
        for d in devices_of():
            v = trust.judge(
                available=d["available"],
                is_off=d["off"],
                action=d["action"],
                current=d["current"],
                target=d["target"],
                not_accepted=d["not_accepted"],
            )
            self.assertTrue(v.reason)
