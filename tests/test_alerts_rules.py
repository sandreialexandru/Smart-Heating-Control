"""The rules of the notifications: quiet hours and recipients (standard library only)."""

from __future__ import annotations

import importlib.util
import unittest
from datetime import UTC, datetime, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "custom_components" / "advanced_climate"


def _load_alerts():
    spec = importlib.util.spec_from_file_location("alerts", ROOT / "alerts.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


alerts = _load_alerts()


def at(hour: int, minute: int, second: int = 0) -> datetime:
    return datetime(2026, 12, 13, hour, minute, second, tzinfo=UTC)


class QuietHoursTest(unittest.TestCase):
    def test_parse_time(self) -> None:
        self.assertEqual(alerts.parse_time("22:30"), time(22, 30))
        self.assertEqual(alerts.parse_time("07:05:59"), time(7, 5))
        self.assertEqual(alerts.parse_time("7"), time(7, 0))
        self.assertIsNone(alerts.parse_time(""))
        self.assertIsNone(alerts.parse_time(None))
        self.assertIsNone(alerts.parse_time("seven"))
        self.assertIsNone(alerts.parse_time("25:00"))

    def test_hours_within_one_day(self) -> None:
        start, end = time(8, 0), time(10, 0)
        self.assertFalse(alerts.in_quiet_hours(at(7, 59), start, end))
        self.assertTrue(alerts.in_quiet_hours(at(8, 0), start, end))  # from the start
        self.assertTrue(alerts.in_quiet_hours(at(9, 59, 59), start, end))
        self.assertFalse(alerts.in_quiet_hours(at(10, 0), start, end))  # until the end
        self.assertFalse(alerts.in_quiet_hours(at(22, 0), start, end))

    def test_hours_past_midnight(self) -> None:
        start, end = time(22, 0), time(7, 0)
        self.assertFalse(alerts.in_quiet_hours(at(21, 59), start, end))
        self.assertTrue(alerts.in_quiet_hours(at(22, 0), start, end))
        self.assertTrue(alerts.in_quiet_hours(at(23, 30), start, end))
        self.assertTrue(alerts.in_quiet_hours(at(0, 0), start, end))
        self.assertTrue(alerts.in_quiet_hours(at(6, 59, 59), start, end))
        self.assertFalse(alerts.in_quiet_hours(at(7, 0, 30), start, end))  # seconds ignored
        self.assertFalse(alerts.in_quiet_hours(at(12, 0), start, end))

    def test_no_quiet_hours(self) -> None:
        self.assertFalse(alerts.in_quiet_hours(at(3, 0), time(3, 0), time(3, 0)))  # equal: none
        self.assertFalse(alerts.in_quiet_hours(at(3, 0), None, time(7, 0)))
        self.assertFalse(alerts.in_quiet_hours(at(3, 0), time(22, 0), None))


class RecipientsTest(unittest.TestCase):
    def test_a_usable_recipient(self) -> None:
        self.assertIsNone(alerts.invalid_recipient("notify.mobile_app_phone"))
        self.assertIsNone(alerts.invalid_recipient("notify.gmail: ana@example.com, ion@ex.ro"))

    def test_the_part_that_cannot_be_used(self) -> None:
        self.assertEqual(alerts.invalid_recipient("notify."), "notify.")  # no service name
        self.assertEqual(alerts.invalid_recipient("notify.my phone"), "notify.my phone")
        self.assertEqual(alerts.invalid_recipient("light.kitchen"), "light.kitchen")
        self.assertEqual(alerts.invalid_recipient("notify.gmail: ana@example"), "ana@example")
        self.assertEqual(alerts.invalid_recipient("notify.gmail: @example.com"), "@example.com")
        # Nothing before the addresses: the whole recipient is what cannot be used.
        self.assertEqual(alerts.invalid_recipient(": ana@example.com"), ": ana@example.com")


class AlertTextTest(unittest.TestCase):
    def test_the_rooms_without_a_name_are_left_out(self) -> None:
        text = alerts.alert_text(
            "en", "room_difference", {"rooms": [["Hall", 1.5], [None, 2.0]]}, "x"
        )
        self.assertEqual(text, "Some rooms stay cold while others are warm: Hall (−1.5°).")

    def test_the_days_without_a_date_are_left_out(self) -> None:
        params = {"days": ["sat", "sun"], "dates": ["2026-12-19"]}
        text = alerts.alert_text("en", "schedule_gap", params, "x")
        self.assertIn("Saturday 2026-12-19;", text)
        self.assertNotIn("Sunday", text)

    def test_the_sensors_unavailable_say_what_is_used(self) -> None:
        unavailable = {"fallback": "eco"}
        self.assertEqual(
            alerts.alert_text("en", "sensor_unavailable", unavailable, "x"),
            "The temperature sensors are unavailable; eco is used.",
        )
        self.assertEqual(
            alerts.alert_text("en", "sensor_unavailable", {}, "x"),
            "The temperature sensors are unavailable; the device sensor is used.",
        )
        self.assertEqual(
            alerts.alert_text("en", "sensor_unavailable", unavailable, "x", resolved=True),
            "The temperature sensors work again.",
        )

    def test_a_silent_sensor_says_whether_it_is_left_out(self) -> None:
        params = {"entity": "sensor.hall", "hours": 2}
        kept = alerts.alert_text("en", "sensor_silent", params, "x")
        left = alerts.alert_text("en", "sensor_silent", {**params, "left_out": True}, "x")
        self.assertIn("controlled by an old value", kept)
        self.assertIn("left out until it reports again", left)
        self.assertIn(
            "controlled by an old value",
            alerts.alert_text("en", "sensor_silent", {**params, "left_out": False}, "x"),
        )


if __name__ == "__main__":
    unittest.main()
