"""Raise when occupied (#105): the engine rule.

A room set to *Raise when occupied* takes the chosen level while someone is in
it, over a colder plain schedule. Everything above the schedule still wins, the
rule never lowers a room, and a room without it decides exactly as before.
"""

from __future__ import annotations

import random
import unittest
from dataclasses import replace
from datetime import UTC, datetime

from tests.pure import const, engine
from tests.test_engine import LEVELS, inputs

# The case of #105: home 22 is the level when someone is in, sleep 19 at night.
CASE = {**LEVELS, "home": 22.0, "sleep": 19.0, "eco": 21.0}


def raised(**kwargs) -> engine.RoomInputs:
    """A room in sleep at night, occupied, raised to home."""
    base = {
        "schedule_preset": "sleep",
        "level_temp": CASE.get,
        "room_occupied": True,
        "occupied_level": "home",
    }
    return inputs(**{**base, **kwargs})


class RaiseRuleTest(unittest.TestCase):
    def test_occupied_at_night_goes_to_the_chosen_level(self) -> None:
        d = engine.decide(raised())
        self.assertEqual(d.rule, const.RULE_OCCUPIED)
        self.assertEqual((d.target.kind, d.target.preset), ("preset", "home"))
        self.assertEqual(d.key, "occupied")
        self.assertEqual(d.params, {"preset": "home", "schedule": "sleep"})
        self.assertEqual(d.description, "Room occupied: home (schedule: sleep)")

    def test_empty_or_not_raised_follows_the_schedule(self) -> None:
        for kwargs in ({"room_occupied": False}, {"occupied_level": None}):
            d = engine.decide(raised(**kwargs))
            self.assertEqual((d.rule, d.target.preset), (const.RULE_SCHEDULE, "sleep"))

    def test_never_lowers_a_room(self) -> None:
        """The schedule as warm or warmer than the chosen level: it stays."""
        for preset in ("home", "comfort"):
            d = engine.decide(raised(schedule_preset=preset))
            self.assertEqual((d.rule, d.target.preset), (const.RULE_SCHEDULE, preset))
        # The same level by another name with the same temperature: not warmer.
        d = engine.decide(
            raised(level_temp={**CASE, "activity": 19.0}.get, occupied_level="activity")
        )
        self.assertEqual(d.rule, const.RULE_SCHEDULE)

    def test_day_with_eco_in_the_schedule(self) -> None:
        """The day of #105: eco 21 when empty, home 22 when someone is in."""
        d = engine.decide(raised(schedule_preset="eco"))
        self.assertEqual((d.rule, d.target.preset), (const.RULE_OCCUPIED, "home"))
        d = engine.decide(raised(schedule_preset="eco", room_occupied=False))
        self.assertEqual((d.rule, d.target.preset), (const.RULE_SCHEDULE, "eco"))

    def test_over_the_optimal_start_and_stop(self) -> None:
        """#105: someone in the room wins over lowering early to sleep (23:42 in the
        report), and over heating early for a level colder than the chosen one."""
        d = engine.decide(raised(schedule_rule=const.RULE_OPTIMAL_STOP))
        self.assertEqual((d.rule, d.target.preset), (const.RULE_OCCUPIED, "home"))
        self.assertEqual(d.params, {"preset": "home", "schedule": "sleep"})
        d = engine.decide(raised(schedule_rule=const.RULE_OPTIMAL_START, schedule_preset="eco"))
        self.assertEqual((d.rule, d.target.preset), (const.RULE_OCCUPIED, "home"))

    def test_a_warmer_next_level_keeps_the_optimal_rule(self) -> None:
        """Heating early for comfort, warmer than the chosen level: it stays."""
        for rule in (const.RULE_OPTIMAL_START, const.RULE_OPTIMAL_STOP):
            d = engine.decide(raised(schedule_rule=rule, schedule_preset="comfort"))
            self.assertEqual((d.rule, d.target.preset), (rule, "comfort"))
        # Empty: the optimal rules as before.
        for rule in (const.RULE_OPTIMAL_START, const.RULE_OPTIMAL_STOP):
            d = engine.decide(raised(schedule_rule=rule, room_occupied=False))
            self.assertEqual(d.rule, rule)

    def test_higher_rules_win(self) -> None:
        cases = {
            const.RULE_PAUSE: {"paused": True},
            const.RULE_MODE_OFF: {"mode": const.MODE_OFF},
            const.RULE_SUMMER: {"mode": const.MODE_SUMMER},
            const.RULE_OUT_OF_SEASON: {"season_active": False},
            const.RULE_WINDOW: {"window_open": True},
            const.RULE_OTHER_HEAT: {"other_heat": "climate.ac"},
            const.RULE_OVERRIDE: {"override_active": True},
            const.RULE_VACATION: {"vacation_active": True},
            const.RULE_HOUSE_AWAY: {"mode": const.MODE_AWAY},
            const.RULE_FAR: {"presence": const.PRESENCE_FAR},
            const.RULE_NEARBY: {"presence": const.PRESENCE_NEARBY},
            const.RULE_ROOM_USERS: {"room_users": const.PRESENCE_FAR},
            const.RULE_SENSOR_FALLBACK: {"sensor_failed": True},
            const.RULE_VALVE_EXERCISE: {"valve_exercise": True},
        }
        for rule, kwargs in cases.items():
            with self.subTest(rule=rule):
                self.assertEqual(engine.decide(raised(**kwargs)).rule, rule)

    def test_a_day_without_a_profile_stays_on_frost_protection(self) -> None:
        d = engine.decide(raised(schedule_preset=const.PRESET_FROST))
        self.assertEqual(d.key, "no_profile")
        d = engine.decide(raised(schedule_preset=None))
        self.assertEqual(d.key, "no_schedule")

    def test_warm_outside_stops_it_too(self) -> None:
        d = engine.decide(raised(cutoff_active=True))
        self.assertEqual(d.rule, const.RULE_CUTOFF)
        self.assertEqual(d.params["preset"], "home")

    def test_the_adjustments_apply_to_the_raised_level(self) -> None:
        d = engine.decide(raised(offsets=[("price", -0.5)]))
        self.assertEqual(d.rule, const.RULE_OCCUPIED)
        self.assertEqual((d.target.kind, d.target.temperature), ("temperature", 21.5))
        # The raised level above the maximum of the house is sent as the maximum.
        d = engine.decide(raised(max_temp=21.0))
        self.assertEqual((d.rule, d.target.temperature), (const.RULE_MAX, 21.0))

    def test_on_the_way_home_and_guests(self) -> None:
        """Someone in the room while the house counts as arriving: raised too."""
        d = engine.decide(raised(presence=const.PRESENCE_FAR, arriving=True))
        self.assertEqual(d.rule, const.RULE_OCCUPIED)

    def test_unknown_temperatures_go_by_name(self) -> None:
        """Without the temperatures of the levels: warmer by name, never over away."""
        d = engine.decide(raised(level_temp=lambda p: None))
        self.assertEqual(d.rule, const.RULE_OCCUPIED)
        d = engine.decide(raised(level_temp=lambda p: None, occupied_level="away"))
        self.assertEqual(d.rule, const.RULE_SCHEDULE)


