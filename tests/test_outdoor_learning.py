"""Tests for outdoor tracking and the thermal model of a room."""

from __future__ import annotations

import json
import math
import unittest
from datetime import UTC, date, datetime, timedelta

from tests.pure import const, learning, outdoor, sun

TZ = UTC


class OutdoorTest(unittest.TestCase):
    def test_average(self) -> None:
        tracker = outdoor.OutdoorTracker()
        t0 = datetime(2026, 10, 12, 0, tzinfo=TZ)
        tracker.add(t0, 10.0)
        tracker.add(t0 + timedelta(hours=3), 20.0)
        self.assertAlmostEqual(tracker.average(t0 + timedelta(hours=6), 6), 15.0)
        self.assertAlmostEqual(tracker.average(t0 + timedelta(hours=6), 3), 20.0)

    def test_average_with_evaluations_under_a_minute(self) -> None:
        # #133: 6 h at 10 °C, then 0 °C with a value every 20 s. The average
        # follows the real one (10 °C until 0 h, 5 at 3 h, 0 from 6 h), also over
        # a restart, and the samples stay few (at most two a minute).
        for restart in (False, True):
            tracker = outdoor.OutdoorTracker(max_age=timedelta(hours=6), tz=TZ)
            t0 = datetime(2026, 10, 12, 6, tzinfo=TZ)
            tracker.add(t0 - timedelta(hours=6), 10.0)
            for minute in range(-359, 0):
                tracker.add(t0 + timedelta(minutes=minute), 10.0)
            for step in range(18 * 180):
                now = t0 + timedelta(seconds=20 * step)
                tracker.add(now, 0.0)
                if restart and step == 2 * 180:
                    tracker = outdoor.OutdoorTracker.from_dict(tracker.as_dict())
                    tracker.max_age, tracker.tz = timedelta(hours=6), TZ
                if step == 3 * 180:
                    self.assertAlmostEqual(tracker.average(now, 6), 5.0, delta=0.05)
                elif step >= 6 * 180 + 3:
                    self.assertEqual(tracker.average(now, 6), 0.0)
            self.assertLessEqual(len(tracker.samples), 24 * 60 * 2)
            # The mean of the day counts no time twice: 6 h at 10 °C of 24 h.
            tracker.add(t0 + timedelta(hours=18), 0.0)
            self.assertEqual(tracker.daily_means["2026-10-12"], 2.5)

    def test_daily_mean_of_the_local_day(self) -> None:
        # 22:30 UTC on 12 October is already 13 October in Bucharest (UTC+3).
        from zoneinfo import ZoneInfo

        tracker = outdoor.OutdoorTracker(tz=ZoneInfo("Europe/Bucharest"))
        tracker.add(datetime(2026, 10, 12, 22, 30, tzinfo=TZ), 4.0)
        self.assertEqual(tracker.daily_means, {"2026-10-13": 4.0})

    def test_unknown_after_the_window(self) -> None:
        # No new value for the averaging window: the outdoor temperature is unknown.
        tracker = outdoor.OutdoorTracker(max_age=timedelta(hours=6))
        t0 = datetime(2026, 10, 12, 0, tzinfo=TZ)
        tracker.add(t0, 10.0)
        self.assertEqual(tracker.latest(t0 + timedelta(hours=6)), 10.0)
        self.assertEqual(tracker.average(t0 + timedelta(hours=6), 6), 10.0)
        self.assertIsNone(tracker.latest(t0 + timedelta(hours=7)))
        self.assertIsNone(tracker.average(t0 + timedelta(hours=7), 6))
        # A short gap is no problem.
        tracker.add(t0 + timedelta(hours=7), 12.0)
        self.assertEqual(tracker.latest(t0 + timedelta(hours=8)), 12.0)

    def test_daily_mean_weighted_by_time(self) -> None:
        # 10 °C from 00:00 to 06:00, then 20 °C to midnight: (6 * 10 + 18 * 20) / 24
        # = 17.5 °C (the mean of the samples would give more weight to 10 °C).
        tracker = outdoor.OutdoorTracker(max_age=timedelta(hours=6))
        t0 = datetime(2026, 10, 12, 0, tzinfo=TZ)
        for hour in range(6):
            tracker.add(t0 + timedelta(hours=hour), 10.0)
        for hour in range(6, 24, 5):
            tracker.add(t0 + timedelta(hours=hour), 20.0)
        # The next day: yesterday is worked out again until midnight.
        tracker.add(t0 + timedelta(days=1, minutes=5), 20.0)
        self.assertEqual(tracker.daily_means["2026-10-12"], 17.5)

    def test_daily_mean_uses_the_covered_time(self) -> None:
        # Values hold at most the averaging window (6 h): 10 °C 00-06, 20 °C
        # 07-13 (Home Assistant off 13-20), 10 °C 20-24: (60 + 120 + 40) / 16 = 13.75.
        tracker = outdoor.OutdoorTracker(max_age=timedelta(hours=6))
        t0 = datetime(2026, 10, 12, 0, tzinfo=TZ)
        tracker.add(t0, 10.0)
        tracker.add(t0 + timedelta(hours=7), 20.0)
        tracker.add(t0 + timedelta(hours=20), 10.0)
        tracker.add(t0 + timedelta(days=1, minutes=1), 10.0)
        self.assertEqual(tracker.daily_means["2026-10-12"], 13.75)

    def test_daily_mean_survives_a_restart(self) -> None:
        # Nights (18:00-06:00) at 5 °C, days at 15 °C: the real mean is 10 °C.
        # A restart at 04:00 or at 18:00 must not change it (only the averaging
        # window of samples is saved, the day sums are saved too).
        from zoneinfo import ZoneInfo

        zone = ZoneInfo("Europe/Bucharest")
        for restart_hour in (None, 4, 18):
            tracker = outdoor.OutdoorTracker(max_age=timedelta(hours=6), tz=zone)
            moment = datetime(2026, 10, 12, 0, tzinfo=zone)
            while moment < datetime(2026, 10, 14, 0, 10, tzinfo=zone):
                if moment.day == 13 and moment.hour == restart_hour and moment.minute == 0:
                    tracker = outdoor.OutdoorTracker.from_dict(tracker.as_dict())
                    tracker.max_age, tracker.tz = timedelta(hours=6), zone
                tracker.add(moment, 15.0 if 6 <= moment.hour < 18 else 5.0)
                moment += timedelta(minutes=10)
            self.assertEqual(tracker.daily_means["2026-10-12"], 10.0, restart_hour)
            self.assertEqual(tracker.daily_means["2026-10-13"], 10.0, restart_hour)

    def test_auto_season_needs_days_in_a_row(self) -> None:
        tracker = outdoor.OutdoorTracker()
        today = date(2026, 10, 12)
        # 10 October missing: the 3 days before today are not complete.
        tracker.daily_means = {"2026-10-08": 20.0, "2026-10-09": 20.0, "2026-10-11": 20.0}
        self.assertTrue(tracker.update_season(today, const.SEASON_AUTO, "", "", 3, 15.0))
        tracker.daily_means["2026-10-10"] = 20.0
        self.assertFalse(tracker.update_season(today, const.SEASON_AUTO, "", "", 3, 15.0))

    def test_saved_samples_cover_the_averaging_window(self) -> None:
        # One value a minute for 48 h, averaging window 24 h: the last 24 h are
        # saved (and the value valid at its start), not only the last 600 values.
        tracker = outdoor.OutdoorTracker(max_age=timedelta(hours=24))
        t0 = datetime(2026, 10, 12, 0, tzinfo=TZ)
        tracker.samples = [(t0 + timedelta(minutes=m), float(m % 7)) for m in range(48 * 60)]
        now = tracker.samples[-1][0]
        restored = outdoor.OutdoorTracker.from_dict(tracker.as_dict())
        self.assertLessEqual(restored.samples[0][0], now - timedelta(hours=24))
        self.assertEqual(restored.average(now, 24), tracker.average(now, 24))

    def test_cutoff_hysteresis(self) -> None:
        tracker = outdoor.OutdoorTracker()
        self.assertFalse(tracker.update_cutoff(17.5, 18, 1))
        self.assertTrue(tracker.update_cutoff(18.0, 18, 1))
        self.assertTrue(tracker.update_cutoff(17.5, 18, 1))
        self.assertFalse(tracker.update_cutoff(17.0, 18, 1))

    def test_forecast_cutoff_hysteresis(self) -> None:
        # Cutoff 18, hysteresis 1: on at a forecast mean of 18, off at 17.
        tracker = outdoor.OutdoorTracker()
        self.assertFalse(tracker.update_forecast_cutoff(17.5, 18, 1))
        self.assertTrue(tracker.update_forecast_cutoff(18.0, 18, 1))
        self.assertTrue(tracker.update_forecast_cutoff(17.5, 18, 1))
        self.assertFalse(tracker.update_forecast_cutoff(17.0, 18, 1))
        self.assertTrue(tracker.update_forecast_cutoff(19.0, 18, 1))
        # Without a forecast mean it is off.
        self.assertFalse(tracker.update_forecast_cutoff(None, 18, 1))
        restored = outdoor.OutdoorTracker.from_dict(
            {**tracker.as_dict(), "forecast_cutoff_active": True}
        )
        self.assertTrue(restored.forecast_cutoff_active)
        # Data saved before 2.3.3 has no forecast state: off.
        self.assertFalse(
            outdoor.OutdoorTracker.from_dict({"cutoff_active": True}).forecast_cutoff_active
        )

    def test_date_season(self) -> None:
        self.assertTrue(outdoor.in_date_season(date(2026, 12, 1), "10-15", "04-15"))
        self.assertTrue(outdoor.in_date_season(date(2026, 4, 15), "10-15", "04-15"))
        self.assertFalse(outdoor.in_date_season(date(2026, 7, 1), "10-15", "04-15"))
        self.assertTrue(outdoor.in_date_season(date(2026, 7, 1), "06-01", "08-01"))

    def test_auto_season(self) -> None:
        tracker = outdoor.OutdoorTracker()
        tracker.daily_means = {"2026-10-09": 12.0, "2026-10-10": 13.0, "2026-10-11": 14.0}
        today = date(2026, 10, 12)
        self.assertTrue(tracker.update_season(today, const.SEASON_AUTO, "", "", 3, 15.0))
        tracker.daily_means = {"2026-05-09": 16.0, "2026-05-10": 18.0, "2026-05-11": 17.0}
        self.assertFalse(
            tracker.update_season(date(2026, 5, 12), const.SEASON_AUTO, "", "", 3, 15.0)
        )
        # Mixed days keep the previous state.
        tracker.daily_means = {"2026-05-12": 14.0, "2026-05-13": 18.0, "2026-05-14": 17.0}
        self.assertFalse(
            tracker.update_season(date(2026, 5, 15), const.SEASON_AUTO, "", "", 3, 15.0)
        )

    def test_serialize(self) -> None:
        tracker = outdoor.OutdoorTracker()
        tracker.add(datetime(2026, 10, 12, tzinfo=TZ), 5.0)
        tracker.cutoff_active = True
        again = outdoor.OutdoorTracker.from_dict(tracker.as_dict())
        self.assertEqual(again.latest(), 5.0)
        self.assertTrue(again.cutoff_active)


