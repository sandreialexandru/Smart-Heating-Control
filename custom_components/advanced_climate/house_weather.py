"""The outdoor temperature, the forecast, the sun and the energy adjustments of the house."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any

from homeassistant.core import (
    State,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from . import sun as sun_signal
from .const import (
    CONF_COMP_BELOW,
    CONF_COMP_ENABLED,
    CONF_COMP_OFFSET,
    CONF_CUTOFF_AVG_HOURS,
    CONF_CUTOFF_ENABLED,
    CONF_CUTOFF_HYSTERESIS,
    CONF_CUTOFF_TEMP,
    CONF_FORECAST_ENABLED,
    CONF_FORECAST_HOURS,
    CONF_OPTIMAL_START,
    CONF_OPTIMAL_STOP,
    CONF_OUTDOOR_SENSOR,
    CONF_PRICE_HIGH,
    CONF_PRICE_HIGH_ENTITY,
    CONF_PRICE_HIGH_OFFSET,
    CONF_PRICE_LOW,
    CONF_PRICE_LOW_ENTITY,
    CONF_PRICE_LOW_OFFSET,
    CONF_PRICE_SENSOR,
    CONF_PV_OFFSET,
    CONF_PV_SENSOR,
    CONF_PV_THRESHOLD,
    CONF_SEASON_DAYS,
    CONF_SEASON_END,
    CONF_SEASON_MODE,
    CONF_SEASON_START,
    CONF_SEASON_TEMP,
    CONF_TEMP_UNIT,
    CONF_WEATHER,
    CONF_WINDOW_IGNORE_ABOVE,
    SEASON_AUTO,
)
from .outdoor import expected_outdoor
from .util import (
    CELSIUS,
    FAHRENHEIT,
    call_service,
    float_attr,
    float_state,
    from_iso,
    is_fahrenheit,
    system_unit,
    temp_state,
    to_celsius,
    valid,
)

_LOGGER = logging.getLogger(__name__.rsplit(".", 1)[0] + ".house")


class HouseWeather:
    """The outdoor temperature, the forecast, the sun and the energy adjustments of the house."""

    # ------------------------------------------------------------------
    # Weather, season and energy
    # ------------------------------------------------------------------
    def outdoor_temperature(self) -> float | None:
        """Return the current outdoor temperature."""
        sensor = self.options.get(CONF_OUTDOOR_SENSOR)
        if sensor:
            value = temp_state(self.hass, sensor, self.unit)
            if value is not None:
                return value
        weather = self.options.get(CONF_WEATHER)
        if weather:
            state = self.hass.states.get(weather)
            return to_celsius(float_attr(state, "temperature"), self._weather_unit(state))
        return None

    @property
    def outdoor_now(self) -> float | None:
        """Latest outdoor temperature, None when unknown (or older than the window)."""
        return self.outdoor.latest(dt_util.utcnow())

    @property
    def outdoor_configured(self) -> bool:
        """An outdoor temperature sensor or a weather entity is set for the house."""
        return bool(self.options.get(CONF_OUTDOOR_SENSOR) or self.options.get(CONF_WEATHER))

    def _weather_unit(self, state: State | None) -> str:
        """Temperature unit of the weather entity."""
        unit = state.attributes.get("temperature_unit") if state is not None else None
        return str(unit) if unit else system_unit(self.hass)

    @property
    def unit(self) -> str:
        """Temperature unit of this house for the user (°C or °F)."""
        return FAHRENHEIT if is_fahrenheit(self.options.get(CONF_TEMP_UNIT)) else CELSIUS

    def _sample_outdoor(self) -> None:
        """Record the current outdoor temperature."""
        value = self.outdoor_temperature()
        if value is not None:
            self.outdoor.add(dt_util.utcnow(), value)

    def _update_weather(self, now: datetime) -> None:
        """Update the outdoor cutoff and the heating season."""
        opts = self.options
        average = self.outdoor.average(now, self.average_hours)
        self.outdoor.update_cutoff(
            average, float(opts[CONF_CUTOFF_TEMP]), float(opts[CONF_CUTOFF_HYSTERESIS])
        )
        self.outdoor.update_forecast_cutoff(
            self.forecast_mean if opts[CONF_CUTOFF_ENABLED] else None,
            float(opts[CONF_CUTOFF_TEMP]),
            float(opts[CONF_CUTOFF_HYSTERESIS]),
        )
        self.outdoor.update_season(
            dt_util.as_local(now).date(),
            opts[CONF_SEASON_MODE],
            str(opts[CONF_SEASON_START]),
            str(opts[CONF_SEASON_END]),
            int(opts[CONF_SEASON_DAYS]),
            float(opts[CONF_SEASON_TEMP]),
        )

    @property
    def outdoor_average(self) -> float | None:
        """Outdoor average used by the cutoff."""
        return self.outdoor.average(dt_util.utcnow(), self.average_hours)

    @property
    def average_hours(self) -> float:
        """Averaging time of the outdoor temperature (at least 1 hour)."""
        return max(1.0, float(self.options[CONF_CUTOFF_AVG_HOURS]))

    @property
    def forecast_mean(self) -> float | None:
        """Mean outdoor temperature forecast for the next forecast hours (None without one).

        Used only with "Use the forecast" on. Each hourly value holds for its
        hour; until the next forecast hour the measured temperature is used.
        """
        opts = self.options
        if not (opts.get(CONF_WEATHER) and opts[CONF_FORECAST_ENABLED] and self.hourly_forecast):
            return None
        now = dt_util.utcnow()
        end = now + timedelta(hours=float(opts[CONF_FORECAST_HOURS]))
        mean, source = expected_outdoor(now, now, end, self.outdoor_now, self.hourly_forecast)
        return mean if source == "forecast" else None

    @property
    def cutoff_reason(self) -> str | None:
        """Why the heating is off because it is warm outside, or why it may run.

        Only means are used, no single forecast hour.
        ``measured``: the measured average reached the threshold (heating off
        until it falls to threshold − hysteresis);
        ``forecast_warm``: the measured average is below the threshold but the
        forecast mean of the next forecast hours reached it (heating off
        earlier, until that mean falls to threshold − hysteresis);
        ``forecast_cold``: the measured average keeps the heating off but the
        forecast mean is at or below threshold − hysteresis (heating may run);
        None: heating may run.
        """
        opts = self.options
        if not opts[CONF_CUTOFF_ENABLED]:
            return None
        threshold = float(opts[CONF_CUTOFF_TEMP])
        resume = threshold - float(opts[CONF_CUTOFF_HYSTERESIS])
        mean = self.forecast_mean
        # An unknown outdoor temperature does not cut the heating off.
        if self.outdoor_average is not None and self.outdoor.cutoff_active:
            return "forecast_cold" if mean is not None and mean <= resume else "measured"
        if mean is not None and self.outdoor.forecast_cutoff_active:
            return "forecast_warm"
        return None

    @property
    def cutoff_active(self) -> bool:
        """Return True when heating is cut off by warm weather."""
        return self.cutoff_reason in ("measured", "forecast_warm")

    @property
    def forecast_cutoff(self) -> bool:
        """The heating is off earlier because the forecast mean is warm."""
        return self.cutoff_reason == "forecast_warm"

    @property
    def season_active(self) -> bool:
        """Return True inside the heating season.

        The automatic season needs an outdoor temperature: without a sensor or
        a weather entity it counts as always on (it can never stay off).
        """
        if self.options[CONF_SEASON_MODE] == SEASON_AUTO and not self.outdoor_configured:
            return True
        return self.outdoor.season_active

    def _forecast_needed(self) -> bool:
        """The hourly forecast is read for the cutoff or an optimal start / stop."""
        if not self.options.get(CONF_WEATHER):
            return False
        return bool(self.options[CONF_FORECAST_ENABLED]) or any(
            room.config.get(CONF_OPTIMAL_START) or room.config.get(CONF_OPTIMAL_STOP)
            for room in self.rooms.values()
        )

    async def _async_refresh_forecast(self, _now: datetime | None = None) -> None:
        """Read the hourly forecast; on the timer, apply it right away."""
        await self._async_read_forecast()
        if _now is not None:
            # The forecast decides the cutoff and the optimal start / stop.
            await self.async_evaluate()

    async def _async_read_forecast(self) -> None:
        """Read the hourly forecast: for the cutoff and the optimal start / stop."""
        weather = self.options.get(CONF_WEATHER)
        if not weather or not self._forecast_needed():
            self.hourly_forecast = []
            self.hourly_cover = []
            return
        try:
            response = await call_service(
                self.hass,
                "weather",
                "get_forecasts",
                {"type": "hourly"},
                target={"entity_id": weather},
                return_response=True,
            )
        except (HomeAssistantError, ValueError) as err:
            _LOGGER.debug("Forecast not available: %s", err)
            self.hourly_forecast = []
            self.hourly_cover = []
            return
        forecast = ((response or {}).get(weather) or {}).get("forecast") or []
        unit = self._weather_unit(self.hass.states.get(weather))
        hourly: list[tuple[datetime, float]] = []
        cover: list[tuple[datetime, float]] = []
        for item in forecast:
            moment = from_iso(item.get("datetime"))
            if moment is None:
                continue
            sky = sun_signal.cover_of(item.get("cloud_coverage"), item.get("condition"))
            if sky is not None:
                cover.append((dt_util.as_utc(moment), sky))
            temp = item.get("temperature")
            if temp is None:
                continue
            try:
                value = float(to_celsius(float(temp), unit))
            except (TypeError, ValueError):
                continue
            hourly.append((dt_util.as_utc(moment), value))
        self.hourly_forecast = sorted(hourly)
        self.hourly_cover = sorted(cover)

    @property
    def cloud_cover_now(self) -> float | None:
        """Cloud cover of now (0 … 1) from the weather entity; None without one."""
        weather = self.options.get(CONF_WEATHER)
        state = self.hass.states.get(weather) if weather else None
        if not valid(state):
            return None
        assert state is not None
        return sun_signal.cover_of(state.attributes.get("cloud_coverage"), state.state)

    @property
    def sun_now(self) -> float | None:
        """The sun signal of now, for the learning (``sun.py``).

        0 without a weather entity (the sun gain is not learned: the clouds
        are not known); None in daylight while the clouds are unknown.
        """
        if not self.options.get(CONF_WEATHER):
            return 0.0
        return sun_signal.signal(
            dt_util.utcnow(),
            self.hass.config.latitude,
            self.hass.config.longitude,
            self.cloud_cover_now,
        )

    def sun_ahead(self, start: datetime) -> Callable[[float], float] | None:
        """The sun signal ``minute`` minutes after ``start``, for the predictions.

        The cloud cover is the one of the hourly forecast for that hour, else
        the one of now; with neither, no sun is counted. None without a
        weather entity.
        """
        if not self.options.get(CONF_WEATHER):
            return None
        start = dt_util.as_utc(start)
        now_cover = self.cloud_cover_now
        hourly = list(self.hourly_cover)
        latitude, longitude = self.hass.config.latitude, self.hass.config.longitude
        cache: dict[int, float] = {}

        def at(minute: float) -> float:
            # Every 5 minutes is close enough (the sun moves 1.25° in that time).
            slot = int(minute // 5)
            if slot not in cache:
                moment = start + timedelta(minutes=slot * 5 + 2.5)
                cover = now_cover
                for hour, value in hourly:
                    if hour <= moment < hour + timedelta(hours=1):
                        cover = value
                        break
                value = sun_signal.signal(moment, latitude, longitude, cover)
                cache[slot] = value if value is not None else 0.0
            return cache[slot]

        return at

    def sun_forecast(self, hours: float = 12) -> list[tuple[datetime, float]]:
        """The expected sun signal every 15 minutes for the next hours (for the card)."""
        now = dt_util.utcnow().replace(second=0, microsecond=0)
        at = self.sun_ahead(now)
        if at is None:
            return []
        return [
            (now + timedelta(minutes=minute), round(at(minute), 3))
            for minute in range(0, int(hours * 60) + 1, 15)
        ]

    def forecast_ahead(self, hours: float = 12) -> list[tuple[datetime, float]]:
        """Hourly forecast for the next hours (the hour that holds now included)."""
        now = dt_util.utcnow()
        end = now + timedelta(hours=hours)
        return [
            (t, v) for t, v in self.hourly_forecast if t + timedelta(hours=1) > now and t <= end
        ]

    def outdoor_between(self, start: datetime, end: datetime) -> tuple[float | None, str]:
        """Mean outdoor temperature expected between two moments ("forecast" or "now")."""
        return expected_outdoor(
            dt_util.utcnow(),
            dt_util.as_utc(start),
            dt_util.as_utc(end),
            self.outdoor_now,
            self.hourly_forecast,
        )

    @property
    def windows_ignored(self) -> bool:
        """Windows are ignored when it is warm outside."""
        limit = self.options.get(CONF_WINDOW_IGNORE_ABOVE)
        if limit in (None, ""):
            return False
        current = self.outdoor_now
        return current is not None and current >= float(limit)

    def house_offsets(self) -> list[tuple[str, float]]:
        """Adjustments shared by all rooms."""
        opts = self.options
        offsets: list[tuple[str, float]] = []
        outdoor = self.outdoor_now
        if (
            opts[CONF_COMP_ENABLED]
            and outdoor is not None
            and outdoor < float(opts[CONF_COMP_BELOW])
        ):
            offsets.append(("compensation", float(opts[CONF_COMP_OFFSET])))
        price = float_state(self.hass, opts.get(CONF_PRICE_SENSOR))
        if price is not None:
            high = self.price_limit("high")
            low = self.price_limit("low")
            if high is not None and price >= high:
                offsets.append(("tariff_high", float(opts[CONF_PRICE_HIGH_OFFSET])))
            elif low is not None and price <= low:
                offsets.append(("tariff_low", float(opts[CONF_PRICE_LOW_OFFSET])))
        surplus = float_state(self.hass, opts.get(CONF_PV_SENSOR))
        if surplus is not None and surplus >= float(opts[CONF_PV_THRESHOLD]):
            offsets.append(("pv_surplus", float(opts[CONF_PV_OFFSET])))
        return offsets

    def price_limit(self, kind: str) -> float | None:
        """The high or low price threshold now (``kind``: "high" | "low").

        From its entity when one is set (a template sensor, an input_number):
        its value now, None while it has none (no adjustment rather than a
        guessed one). Else the fixed price; None when empty.
        """
        opts = self.options
        entity = opts.get(CONF_PRICE_HIGH_ENTITY if kind == "high" else CONF_PRICE_LOW_ENTITY)
        if entity:
            return float_state(self.hass, entity)
        value = opts.get(CONF_PRICE_HIGH if kind == "high" else CONF_PRICE_LOW)
        return None if value in (None, "") else float(value)

    def energy_limits(self) -> dict[str, Any] | None:
        """The price and PV surplus sensors with their limits, for the chart of the card.

        The same limits as the adjustments: a high price from ``high``, a low one
        up to ``low``, a surplus from ``threshold``. None without either sensor.
        """
        opts = self.options

        def limit(key: str) -> float | None:
            value = opts.get(key)
            return None if value in (None, "") else float(value)

        price = opts.get(CONF_PRICE_SENSOR)
        pv = opts.get(CONF_PV_SENSOR)
        if not price and not pv:
            return None
        return {
            "price": {
                "entity": price,
                "high": self.price_limit("high"),
                "low": self.price_limit("low"),
            }
            if price
            else None,
            "pv": {"entity": pv, "threshold": limit(CONF_PV_THRESHOLD)} if pv else None,
        }

    def sunny(self) -> bool:
        """Return True when the sun is up and the sky is clear."""
        sun = self.hass.states.get("sun.sun")
        elevation = float_attr(sun, "elevation")
        if elevation is None or elevation < 10:
            return False
        weather = self.options.get(CONF_WEATHER)
        if not weather:
            return False  # solar gain needs the weather entity
        state = self.hass.states.get(weather)
        return valid(state) and state.state in ("sunny", "clear", "partlycloudy")  # type: ignore[union-attr]
