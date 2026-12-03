"""Tests for presence classification and debouncing."""

from __future__ import annotations

import unittest
from datetime import UTC, datetime, timedelta

from tests.pure import presence

TZ = UTC
BUCHAREST = presence.ZoneInfo("zone.bucharest", "Bucharest", 44.4198, 26.0369, 23829)
OFFICE = presence.ZoneInfo("zone.office", "Office", 44.4377, 26.0997, 100)
BRASOV = presence.ZoneInfo("zone.parents", "Parents", 45.6427, 25.5887, 200)
ALL = [BUCHAREST, OFFICE, BRASOV]


def person(state, lat=None, lon=None):
    return presence.PersonInfo("person.x", state, lat, lon)


class ClassifyTest(unittest.TestCase):
    def classify(self, p, geometric=True):
        return presence.classify_person(p, [BUCHAREST], ALL, geometric)

    def test_states(self) -> None:
        self.assertEqual(self.classify(person("home")), "home")
        self.assertEqual(self.classify(person("Bucharest")), "nearby")
        self.assertEqual(self.classify(person("bucharest")), "nearby")
        self.assertEqual(self.classify(person("not_home")), "far")
        self.assertEqual(self.classify(person("Parents")), "far")
        self.assertIsNone(self.classify(person("unavailable")))
        self.assertIsNone(self.classify(person("unknown")))

    def test_stale_state_uses_coordinates(self) -> None:
        # not_home but the coordinates are inside Bucharest.
        self.assertEqual(self.classify(person("not_home", 44.4377, 26.0997)), "nearby")
        self.assertEqual(
            self.classify(person("not_home", 44.4377, 26.0997), geometric=False), "far"
        )

    def test_zone_inside_nearby_zone(self) -> None:
        self.assertEqual(self.classify(person("Office")), "nearby")
        self.assertEqual(self.classify(person("Office"), geometric=False), "far")


class HouseTest(unittest.TestCase):
    def test_rules(self) -> None:
        raw = presence.raw_house_presence
        self.assertEqual(raw(["home", "far"], "any", [], False), "home")
        self.assertEqual(raw(["home", "far"], "all", [], False), "nearby")
        self.assertEqual(raw(["nearby", "far"], "any", [], False), "nearby")
        self.assertEqual(raw(["far", "far"], "any", [], False), "far")
        self.assertEqual(raw(["far", None], "any", [], False), "far")
        self.assertIsNone(raw([None, None], "any", [], False))
        self.assertEqual(raw(["far"], "any", ["on"], False), "home")
        self.assertEqual(raw(["far"], "any", [], True), "home")

    def test_sensor_only_house(self) -> None:
        raw = presence.raw_house_presence
        self.assertIsNone(raw([], "any", [], False))
        self.assertEqual(raw([], "any", ["off"], False), "far")
        self.assertEqual(raw([], "all", ["off", "off"], False), "far")
        for state in ("on", "home", "unknown", "unavailable", None):
            with self.subTest(state=state):
                self.assertEqual(raw([], "any", ["off", state], False), "home")
        self.assertEqual(raw([], "any", ["off"], True), "home")

    def test_off_sensors_defer_to_configured_people(self) -> None:
        raw = presence.raw_house_presence
        self.assertIsNone(raw([None], "any", ["off"], False))
        self.assertEqual(raw(["nearby"], "any", ["off"], False), "nearby")
        self.assertEqual(raw(["far"], "any", ["unavailable"], False), "far")


class DebounceTest(unittest.TestCase):
    def test_delays(self) -> None:
        deb = presence.PresenceDebouncer()
        t0 = datetime(2026, 10, 12, 8, tzinfo=TZ)
        arrive, depart = timedelta(0), timedelta(minutes=10)
        deb.update("home", t0, arrive, depart)
        self.assertEqual(deb.current, "home")
        due = deb.update("nearby", t0 + timedelta(minutes=1), arrive, depart)
        self.assertEqual(deb.current, "home")
        self.assertEqual(due, t0 + timedelta(minutes=11))
        # Flapping back home cancels the pending departure.
        deb.update("home", t0 + timedelta(minutes=2), arrive, depart)
        self.assertIsNone(deb.pending)
        deb.update("nearby", t0 + timedelta(minutes=3), arrive, depart)
        deb.update("nearby", t0 + timedelta(minutes=13), arrive, depart)
        self.assertEqual(deb.current, "nearby")
        # Arrival is immediate.
        deb.update("home", t0 + timedelta(minutes=14), arrive, depart)
        self.assertEqual(deb.current, "home")

    def test_unknown_keeps_state(self) -> None:
        deb = presence.PresenceDebouncer()
        t0 = datetime(2026, 10, 12, 8, tzinfo=TZ)
        deb.update("far", t0, timedelta(0), timedelta(0))
        deb.update(None, t0, timedelta(0), timedelta(0))
        self.assertEqual(deb.current, "far")
        self.assertEqual(deb.far_for(t0 + timedelta(hours=3)), timedelta(hours=3))

    def test_serialize(self) -> None:
        deb = presence.PresenceDebouncer()
        t0 = datetime(2026, 10, 12, 8, tzinfo=TZ)
        deb.update("far", t0, timedelta(0), timedelta(0))
        again = presence.PresenceDebouncer.from_dict(deb.as_dict())
        self.assertEqual((again.current, again.changed_at), ("far", t0))

    def test_pending_survives_restart(self) -> None:
        deb = presence.PresenceDebouncer()
        t0 = datetime(2026, 10, 12, 8, tzinfo=TZ)
        arrive, depart = timedelta(0), timedelta(minutes=10)
        deb.update("home", t0, arrive, depart)
        deb.update("nearby", t0 + timedelta(minutes=2), arrive, depart)
        again = presence.PresenceDebouncer.from_dict(deb.as_dict())
        self.assertEqual(again.pending, "nearby")
        again.update("nearby", t0 + timedelta(minutes=12), arrive, depart)
        self.assertEqual(again.current, "nearby")

    def test_departure_counts_from_real_change(self) -> None:
        deb = presence.PresenceDebouncer()
        t0 = datetime(2026, 10, 12, 8, tzinfo=TZ)
        arrive, depart = timedelta(0), timedelta(minutes=10)
        deb.update("home", t0, arrive, depart)
        # The last person left 11 minutes ago (e.g. noticed only after a restart).
        now = t0 + timedelta(minutes=30)
        deb.update("nearby", now, arrive, depart, now - timedelta(minutes=11))
        self.assertEqual(deb.current, "nearby")
        # Unknown values keep the pending change.
        deb.update("far", now, arrive, depart)
        deb.update(None, now + timedelta(minutes=1), arrive, depart)
        self.assertEqual(deb.pending, "far")


