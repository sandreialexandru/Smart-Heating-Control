"""The walls of a room (a slow second temperature) in the learned model."""

from __future__ import annotations

import json
import math
import random
import unittest
from datetime import UTC, datetime, timedelta

from tests.pure import learning

T0 = datetime(2026, 11, 1, tzinfo=UTC)
HEAVY = (0.5, 2.0, 2.5, 0.2, 0.2, 0.02, 0.02, 1.9, 25.0)


def _outdoor(minute: int) -> float:
    return 4 + 5 * math.sin(minute / 4000) - 3 * math.cos((minute % 1440 / 60 - 4) / 12 * math.pi)


def _house_minute(state, house, u, outdoor):
    """A house of three masses (air, inner walls, outer walls) and its radiators."""
    air, inner, outer, to_inner, to_outer, outer_loss, loss, power, tau = house
    t, wi, we, q = state
    q += (u - q) * (1 - math.exp(-1 / tau))
    flow = power * q + 0.05 - loss * (t - outdoor) - to_inner * (t - wi) - to_outer * (t - we)
    return (
        t + flow / air / 60,
        wi + to_inner * (t - wi) / inner / 60,
        we + (to_outer * (t - we) - outer_loss * (we - outdoor)) / outer / 60,
        q,
    )


def _live(house, days, learners, seed=1, at_five=None):
    """The learners watch a heavy house for some days (a relay, 21 °C by day, 18 °C by night)."""
    noise = random.Random(seed)
    state, heating = (20.0, 19.0, 15.0, 0.0), False
    for minute in range(days * 1440):
        outdoor, clock = _outdoor(minute), minute % 1440
        if minute % 5 == 0:
            seen = round(state[0] + noise.gauss(0, 0.02), 1)
            target = 21 if 420 <= clock < 1380 else 18
            heating = seen <= target - 0.2 or (heating and seen < target + 0.2)
            now = T0 + timedelta(minutes=minute)
            for learner in learners:
                learner.observe(now, heating, seen, outdoor)
            if clock == 300 and at_five is not None:
                ahead, real = state, 0
                while ahead[0] < 21 and real < 900:
                    ahead = _house_minute(ahead, house, 1.0, outdoor)
                    real += 1
                at_five(minute // 1440, seen, outdoor, real)
        state = _house_minute(state, house, float(heating), outdoor)


def _heat(learner, seen, outdoor, walls=True):
    return learner.model.minutes_to_heat(
        seen, 21.0, outdoor, learner.q, None, learner.wall if walls else None
    )


class WallModelTest(unittest.TestCase):
    model = learning.ThermalModel(h=2.0, k=0.03, g=0.4, tau=20.0, learned=True)
    plain = learning.ThermalModel(h=2.0, k=0.03, tau=20.0, learned=True)

    def test_a_model_without_walls_is_as_before(self) -> None:
        for wall in (None, 10.0, 25.0):
            for args in ((18.0, 21.0, 3.0, 0.2, None), (18.0, 21.0, -8.0, 1.0, None)):
                self.assertEqual(
                    self.plain.minutes_to_heat(*args, wall), self.plain.minutes_to_heat(*args)
                )
            self.assertEqual(
                self.plain.simulate(20.0, 3.0, 0.5, False, 300, None, wall),
                self.plain.simulate(20.0, 3.0, 0.5, False, 300),
            )
            self.assertEqual(
                self.plain.extreme(20.0, 3.0, 0.5, True, None, wall),
                self.plain.extreme(20.0, 3.0, 0.5, True),
            )

    def test_cold_walls_slow_the_heating_and_speed_the_cooling(self) -> None:
        minutes = [
            self.model.minutes_to_heat(18.0, 21.0, 3.0, 0.0, None, w) for w in (16.0, 18.0, 20.0)
        ]
        self.assertEqual(minutes, sorted(minutes, reverse=True))
        self.assertGreater(minutes[1], self.plain.minutes_to_heat(18.0, 21.0, 3.0))
        falls = [self.model.minutes_to_fall(21.0, 20.0, 3.0, 0.0, None, w) for w in (17, 19, 21)]
        self.assertEqual(falls, sorted(falls))
        # Unknown walls start as warm as the room.
        self.assertEqual(
            self.model.minutes_to_heat(18.0, 21.0, 3.0),
            self.model.minutes_to_heat(18.0, 21.0, 3.0, 0.0, None, 18.0),
        )

    def test_one_minute_by_hand(self) -> None:
        # q 0.5 with a delay of 20 minutes, heating on; the walls 2 °C colder than the room.
        decay = math.exp(-1 / 20)
        mean = 1 + (0.5 - 1) * 20 * (1 - decay)
        after = 20 + (2.0 * mean - 0.03 * (20 - 5) - 0.4 * 2) / 60
        self.assertAlmostEqual(self.model.simulate(20.0, 5.0, 0.5, True, 1, None, 18.0), after)

    def test_minutes_per_degree_counts_the_walls(self) -> None:
        self.assertAlmostEqual(
            self.plain.minutes_per_degree(20.0, 5.0), 60 / (2.0 - 0.03 * 15), places=6
        )
        self.assertGreater(
            self.model.minutes_per_degree(20.0, 5.0), self.plain.minutes_per_degree(20.0, 5.0)
        )
        weak = learning.ThermalModel(h=0.2, k=0.03, g=0.4, learned=True)
        self.assertIsNone(weak.minutes_per_degree(20.0, 5.0))


class WallLearningTest(unittest.TestCase):
    def test_a_heavy_house_is_predicted_better_with_its_walls(self) -> None:
        learner, errors, plain = learning.ThermalLearner(), [], []

        def judge(day, seen, outdoor, real):
            if day < 9:
                return
            self.assertGreater(learner.model.g, 0)
            errors.append(abs(_heat(learner, seen, outdoor) - real))
            best = min(learner.fits, key=lambda f: f.error / f.weight)
            h, k, c, _ = best.solve()
            old = learning.ThermalModel(
                h=h, k=k, c=c, tau=best.tau, tau_off=best.tau_off, learned=True
            )
            plain.append(abs(old.minutes_to_heat(seen, 21.0, outdoor, best.q) - real))

        _live(HEAVY, 18, [learner], at_five=judge)
        self.assertLess(sum(errors), 0.5 * sum(plain))
        self.assertLess(sum(errors) / len(errors), 12)

    def test_a_room_without_walls_learns_none(self) -> None:
        room = learning.ThermalModel(h=2.5, k=0.06, tau=30.0)
        learner = learning.ThermalLearner()
        temp, q, heating = 20.0, 0.0, False
        for step in range(14 * 288):
            now, outdoor = T0 + timedelta(minutes=5 * step), _outdoor(5 * step)
            target = 21 if 84 <= step % 288 < 276 else 18
            heating = temp <= target - 0.2 or (heating and temp < target + 0.2)
            learner.observe(now, heating, temp, outdoor)
            for _ in range(5):
                q, mean = learning._q_after(q, float(heating), 1.0, 30.0)
                temp += room.rate(temp, outdoor, mean) / 60
        self.assertAlmostEqual(
            learner.model.minutes_to_heat(18.0, 21.0, 3.0, 0.0),
            room.minutes_to_heat(18.0, 21.0, 3.0, 0.0),
            delta=6,
        )

    def test_the_candidates_without_walls_learn_as_before(self) -> None:
        alone, beside = learning.ThermalLearner(), learning.ThermalLearner()
        # Without walls: the same candidates as the first 24, to the last digit.
        alone.wall_fits = [learning._Fit(f.tau, f.tau_off) for f in alone.fits]
        _live(HEAVY, 4, [alone, beside])
        self.assertEqual([f.as_list() for f in alone.fits], [f.as_list() for f in beside.fits])

    def test_the_older_learning_stays_in_use_for_a_week(self) -> None:
        learner = learning.ThermalLearner()
        _live(HEAVY, 10, [learner])
        saved = json.loads(json.dumps(learner.as_dict()))
        before = {k: v for k, v in saved.items() if k not in ("walls", "q_at", "q_input")}
        updated = learning.ThermalLearner.from_dict(before)
        self.assertTrue(updated.learned)
        self.assertEqual(updated.heat_windows, learner.heat_windows)
        self.assertEqual([f.as_list() for f in updated.fits], [f.as_list() for f in learner.fits])
        # The walls start anew: not used before they learned as much as a week holds.
        self.assertEqual({f.windows for f in updated.wall_fits}, {0})
        self.assertEqual(updated.model.g, 0)
        self.assertIsNone(updated.wall)
        for fit in updated.wall_fits:
            fit.windows = learning.CATCH_UP_WINDOWS - 1
            fit.weight, fit.error, fit.a55, fit.b5, fit.b1, fit.a11 = 9.0, 1e-9, 9.0, 9.0, 9.0, 9.0
        updated._model = None
        self.assertEqual(updated.model.g, 0)
        for fit in updated.wall_fits:
            fit.windows += 1
        updated._model = None
        self.assertGreater(updated.model.g, 0)

    def test_an_older_version_still_reads_the_saved_learning(self) -> None:
        learner = learning.ThermalLearner()
        _live(HEAVY, 3, [learner])
        data = learner.as_dict()
        self.assertEqual(data["version"], 8)
        self.assertEqual({len(item) for item in data["fits"]}, {21})

    def test_a_restart_changes_nothing(self) -> None:
        kept, again = learning.ThermalLearner(), learning.ThermalLearner()
        _live(HEAVY, 10, [kept, again])
        again = learning.ThermalLearner.from_dict(json.loads(json.dumps(again.as_dict())))
        self.assertGreater(kept.model.g, 0)
        self.assertAlmostEqual(again.model.g, kept.model.g, places=4)
        self.assertAlmostEqual(again.wall, kept.wall, places=6)
        start = 10 * 1440
        for step in range(48):
            now = T0 + timedelta(minutes=start + 5 * step)
            for learner in (kept, again):
                learner.observe(now, step < 30, 18.0 + step * 0.03, 3.0)
        self.assertAlmostEqual(_heat(again, 18.0, 3.0), _heat(kept, 18.0, 3.0), delta=0.5)

    def test_broken_walls_leave_the_rest(self) -> None:
        learner = learning.ThermalLearner()
        _live(HEAVY, 3, [learner])
        good = json.loads(json.dumps(learner.as_dict()))
        walls = good["walls"]
        for bad in (
            None,
            "x",
            [],
            {},
            {**walls, "temperature": "nan"},
            {**walls, "room": None},
            {**walls, "at": "2026-11-01T00:00:00"},
            {**walls, "at": 5},
            {**walls, "fits": 3},
            {**walls, "fits": [[1, 2]]},
            {**walls, "fits": [None]},
            {**walls, "fits": [walls["fits"][0][:-1] + [float("inf")]]},
        ):
            with self.subTest(bad=str(bad)[:60]):
                again = learning.ThermalLearner.from_dict({**good, "walls": bad})
                self.assertEqual(
                    [f.as_list() for f in again.fits], [f.as_list() for f in learner.fits]
                )
                self.assertEqual({f.windows for f in again.wall_fits}, {0})
                self.assertTrue(again.observe(T0 + timedelta(days=9), True, 20.0, 3.0) in (0, 1))

    def test_the_walls_follow_the_room_in_a_pause(self) -> None:
        learner = learning.ThermalLearner()
        learner.observe(T0, False, 21.0, 3.0)
        self.assertEqual(learner._wall_temp, 21.0)
        # Off for a day while the room stands at 16 °C, looked at every hour.
        for hour in range(1, 25):
            learner.follow(T0 + timedelta(hours=hour), False, 16.0)
        expected = 16 + 5 * math.exp(-24 * 60 / learning.WALL_TAU)
        self.assertAlmostEqual(learner._wall_temp, expected, delta=0.25)
        # Without a temperature they wait, then follow over the whole time.
        before = learner._wall_temp
        learner.follow(T0 + timedelta(hours=30), False)
        self.assertEqual(learner._wall_temp, before)
        learner.observe(T0 + timedelta(hours=48), False, 16.0, 3.0)
        self.assertAlmostEqual(
            learner._wall_temp, 16 + (before - 16) * math.exp(-24 * 60 / learning.WALL_TAU)
        )

    def test_a_house_without_an_outdoor_temperature_has_no_walls(self) -> None:
        learner = learning.ThermalLearner()
        for step in range(600):
            learner.observe(
                T0 + timedelta(minutes=5 * step), step % 40 < 20, 20.0, None, False, False
            )
        self.assertTrue(learner.constant_loss)
        self.assertEqual({f.windows for f in learner.wall_fits}, {0})
        self.assertEqual(learner.model.g, 0)

    def test_reset_forgets_the_walls(self) -> None:
        learner = learning.ThermalLearner()
        _live(HEAVY, 9, [learner])
        learner.reset()
        self.assertEqual({f.windows for f in learner.wall_fits}, {0})
        self.assertEqual(learner.model, learning.ThermalModel(outdoor_mean=None))

    def test_the_expected_start_agrees_with_the_real_one(self) -> None:
        model = learning.ThermalModel(h=2.6, k=0.02, g=0.5, tau=25.0, learned=True)

        def needed(_minute, temp, q, wall):
            return min(240.0, model.minutes_to_heat(temp, 21.0, 3.0, q, None, wall) or 240.0)

        def hold(temp, heating):
            return None, temp <= 17.7 or (heating and temp < 18.3)

        found = learning.expected_start(
            model, 21.0, 0.6, 540, 240, hold, lambda _m: 3.0, needed, None, False, 20.2
        )
        temp, q, wall, heating = 21.0, 0.6, 20.2, False
        for minute in range(540):
            if minute >= 300 and needed(minute, temp, q, wall) >= 540 - minute:
                break
            _, heating = hold(temp, heating)
            q, mean = learning._q_after(q, float(heating), 1.0, 25.0)
            temp += model.rate(temp, 3.0, mean, 0.0, wall) / 60
            wall, _ = learning._wall_after(wall, temp, 1.0)
        self.assertAlmostEqual(found, minute, delta=1)


class RandomLifeTest(unittest.TestCase):
    """Random rooms with everything going wrong: the learning never breaks."""

    def test_random_histories(self) -> None:
        for seed in range(12):
            with self.subTest(seed=seed):
                self._life(random.Random(seed))

    def _life(self, dice: random.Random) -> None:
        learner, twin = learning.ThermalLearner(), learning.ThermalLearner()
        now, temp = T0, dice.uniform(15, 23)
        for _ in range(700):
            now += timedelta(minutes=dice.choice((0, 1, 5, 5, 5, 5, 9, 25, 300)))
            temp += dice.gauss(0, 0.15)
            current = None if dice.random() < 0.03 else dice.choice((temp, round(temp, 1)))
            heating, outdoor = dice.random() < 0.5, dice.uniform(-15, 18)
            sun = dice.choice((0.0, 0.0, dice.random(), None))
            away = dice.random() < 0.05
            for one in (learner, twin):
                if away:
                    one.follow(now, heating, current)
                else:
                    one.observe(now, heating, current, outdoor, dice.random() < 0, True, sun)
            if dice.random() < 0.03:
                twin = learning.ThermalLearner.from_dict(json.loads(json.dumps(twin.as_dict())))
            for one in (learner, twin):
                model = one.model
                self.assertTrue(all(map(math.isfinite, (model.h, model.k, model.c, model.g))))
                self.assertGreater(model.h, 0)
                self.assertGreaterEqual(model.g, 0)
                self.assertTrue(one.wall is None or 0 < one.wall < 40)
        wall = learner.wall
        for target in (temp + 0.5, temp + 3):
            minutes = learner.model.minutes_to_heat(temp, target, 0.0, learner.q, None, wall)
            self.assertTrue(minutes is None or 0 < minutes <= learning.MAX_MINUTES)
        self.assertTrue(
            math.isfinite(learner.model.extreme(temp, 0.0, learner.q, True, None, wall))
        )


if __name__ == "__main__":
    unittest.main()