def _room(
    learner,
    *,
    h=1.5,
    k=0.04,
    tau=60.0,
    tau_off=None,
    days=2.0,
    start=19.0,
    step=5,
    outdoor=None,
    spike_every=None,
    configured=True,
    curve=0.0,
    sun_gain=0.0,
    see_sun=True,
    cooking=0.0,
):
    """Simulate a room with a thermostat (21 °C by day, 18 °C at night) and feed the learner.

    Returns the room temperature at the end. ``spike_every``: every so many
    minutes the sensor reads 1 °C too high once (a disturbance). ``sun_gain``:
    °C per hour the sun adds at a sun signal of 1 (at 45° N, the days in turn
    clear, half covered and overcast); ``see_sun``: the learner gets the sun
    signal. ``cooking``: °C per hour added every day from 12:00 to 13:00.
    """
    t0 = datetime(2026, 11, 1, tzinfo=TZ)
    temp, q, heat = start, 0.0, False
    for i in range(int(days * 24 * 60)):
        now = t0 + timedelta(minutes=i)
        target = 21.0 if 6 <= (i // 60) % 24 < 23 else 18.0
        out = outdoor if outdoor is not None else 5 + 5 * math.sin(2 * math.pi * i / 1440)
        if temp < target - 0.3:
            heat = True
        elif temp > target + 0.3:
            heat = False
        u = 1.0 if heat else 0.0
        delay = tau_off if tau_off is not None and u < q else tau
        q = u + (q - u) * math.exp(-1 / delay) if delay > 0 else u
        cover = (0.1, 0.5, 0.95)[(i // 1440) % 3]
        signal = sun.signal(now, 45.0, 0.0, cover) or 0.0
        extra = sun_gain * signal + (cooking if 12 <= (i // 60) % 24 < 13 else 0.0)
        temp += ((h - curve * out) * q - k * (temp - out) + extra) / 60
        if i % step == 0:
            reading = round(temp, 1)
            if spike_every and i % spike_every == 0:
                reading += 1.0
            learner.observe(
                now, heat, reading, round(out, 1), False, configured, signal if see_sun else 0.0
            )
    return temp


class ThermalModelTest(unittest.TestCase):
    """The physical room model and its learning."""

    def test_default_before_learning(self) -> None:
        learner = learning.ThermalLearner()
        model = learner.model
        self.assertFalse(model.learned)
        # 60 minutes per degree, as before any learning.
        self.assertAlmostEqual(model.minutes_to_heat(18.0, 21.0, 5.0), 180.0, delta=1)
        # Nothing is known about the cooling yet.
        self.assertIsNone(model.minutes_to_fall(21.0, 20.0, 5.0))
        self.assertIsNone(model.loss_rate(21.0, 5.0))

    def test_learns_heating_loss_and_inertia(self) -> None:
        for h, k, tau in (
            (1.5, 0.04, 60.0),
            (3.0, 0.08, 20.0),
            (1.0, 0.03, 180.0),
            (2.0, 0.05, 0.0),
        ):
            learner = learning.ThermalLearner()
            _room(learner, h=h, k=k, tau=tau, days=3)
            model = learner.model
            self.assertTrue(model.learned)
            self.assertAlmostEqual(model.h, h, delta=0.05 * h)
            self.assertAlmostEqual(model.k, k, delta=0.1 * k)
            self.assertEqual(model.tau, tau)

    def test_learns_a_faster_warming_than_cooling(self) -> None:
        """Radiators that warm in 15 minutes and give their heat for 45, an
        underfloor heating 120 / 360: the pair is learned, and predicts better
        than one inertia both ways would."""
        for h, k, tau, tau_off, days in ((2.8, 0.07, 15.0, 45.0, 3), (1.6, 0.04, 120.0, 360.0, 12)):
            learner = learning.ThermalLearner()
            _room(learner, h=h, k=k, tau=tau, tau_off=tau_off, days=days)
            model = learner.model
            # A pair (here the heating state is seen every 5 minutes, a little
            # late: the radiators come out as 10 / 30).
            self.assertIsNotNone(model.tau_off)
            self.assertGreaterEqual(model.tau_off, 3 * model.tau)
            self.assertLessEqual(abs(model.tau - tau), 5.0 if tau < 60 else 0.0)
            best_single = min(
                (f for f in learner.fits if f.tau_off is None), key=lambda f: f.error / f.weight
            )
            chosen = next(f for f in learner.fits if f.pair == (model.tau, model.tau_off))
            self.assertLess(chosen.error / chosen.weight, best_single.error / best_single.weight)

    def test_the_cooling_inertia_in_the_predictions(self) -> None:
        """After a stop the heat fades with τ_off: the room keeps rising longer
        than with τ alone; while heating, τ is the one that counts."""
        fast = learning.ThermalModel(h=2.8, k=0.07, tau=15.0, learned=True)
        pair = learning.ThermalModel(h=2.8, k=0.07, tau=15.0, tau_off=45.0, learned=True)
        self.assertGreater(pair.extreme(20.0, 5.0, 1.0, False), fast.extreme(20.0, 5.0, 1.0, False))
        self.assertEqual(
            pair.minutes_to_heat(18.0, 21.0, 5.0, 0.0), fast.minutes_to_heat(18.0, 21.0, 5.0, 0.0)
        )
        # q rises with τ and falls with τ_off.
        self.assertAlmostEqual(learning._q_after(0.0, 1.0, 15.0, 15.0, 45.0)[0], 1 - math.exp(-1))
        self.assertAlmostEqual(learning._q_after(1.0, 0.0, 45.0, 15.0, 45.0)[0], math.exp(-1))

    def test_learns_an_inertia_longer_than_four_hours(self) -> None:
        """Underfloor heating in a screed (6 hours): learned, not stopped at 4 hours."""
        for tau in (360.0, 720.0):
            learner = learning.ThermalLearner()
            _room(learner, h=1.0, k=0.03, tau=tau, days=12)
            model = learner.model
            self.assertTrue(model.learned)
            self.assertGreater(model.tau, 240.0, tau)

    def test_learning_saved_with_fewer_candidates_is_kept(self) -> None:
        """Saved with fewer candidates (2.6.4: the ten up to 4 hours, data version 7):
        each one kept by its inertia, the others added, and chosen only once they
        learned a week of stretches."""
        learner = learning.ThermalLearner()
        _room(learner, h=1.5, k=0.04, tau=180.0, days=3)
        saved = learner.as_dict()
        old_grid = (0.0, 10.0, 20.0, 30.0, 45.0, 60.0, 90.0, 120.0, 180.0, 240.0)
        saved["version"] = 7
        saved["fits"] = [
            item[:19] + item[-1:]
            for item in saved["fits"]
            if item[0] in old_grid and item[19] == item[0]
        ]
        self.assertEqual(len(saved["fits"]), 10)
        again = learning.ThermalLearner.from_dict(json.loads(json.dumps(saved)))
        self.assertEqual([f.pair for f in again.fits], list(learning.CANDIDATES))
        kept = {f.pair: f.windows for f in again.fits}
        self.assertGreater(kept[(180.0, 180.0)], 0)
        self.assertEqual(kept[(150.0, 150.0)], 0)
        self.assertEqual(kept[(120.0, 360.0)], 0)
        self.assertTrue(again.learned)
        self.assertEqual(again.model.tau, learner.model.tau)
        self.assertAlmostEqual(again.model.h, learner.model.h)
        # The added ones are not judged on a few stretches.
        _room(again, h=1.5, k=0.04, tau=180.0, days=1)
        self.assertLessEqual(again.model.tau, 240.0)

    def test_learned_within_a_day(self) -> None:
        learner = learning.ThermalLearner()
        _room(learner, days=1)
        self.assertTrue(learner.model.learned)

    def test_physical_extrapolation_to_the_cold(self) -> None:
        learner = learning.ThermalLearner()
        _room(learner, h=1.5, k=0.04, tau=90.0, days=4)
        true = learning.ThermalModel(h=1.5, k=0.04, tau=90.0, learned=True)
        for out in (10.0, 0.0, -10.0):
            learned = learner.model.minutes_to_heat(18.0, 21.0, out)
            expected = true.minutes_to_heat(18.0, 21.0, out)
            # At −10 °C the room barely gains (1.5 − 0.04 × 29.5 = 0.32 °C/h): a
            # small error of the numbers is a larger one in minutes, so 10 %.
            self.assertAlmostEqual(learned, expected, delta=0.1 * expected)
        # No weather curve in this room: it is learned as (almost) zero.
        self.assertAlmostEqual(learner.model.c, 0.0, delta=0.005)
        # A target above what the heating can hold is never reached.
        self.assertIsNone(true.minutes_to_heat(18.0, 60.0, -10.0))

    def test_weather_curve_is_learned(self) -> None:
        # The heating gives 0.05 °C/h more for each °C colder outdoors.
        learner = learning.ThermalLearner()
        _room(learner, h=1.5, k=0.04, tau=30.0, days=6, curve=0.05)
        model = learner.model
        self.assertAlmostEqual(model.c, 0.05, delta=0.01)
        self.assertAlmostEqual(model.h, 1.5, delta=0.05)
        true = learning.ThermalModel(h=1.5, k=0.04, c=0.05, tau=30.0, learned=True)
        for out in (10.0, 0.0, -10.0):
            expected = true.minutes_to_heat(18.0, 21.0, out)
            self.assertAlmostEqual(
                model.minutes_to_heat(18.0, 21.0, out), expected, delta=0.1 * expected
            )

    def test_no_curve_without_outdoor_spread(self) -> None:
        # Always 5 °C outdoors: the curve cannot be told from the heating.
        learner = learning.ThermalLearner()
        _room(learner, days=3, outdoor=5.0, curve=0.05)
        self.assertEqual(learner.model.c, 0.0)

    def test_inertia_keeps_warming_after_a_stop(self) -> None:
        model = learning.ThermalModel(h=2.0, k=0.04, tau=90.0, learned=True)
        # Right after heating (all the heat still in the floor) the room still rises.
        later = model.simulate(21.0, 5.0, 1.0, False, 30)
        self.assertGreater(later, 21.0)
        # So it takes longer to fall to 20.5 °C than without inertia.
        none = learning.ThermalModel(h=2.0, k=0.04, tau=0.0, learned=True)
        self.assertGreater(
            model.minutes_to_fall(21.0, 20.5, 5.0, 1.0), none.minutes_to_fall(21.0, 20.5, 5.0, 0.0)
        )
        # A room already heating reaches its target sooner than one starting cold.
        self.assertLess(
            model.minutes_to_heat(20.0, 21.0, 5.0, 1.0), model.minutes_to_heat(20.0, 21.0, 5.0, 0.0)
        )

    def test_disturbances_weigh_less(self) -> None:
        learner = learning.ThermalLearner()
        _room(learner, h=1.5, k=0.04, tau=60.0, days=4, spike_every=360)
        self.assertAlmostEqual(learner.model.h, 1.5, delta=0.15)
        self.assertAlmostEqual(learner.model.k, 0.04, delta=0.008)

    def test_disturbed_stretches_not_used(self) -> None:
        learner = learning.ThermalLearner()
        t0 = datetime(2026, 11, 1, tzinfo=TZ)
        for i in range(0, 600, 5):
            learner.observe(t0 + timedelta(minutes=i), True, 20.0 + i / 600, 5.0, True)
        self.assertEqual(learner.heat_windows, 0.0)

    def test_gap_drops_the_stretch(self) -> None:
        learner = learning.ThermalLearner()
        t0 = datetime(2026, 11, 1, tzinfo=TZ)
        learner.observe(t0, True, 20.0, 5.0)
        self.assertFalse(learner.observe(t0 + timedelta(minutes=45), True, 21.0, 5.0))
        self.assertEqual(learner.heat_windows, 0.0)

    def test_without_outdoor_a_constant_loss(self) -> None:
        learner = learning.ThermalLearner()
        _room(learner, h=1.5, k=0.04, tau=0.0, days=3, outdoor=5.0, configured=False)
        model = learner.model
        self.assertTrue(model.learned and model.constant_loss)
        # At about 20 °C inside and 5 °C outside the loss is 0.04 × 15 = 0.6 °C per hour.
        self.assertAlmostEqual(model.k, 0.6, delta=0.1)

    def test_restore(self) -> None:
        learner = learning.ThermalLearner()
        _room(learner, days=2)
        again = learning.ThermalLearner.from_dict(learner.as_dict())
        self.assertEqual(again.model.h, learner.model.h)
        self.assertEqual(again.model.tau, learner.model.tau)
        self.assertTrue(again.model.learned)
        # Learning of an older version is learned again.
        self.assertFalse(
            learning.ThermalLearner.from_dict({"version": 4, "episodes": []}).model.learned
        )
        broken = learner.as_dict()
        broken["fits"][0][2] = "nan"
        self.assertFalse(learning.ThermalLearner.from_dict(broken).model.learned)

    def test_reset(self) -> None:
        learner = learning.ThermalLearner()
        _room(learner, days=2)
        learner.reset()
        self.assertFalse(learner.model.learned)

    def test_restore_keeps_the_model_and_the_heat_reaching_now(self) -> None:
        import json

        learner = learning.ThermalLearner()
        _room(learner, days=3)
        again = learning.ThermalLearner.from_dict(json.loads(json.dumps(learner.as_dict())))
        a, b = again.model, learner.model
        self.assertEqual((a.h, a.k, a.c, a.tau, a.learned), (b.h, b.k, b.c, b.tau, b.learned))
        self.assertAlmostEqual(again.q, learner.q)

    def test_broken_saved_learning_is_learned_again(self) -> None:
        fits = [learning._Fit(t).as_list() for t in learning.TAU_GRID]
        for data in (
            None,
            {},
            "x",
            {"version": learning.DATA_VERSION, "fits": "x"},
            {"version": learning.DATA_VERSION, "fits": [[1, 2]]},
            {"version": learning.DATA_VERSION, "fits": fits[:-1]},
            {"version": learning.DATA_VERSION, "fits": fits, "heat_windows": "inf"},
            {"version": learning.DATA_VERSION, "fits": fits, "outdoor": [1]},
        ):
            restored = learning.ThermalLearner.from_dict(data)  # type: ignore[arg-type]
            self.assertFalse(restored.learned, data)
            self.assertEqual(restored.model.h, learning.DEFAULT_RATE)

    def test_unreachable_target_and_a_room_that_does_not_fall(self) -> None:
        model = learning.ThermalModel(h=1.0, k=0.05, learned=True)
        # 1 °C/h of heating holds at most 0 + 1 / 0.05 = 20 °C above the outdoors.
        self.assertIsNone(model.minutes_to_heat(18.0, 40.0, 0.0))
        self.assertEqual(model.minutes_to_heat(21.0, 21.0, 0.0), 0.0)
        # Warmer outside than the comfort: the room never falls to it.
        self.assertIsNone(model.minutes_to_fall(21.0, 20.5, 25.0))
        # Not learned: no fall time (the longest optimal stop is used).
        self.assertIsNone(learning.ThermalModel().minutes_to_fall(21.0, 20.0, 0.0))
        # A room that cannot rise at that temperature has no minutes per degree.
        self.assertIsNone(learning.ThermalModel(h=1.0, k=0.1).minutes_per_degree(25.0, 0.0))

    def test_heat_pump_curve_is_negative(self) -> None:
        # A heat pump that gives 0.03 °C/h less for each °C colder outdoors.
        learner = learning.ThermalLearner()
        _room(learner, h=2.0, k=0.04, tau=30.0, days=6, curve=-0.03)
        self.assertAlmostEqual(learner.model.c, -0.03, delta=0.01)

    def test_heating_never_below_zero_and_no_curve_with_a_constant_loss(self) -> None:
        self.assertEqual(learning.ThermalModel(h=1.0, c=0.1).heating(20.0), 0.0)
        model = learning.ThermalModel(h=1.0, k=0.5, c=0.05, constant_loss=True)
        self.assertEqual(model.heating(-10.0), 1.0)
        self.assertEqual(model.rate(20.0, -10.0, 1.0), 0.5)

    def test_only_heating_is_not_enough(self) -> None:
        # Heating and loss cannot be told apart without stretches without heating.
        learner = learning.ThermalLearner()
        t0 = datetime(2026, 11, 1, tzinfo=TZ)
        for i in range(0, 3 * 1440, 5):
            learner.observe(t0 + timedelta(minutes=i), True, 15 + i / 1440, 0.0)
        self.assertFalse(learner.learned)

    def test_unknown_outdoor_in_a_house_that_has_one(self) -> None:
        learner = learning.ThermalLearner()
        t0 = datetime(2026, 11, 1, tzinfo=TZ)
        for i in range(0, 2 * 1440, 5):
            learner.observe(t0 + timedelta(minutes=i), (i // 60) % 2 == 0, 20.0, None)
        self.assertEqual(learner.heat_windows, 0.0)
        self.assertEqual(learner.idle_windows, 0.0)

    def test_one_wild_reading_barely_moves_the_model(self) -> None:
        learner = learning.ThermalLearner()
        _room(learner, days=3)
        h = learner.model.h
        end = datetime(2026, 11, 4, tzinfo=TZ)
        learner.observe(end + timedelta(minutes=5), True, 85.0, 5.0)
        learner.observe(end + timedelta(minutes=35), True, 21.0, 5.0)
        self.assertAlmostEqual(learner.model.h, h, delta=0.1 * h)

    def test_the_clock_going_back_is_ignored(self) -> None:
        learner = learning.ThermalLearner()
        t0 = datetime(2026, 11, 1, tzinfo=TZ)
        learner.observe(t0, True, 20.0, 5.0)
        self.assertFalse(learner.observe(t0 - timedelta(minutes=5), True, 20.5, 5.0))


class StretchTest(unittest.TestCase):
    """Which 30-minute stretches the learning uses."""

    T0 = datetime(2026, 11, 1, 12, 0, tzinfo=UTC)

    def feed(self, learner, minutes, **kw) -> list[bool]:
        """Readings at the given minutes (heating on, 20 °C rising 0.1 °C each, 5 °C out)."""
        out = []
        for i, m in enumerate(minutes):
            args = {"heating": True, "current": 20.0 + 0.1 * i, "outdoor": 5.0, **kw}
            out.append(learner.observe(self.T0 + timedelta(minutes=m), **args))
        return out

    def test_a_whole_stretch_is_learned_at_30_minutes(self) -> None:
        learner = learning.ThermalLearner()
        self.assertEqual(self.feed(learner, [0, 10, 20, 30]), [False, False, False, True])
        # All of it with the heating on (no inertia yet): a heating stretch.
        self.assertEqual((learner.heat_windows, learner.idle_windows), (1.0, 0.0))

    def test_readings_20_minutes_apart_are_still_one_stretch(self) -> None:
        learner = learning.ThermalLearner()
        self.assertEqual(self.feed(learner, [0, 20, 40]), [False, False, True])
        # 21 minutes apart: the stretch starts again from the later reading.
        learner = learning.ThermalLearner()
        self.assertEqual(self.feed(learner, [0, 21, 41, 51]), [False, False, False, True])

    def test_unknown_sun_in_daylight_is_not_used(self) -> None:
        learner = learning.ThermalLearner()
        self.assertEqual(self.feed(learner, [0, 10, 20, 30], sun=None), [False] * 4)
        self.assertEqual(learner.heat_windows, 0.0)

    def test_unknown_room_temperature_drops_the_stretch(self) -> None:
        learner = learning.ThermalLearner()
        self.feed(learner, [0, 10])
        self.assertFalse(learner.observe(self.T0 + timedelta(minutes=20), True, None, 5.0))
        # It starts again with the next reading: 30 minutes from it.
        self.assertEqual(self.feed(learner, [25, 35, 45, 55]), [False, False, False, True])

    def test_two_readings_at_the_same_moment(self) -> None:
        learner = learning.ThermalLearner()
        self.feed(learner, [0, 10])
        self.assertFalse(learner.observe(self.T0 + timedelta(minutes=10), True, 20.5, 5.0))
        self.assertEqual(self.feed(learner, [20, 30]), [False, True])


class SunTest(unittest.TestCase):
    """The sun signal and the learned sun gain."""

    def test_elevation(self) -> None:
        # Solar noon at the equator on an equinox: the sun is (almost) overhead.
        noon = datetime(2026, 3, 20, 12, 7, tzinfo=UTC)
        self.assertGreater(sun.sin_elevation(noon, 0.0, 0.0), 0.999)
        # 45° N at the winter solstice, noon: 90 − 45 − 23.44 = 21.6°.
        winter = datetime(2026, 12, 21, 12, 2, tzinfo=UTC)
        degrees = math.degrees(math.asin(sun.sin_elevation(winter, 45.0, 0.0)))
        self.assertAlmostEqual(degrees, 21.6, delta=0.3)
        # Bucharest (26.1° E): noon is about 1 h 44 min earlier in UTC; at
        # midnight UTC the sun is down.
        self.assertLess(sun.sin_elevation(datetime(2026, 11, 3, tzinfo=UTC), 44.4, 26.1), 0)

    def test_solar_noon_in_bucharest(self) -> None:
        """The highest sun of the day at 44.43° N, 26.10° E, minute by minute.

        Solar noon (UTC) = 12:00 − 4 min × 26.10 − the equation of time
        (about −1.6 min on 21 June, +16.4 min on 3 November): 10:17 and 09:59.
        The highest elevation is 90° − 44.43° + the declination (+23.44° on
        21 June, −15.2° on 3 November): 69.0° and 30.4°.
        """
        for day, noon, elevation in (
            (datetime(2026, 6, 21, tzinfo=UTC), (10, 17), 69.0),
            (datetime(2026, 11, 3, tzinfo=UTC), (9, 59), 30.4),
        ):
            best = max(
                range(6 * 60, 14 * 60),
                key=lambda m, d=day: sun.sin_elevation(d + timedelta(minutes=m), 44.43, 26.10),
            )
            self.assertLessEqual(abs(best - (noon[0] * 60 + noon[1])), 2, day)
            top = sun.sin_elevation(day + timedelta(minutes=best), 44.43, 26.10)
            self.assertAlmostEqual(math.degrees(math.asin(top)), elevation, delta=0.4)

    def test_clouds_of_each_condition(self) -> None:
        # Rain, snow, fog and storms: a closed sky; clear: almost none; windy says nothing.
        for condition in (
            "fog",
            "rainy",
            "pouring",
            "snowy",
            "snowy-rainy",
            "hail",
            "lightning",
            "lightning-rainy",
            "exceptional",
        ):
            self.assertEqual(sun.cover_of(None, condition), 1.0, condition)
        self.assertEqual(sun.cover_of(None, "sunny"), 0.1)
        self.assertEqual(sun.cover_of(None, "clear-night"), 0.1)
        self.assertEqual(sun.cover_of(None, "windy"), 0.5)
        self.assertEqual(sun.cover_of(None, "windy-variant"), 0.7)
        # A closed sky lets a quarter of the light through, half-covered most of it:
        # 1 − 0.75 × 0.5^3.4 = 0.929.
        self.assertAlmostEqual(sun.cloud_factor(1.0), 0.25)
        self.assertAlmostEqual(sun.cloud_factor(0.5), 0.929, delta=0.001)
        self.assertEqual(sun.cloud_factor(2.0), 0.25)

    def test_signal_and_clouds(self) -> None:
        noon = datetime(2026, 11, 3, 10, 20, tzinfo=UTC)
        clear = sun.signal(noon, 44.4, 26.1, 0.0)
        self.assertAlmostEqual(sun.signal(noon, 44.4, 26.1, 1.0), clear * 0.25)
        # Unknown clouds: unknown in daylight, 0 at night.
        self.assertIsNone(sun.signal(noon, 44.4, 26.1, None))
        night = datetime(2026, 11, 3, 22, 0, tzinfo=UTC)
        self.assertEqual(sun.signal(night, 44.4, 26.1, None), 0.0)
        # The cloud coverage in % first, then the condition, else unknown.
        self.assertEqual(sun.cover_of(40, "sunny"), 0.4)
        self.assertEqual(sun.cover_of(None, "cloudy"), 0.9)
        self.assertEqual(sun.cover_of("unknown", "partlycloudy"), 0.5)
        self.assertIsNone(sun.cover_of(None, "nothing"))
        self.assertEqual(sun.cover_of(150, None), 1.0)

    def test_sun_gain_is_learned(self) -> None:
        learner = learning.ThermalLearner()
        _room(learner, h=1.5, k=0.04, tau=30.0, days=9, sun_gain=2.0)
        model = learner.model
        self.assertAlmostEqual(model.s, 2.0, delta=0.2)
        self.assertAlmostEqual(model.h, 1.5, delta=0.1)
        self.assertAlmostEqual(model.k, 0.04, delta=0.006)
        # The prediction with the sun is the one of the true room.
        true = learning.ThermalModel(h=1.5, k=0.04, s=2.0, tau=30.0, learned=True)
        bright = lambda _minute: 0.4
        self.assertAlmostEqual(
            model.simulate(20.0, 5.0, 0.0, False, 120, bright),
            true.simulate(20.0, 5.0, 0.0, False, 120, bright),
            delta=0.1,
        )
        # A weak sun (0.2 °C/h against a loss of 0.04 × 16 = 0.64) slows the
        # cooling down; a strong one (0.8 °C/h) stops it.
        weak = lambda _minute: 0.1
        self.assertGreater(
            true.minutes_to_fall(21.0, 20.5, 5.0, 0.0, weak), true.minutes_to_fall(21.0, 20.5, 5.0)
        )
        self.assertIsNone(true.minutes_to_fall(21.0, 20.5, 5.0, 0.0, bright))

    def test_no_sun_gain_without_sun(self) -> None:
        for kwargs in ({}, {"cooking": 1.0}, {"sun_gain": 2.0, "see_sun": False}):
            learner = learning.ThermalLearner()
            _room(learner, h=1.5, k=0.04, tau=30.0, days=9, **kwargs)
            self.assertEqual(learner.model.s, 0.0, kwargs)

    def test_unknown_sun_is_not_learned(self) -> None:
        learner = learning.ThermalLearner()
        t0 = datetime(2026, 11, 1, tzinfo=TZ)
        for i in range(0, 600, 5):
            learner.observe(t0 + timedelta(minutes=i), True, 20.0 + i / 600, 5.0, sun=None)
        self.assertEqual(learner.heat_windows, 0.0)

    def test_learning_of_version_6_is_kept(self) -> None:
        learner = learning.ThermalLearner()
        _room(learner, days=2)
        data = learner.as_dict()
        # Version 6 had only candidates with one inertia, and no sun sums.
        old = {
            "version": 6,
            **{
                key: data[key]
                for key in ("constant_loss", "heat_windows", "idle_windows", "outdoor")
            },
            "fits": [item[:14] + item[-1:] for item in data["fits"] if item[19] == item[0]],
        }
        again = learning.ThermalLearner.from_dict(old)
        self.assertTrue(again.model.learned)
        self.assertAlmostEqual(again.model.h, learner.model.h, places=3)
        self.assertEqual(again.model.s, 0.0)
        bad = {**data, "version": 6}  # a version 6 with more fields: not kept
        self.assertFalse(learning.ThermalLearner.from_dict(bad).model.learned)


class LearningSumsTest(unittest.TestCase):
    """The sums behind the model, checked number by number."""

    T0 = datetime(2026, 11, 1, tzinfo=TZ)

    def test_old_stretches_weigh_half_after_seven_days(self) -> None:
        # 7 days of stretches of 30 minutes: 336 of them.
        self.assertAlmostEqual(learning.FORGET ** (7 * 24 * 2), 0.5, places=12)

    def test_the_mean_outdoor_temperature_is_weighted_by_time(self) -> None:
        learner = learning.ThermalLearner()
        # 0 °C, then 10 °C after 10 minutes (mean 5 for 10 minutes), then still
        # 10 °C 20 minutes later (10 for 20 minutes).
        for minute, out in ((0, 0.0), (10, 10.0), (30, 10.0)):
            learner.observe(self.T0 + timedelta(minutes=minute), False, 20.0, out)
        # Forgotten by the time that passed: FORGET is per stretch of 30 minutes.
        f = learning.FORGET ** (20 / learning.WINDOW_MINUTES)
        total = f * (5.0 * 10 / 60) + 10.0 * 20 / 60
        weight = f * (10 / 60) + 20 / 60
        self.assertAlmostEqual(learner.outdoor_sum, total, places=12)
        self.assertAlmostEqual(learner.outdoor_weight, weight, places=12)
        self.assertAlmostEqual(learner.model.outdoor_mean, total / weight, places=12)
        # Kept and read back.
        again = learning.ThermalLearner.from_dict(learner.as_dict())
        self.assertAlmostEqual(again.model.outdoor_mean, total / weight, places=12)

    def test_the_mean_outdoor_temperature_forgets_by_time(self) -> None:
        """Fed every minute or every 5 minutes, the mean forgets at the same pace
        (a week ago weighs half): 20 °C for 7 days, then 0 °C for 7 days."""
        means = []
        for every in (1, 5):
            learner = learning.ThermalLearner()
            for minute in range(0, 14 * 1440 + 1, every):
                out = 20.0 if minute < 7 * 1440 else 0.0
                learner.observe(self.T0 + timedelta(minutes=minute), False, 20.0, out)
            means.append(learner.model.outdoor_mean)
        # The older week weighs half of the newer one, minute by minute: its
        # share is (1/2 − 1/4) / (1 − 1/4) = 1/3 of the weight, so 20 / 3 °C.
        self.assertAlmostEqual(means[0], means[1], delta=0.01)
        self.assertAlmostEqual(means[0], 20 / 3, delta=0.05)

    def test_no_mean_without_the_outdoor_temperature(self) -> None:
        learner = learning.ThermalLearner()
        for minute, out in ((0, 4.0), (10, None), (20, 6.0)):
            learner.observe(self.T0 + timedelta(minutes=minute), False, 20.0, out)
        self.assertEqual(learner.outdoor_weight, 0.0)
        self.assertIsNone(learner.model.outdoor_mean)

    def _stretch(self, learner, start: int, heated_minutes: int) -> bool:
        """A stretch of 30 minutes, one observation a minute, heating for the
        first ``heated_minutes``; True when it was learned."""
        learned = False
        for minute in range(31):
            now = self.T0 + timedelta(minutes=start + minute)
            learned = (
                learner.observe(now, minute < heated_minutes, 20.0 + minute / 100, 5.0) or learned
            )
        return learned

    def test_heated_and_idle_stretches_at_their_limits(self) -> None:
        learner = learning.ThermalLearner()
        # Heating half of the time: a heated stretch (q ≥ 0.5).
        self.assertTrue(self._stretch(learner, 0, 15))
        self.assertEqual((learner.heat_windows, learner.idle_windows), (1.0, 0.0))
        # A fifth of the time: an idle one (q ≤ 0.2); the first one is forgotten a little.
        self.assertTrue(self._stretch(learner, 30, 6))
        f = learning.FORGET
        self.assertEqual((learner.heat_windows, learner.idle_windows), (f, 1.0))
        # In between: neither.
        self.assertTrue(self._stretch(learner, 60, 9))
        self.assertEqual((learner.heat_windows, learner.idle_windows), (f * f, f))

    def test_a_new_fit_starts_from_nothing(self) -> None:
        fit = learning._Fit(tau=30.0)
        # τ, the sums at 0, τ_off (the same as τ), no stretches.
        self.assertEqual(fit.as_list(), [30.0] + [0.0] * 18 + [30.0, 0.0])
        self.assertEqual((fit.q_area, fit.q_out_area), (0.0, 0.0))
        # With nothing learned, the small pull gives the default: 1 °C per hour, no loss.
        self.assertEqual(fit.solve(), (learning.DEFAULT_RATE, 0.0, 0.0, 0.0))
        self.assertEqual(learning.ThermalModel().minutes_per_degree(20.0, 5.0), 60.0)

    def test_the_sun_must_be_clear_of_the_noise(self) -> None:
        fit = learning._Fit(tau=0.0)
        fit.error, fit.weight = 4.0, 1.0
        matrix = [[1.0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 1.0]]
        use = [0, 3]
        # Variance of the gain: the usual squared error (4) times its element of
        # the inverse (1 / (1 + ridge)); it must be 5 standard errors from 0.
        limit = learning.SUN_T_MIN * math.sqrt(4.0 / 1.0 * (1.0 / (1.0 + learning.RIDGE)))
        self.assertTrue(fit._sun_seen(matrix, use, limit))
        self.assertFalse(fit._sun_seen(matrix, use, limit * 0.999))
        self.assertFalse(fit._sun_seen(matrix, use, -limit * 2))
        # A tiny error: a small gain is clear; none is not.
        fit.error = 1e-6
        self.assertTrue(fit._sun_seen(matrix, use, 0.5))
        self.assertFalse(fit._sun_seen(matrix, use, 0.0))
        # Without any error the gain cannot be judged.
        fit.error = 0.0
        self.assertFalse(fit._sun_seen(matrix, use, 1.0))
        # Nothing learned yet, or a weight below one stretch.
        fit.error, fit.weight = 1e-6, 0.0
        self.assertFalse(fit._sun_seen(matrix, use, 1.0))
        fit.weight = 0.5
        self.assertTrue(fit._sun_seen(matrix, use, 1.0))
        # The sums cannot be solved: not seen.
        singular = [[1.0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, -learning.RIDGE]]
        self.assertFalse(fit._sun_seen(singular, use, 1.0))
        # The other unknowns count: with the loss as well, the variance is the same
        # here (no link between them), so the same limit.
        fit.error, fit.weight = 4.0, 1.0
        both = [[1.0, 0, 0, 0], [0, 1.0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 1.0]]
        self.assertTrue(fit._sun_seen(both, [0, 1, 3], limit))
        self.assertFalse(fit._sun_seen(both, [0, 1, 3], limit * 0.999))
        # Heating and sun seen together: the sun is less certain. The element of
        # the inverse of [[2 + r, 1], [1, 2 + r]] for the sun is (2 + r) / ((2 + r)² − 1).
        linked = [[2.0, 0, 0, 1.0], [0, 0, 0, 0], [0, 0, 0, 0], [1.0, 0, 0, 2.0]]
        d = 2.0 + learning.RIDGE
        wider = learning.SUN_T_MIN * math.sqrt(4.0 * d / (d * d - 1.0))
        self.assertTrue(fit._sun_seen(linked, use, wider * 1.0001))
        self.assertFalse(fit._sun_seen(linked, use, wider * 0.999))


class ExpectedOutdoorTest(unittest.TestCase):
    """The outdoor temperature expected during an optimal start / stop."""

    NOW = datetime(2026, 1, 10, 4, 20, tzinfo=UTC)

    def hourly(self, *values: float) -> list:
        # Forecast hours from 04:00 on.
        base = datetime(2026, 1, 10, 4, 0, tzinfo=UTC)
        return [(base + timedelta(hours=i), v) for i, v in enumerate(values)]

    def test_time_weighted_mean(self) -> None:
        # 05:30-07:00: half an hour at -2 (05:00), an hour at -6 (06:00).
        value, source = outdoor.expected_outdoor(
            self.NOW,
            datetime(2026, 1, 10, 5, 30, tzinfo=UTC),
            datetime(2026, 1, 10, 7, 0, tzinfo=UTC),
            1.0,
            self.hourly(0.0, -2.0, -6.0, -3.0),
        )
        self.assertEqual(source, "forecast")
        self.assertAlmostEqual(value, (-2 * 30 + -6 * 60) / 90, places=2)

    def test_measured_value_until_the_next_forecast_hour(self) -> None:
        # 04:20-05:20: 40 minutes at the measured 1.0, 20 at -2 (05:00).
        value, _ = outdoor.expected_outdoor(
            self.NOW,
            self.NOW,
            self.NOW + timedelta(hours=1),
            1.0,
            self.hourly(0.0, -2.0, -6.0),
        )
        self.assertAlmostEqual(value, (1.0 * 40 - 2.0 * 20) / 60, places=2)

    def test_start_in_the_past_counts_from_now(self) -> None:
        value, _ = outdoor.expected_outdoor(
            self.NOW,
            self.NOW - timedelta(hours=2),
            self.NOW + timedelta(minutes=50),
            1.0,
            self.hourly(0.0, -2.0),
        )
        self.assertAlmostEqual(value, (1.0 * 40 - 2.0 * 10) / 50, places=2)

    def test_without_a_covering_forecast_the_value_of_now(self) -> None:
        end = datetime(2026, 1, 10, 9, 0, tzinfo=UTC)
        self.assertEqual(
            outdoor.expected_outdoor(self.NOW, self.NOW, end, 1.5, self.hourly(0.0, -2.0)),
            (1.5, "now"),
        )
        self.assertEqual(outdoor.expected_outdoor(self.NOW, self.NOW, end, 1.5, []), (1.5, "now"))
        # An old forecast is not used.
        old = [(self.NOW - timedelta(hours=3), -9.0), (self.NOW - timedelta(hours=2), -9.0)]
        self.assertEqual(
            outdoor.expected_outdoor(
                self.NOW, self.NOW, self.NOW + timedelta(minutes=10), 1.5, old
            ),
            (1.5, "now"),
        )

    def test_only_the_measured_value_before_the_next_forecast_hour(self) -> None:
        self.assertEqual(
            outdoor.expected_outdoor(
                self.NOW, self.NOW, self.NOW + timedelta(minutes=30), 1.5, self.hourly(0.0, -2.0)
            ),
            (1.5, "now"),
        )

    def test_unknown_measured_value_uses_the_forecast(self) -> None:
        value, source = outdoor.expected_outdoor(
            self.NOW, self.NOW, self.NOW + timedelta(minutes=50), None, self.hourly(0.0, -2.0)
        )
        self.assertEqual(source, "forecast")
        self.assertAlmostEqual(value, (0.0 * 40 - 2.0 * 10) / 50, places=2)