class ArrivingTest(unittest.TestCase):
    def test_arriving(self) -> None:
        arr = presence.is_arriving
        self.assertTrue(arr(5, "towards", None, 10, 20, True))
        self.assertFalse(arr(5, "away_from", None, 10, 20, True))
        self.assertFalse(arr(15, "towards", None, 10, 20, True))
        self.assertTrue(arr(None, None, 12, 10, 20, False))
        self.assertFalse(arr(None, None, 25, 10, 20, False))
        self.assertTrue(arr(5, None, None, 10, 20, False))


if __name__ == "__main__":
    unittest.main()


class DistanceTest(unittest.TestCase):
    def test_known_distances(self) -> None:
        # One degree along a meridian or the equator: π × 6371.0088 km / 180 = 111.195 km.
        self.assertAlmostEqual(presence.distance_m(0.0, 0.0, 1.0, 0.0), 111195, delta=1)
        self.assertAlmostEqual(presence.distance_m(0.0, 0.0, 0.0, 1.0), 111195, delta=1)
        # One degree of longitude at 44° N: 111.195 km × cos 44° = 79.99 km.
        self.assertAlmostEqual(presence.distance_m(44.0, 26.0, 44.0, 27.0), 79985, delta=20)
        self.assertEqual(presence.distance_m(44.4, 26.1, 44.4, 26.1), 0.0)

    def test_zone_without_coordinates(self) -> None:
        nowhere = presence.ZoneInfo("zone.nowhere", "Nowhere", None, None, 50000)
        self.assertFalse(nowhere.contains(44.4377, 26.0997))
        self.assertEqual(
            presence.classify_person(
                person("not_home", 44.4377, 26.0997), [nowhere], [nowhere], True
            ),
            "far",
        )


class DelayKindTest(unittest.TestCase):
    """From far to nearby is an arrival, from nearby to far a departure."""

    def test_far_to_nearby_uses_the_arrival_delay(self) -> None:
        now = datetime(2026, 10, 12, 12, 0, tzinfo=TZ)
        deb = presence.PresenceDebouncer()
        deb.update("far", now, timedelta(0), timedelta(hours=1))
        deb.update("nearby", now, timedelta(0), timedelta(hours=1))
        self.assertEqual(deb.current, "nearby")
        # Back to far: the departure delay (1 h) applies.
        deb.update("far", now, timedelta(0), timedelta(hours=1))
        self.assertEqual(deb.current, "nearby")
        deb.update("far", now + timedelta(hours=1), timedelta(0), timedelta(hours=1))
        self.assertEqual(deb.current, "far")

    def test_far_for(self) -> None:
        now = datetime(2026, 10, 12, 12, 0, tzinfo=TZ)
        deb = presence.PresenceDebouncer()
        self.assertEqual(deb.far_for(now), timedelta(0))
        deb.update("home", now, timedelta(0), timedelta(0))
        self.assertEqual(deb.far_for(now + timedelta(hours=2)), timedelta(0))
        deb.update("far", now, timedelta(0), timedelta(0))
        self.assertEqual(deb.far_for(now + timedelta(hours=2)), timedelta(hours=2))


class RoomPresenceTest(unittest.TestCase):
    """The presence of the people (or switches) a room is used by."""

    def test_home_wins_then_nearby_then_far(self) -> None:
        f = presence.raw_room_presence
        self.assertEqual(f(["far", "home"]), "home")
        self.assertEqual(f(["far", "nearby", None]), "nearby")
        self.assertEqual(f(["far", None]), "far")

    def test_nothing_known_is_unknown(self) -> None:
        self.assertIsNone(presence.raw_room_presence([None, None]))
        self.assertIsNone(presence.raw_room_presence([]))