class RaiseNeverTouchesTheRestTest(unittest.TestCase):
    """On random rooms, the raise changes only the schedule (plain or optimal), and only upwards."""

    def test_random_rooms(self) -> None:
        rng = random.Random(105)
        presets = ["home", "sleep", "eco", "away", "comfort", "activity", "frost", "custom", None]
        changed = 0
        for _ in range(20_000):
            levels = {p: round(rng.uniform(5, 26), 1) for p in LEVELS}
            room = inputs(
                now=datetime(2026, 12, 14, 3, 0, tzinfo=UTC),
                mode=rng.choice([const.MODE_AUTO] * 6 + list(const.MODES)),
                paused=rng.random() < 0.05,
                season_active=rng.random() < 0.95,
                cutoff_active=rng.random() < 0.1,
                window_open=rng.random() < 0.1,
                override_active=rng.random() < 0.1,
                vacation_active=rng.random() < 0.05,
                presence=rng.choice(["home"] * 4 + ["far", "nearby"]),
                arriving=rng.random() < 0.1,
                sensor_failed=rng.random() < 0.05,
                schedule_preset=rng.choice(presets),
                schedule_rule=rng.choice(
                    [const.RULE_SCHEDULE] * 3 + [const.RULE_OPTIMAL_START, const.RULE_OPTIMAL_STOP]
                ),
                level_temp=levels.get,
                offsets=rng.choice([[], [("price", -0.5)]]),
                other_heat=rng.choice([None] * 9 + ["climate.ac"]),
                room_users=rng.choice([None] * 4 + ["home", "far", "nearby"]),
                keep_open=rng.random() < 0.05,
            )
            level = rng.choice(["home", "comfort", "activity", "sleep", "eco"])
            off = engine.decide(room)
            on = engine.decide(replace(room, room_occupied=True, occupied_level=level))
            if (on.rule, on.target, on.key, on.params) == (
                off.rule,
                off.target,
                off.key,
                off.params,
            ):
                continue
            changed += 1
            self.assertIn(
                room.schedule_rule,
                (const.RULE_SCHEDULE, const.RULE_OPTIMAL_START, const.RULE_OPTIMAL_STOP),
            )
            self.assertNotIn(room.schedule_preset, (None, const.PRESET_FROST))
            self.assertFalse(room.sensor_failed or room.window_open or room.override_active)
            self.assertFalse(room.paused or room.vacation_active or room.other_heat)
            self.assertIn(room.mode, (const.MODE_AUTO,))
            self.assertGreater(levels[level], levels.get(room.schedule_preset, -99))
            if off.rule == const.RULE_CUTOFF:
                self.assertEqual(on.rule, const.RULE_CUTOFF)
        self.assertGreater(changed, 100)
