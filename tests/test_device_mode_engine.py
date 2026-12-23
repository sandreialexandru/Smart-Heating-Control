"""A room whose thermostats were set by hand to cool is left alone."""

from __future__ import annotations

import unittest

from tests.pure import const, engine
from tests.test_engine import inputs

SPLIT = ("climate.split", "cool")


class DeviceModeTest(unittest.TestCase):
    def decide(self, **kwargs) -> engine.Decision:
        return engine.decide(inputs(device_mode=SPLIT, **kwargs))

    def test_nothing_is_sent(self) -> None:
        d = self.decide()
        self.assertEqual(d.rule, const.RULE_DEVICE_MODE)
        self.assertEqual(d.target.kind, engine.KIND_NONE)
        self.assertEqual(d.key, "device_mode")
        self.assertEqual(d.params, {"entity": "climate.split", "mode": "cool"})

    def test_in_every_mode_of_the_house(self) -> None:
        for mode in (const.MODE_SUMMER, const.MODE_OFF, const.MODE_AWAY, const.MODE_VACATION):
            self.assertEqual(self.decide(mode=mode).rule, const.RULE_DEVICE_MODE, mode)
        self.assertEqual(self.decide(season_active=False).rule, const.RULE_DEVICE_MODE)

    def test_over_the_other_rules(self) -> None:
        for kwargs in (
            {"window_open": True},
            {"other_heat": "climate.other"},
            {"override_active": True},
            {"valve_exercise": True},
            {"cutoff_active": True},
            {"presence": "far"},
            {"keep_open": True, "keep_open_temp": 25.0},
            {"top_up": True, "keep_open_temp": 25.0},
        ):
            self.assertEqual(self.decide(**kwargs).rule, const.RULE_DEVICE_MODE, kwargs)

    def test_no_safety_command(self) -> None:
        # Cold below the frost protection, or a setpoint above the maximum: still nothing.
        self.assertEqual(self.decide(current_temp=5.0).target.kind, engine.KIND_NONE)
        self.assertEqual(
            self.decide(device_setpoint=30.0, max_temp=25.0).target.kind, engine.KIND_NONE
        )

    def test_a_pause_comes_first(self) -> None:
        self.assertEqual(self.decide(paused=True).rule, const.RULE_PAUSE)

    def test_without_it_nothing_changes(self) -> None:
        self.assertEqual(engine.decide(inputs()).rule, const.RULE_SCHEDULE)
        self.assertEqual(engine.decide(inputs(mode=const.MODE_SUMMER)).rule, const.RULE_SUMMER)

    def test_it_is_a_rule_of_the_decision_sensor(self) -> None:
        self.assertIn(const.RULE_DEVICE_MODE, const.RULES)


if __name__ == "__main__":
    unittest.main()
