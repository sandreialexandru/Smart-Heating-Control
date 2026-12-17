"""The calibration of the TRVs: the offset or the external temperature input, and its limit."""

from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.const import (
    ATTR_ENTITY_ID,
    STATE_UNKNOWN,
)
from homeassistant.helpers import (
    entity_registry as er,
)

from .const import (
    CALIBRATION_EXTERNAL,
    CALIBRATION_OFFSET,
    CALIBRATION_REFRESH_MINUTES,
    CONF_CALIBRATION_ENTITIES,
    CONF_CALIBRATION_MODE,
)
from .util import (
    as_list,
    climate_temp,
    delta_from_celsius,
    finite,
    float_attr,
    from_celsius,
    system_unit,
    valid,
)


class RoomCalibration:
    """The calibration of the TRVs: the offset or the external temperature input, and its limit."""

    # ------------------------------------------------------------------
    # Calibration
    # ------------------------------------------------------------------
    async def _async_calibrate(self, now: datetime) -> None:
        """Write the external temperature (or the offset) to the TRV calibration entities."""
        mode = self.config[CONF_CALIBRATION_MODE]
        if mode not in (CALIBRATION_OFFSET, CALIBRATION_EXTERNAL) or self.house.paused:
            return
        external = self.external_temperature()
        if external is None:
            return
        entity_reg = er.async_get(self.hass)
        for number_id in as_list(self.config.get(CONF_CALIBRATION_ENTITIES)):
            number = self.hass.states.get(number_id)
            # An empty external temperature input (unknown, e.g. after a restart
            # before anything was written to it) is written to: the value sent
            # does not depend on it (#112). An offset needs the value it has;
            # an unavailable device is not written to.
            empty_input = (
                mode == CALIBRATION_EXTERNAL
                and number is not None
                and number.state == STATE_UNKNOWN
            )
            if not valid(number) and not empty_input:
                continue
            assert number is not None
            last = self._calibration_written.get(number_id)
            interval = timedelta(minutes=10 if mode == CALIBRATION_OFFSET else 5)
            if last is not None and now - last < interval:
                continue
            step = float_attr(number, "step") or 0.1
            minimum = float_attr(number, "min")
            maximum = float_attr(number, "max")
            current = finite(number.state)
            if current is None and not empty_input:
                continue  # not a number: this entity is skipped
            # The TRV number has its own unit (usually °C).
            number_unit = number.attributes.get("unit_of_measurement") or system_unit(self.hass)
            if mode == CALIBRATION_EXTERNAL:
                value = float(from_celsius(external, number_unit))
            else:
                climate_id = self._climate_on_same_device(entity_reg, number_id)
                climate = self.hass.states.get(climate_id) if climate_id else None
                device_temp = climate_temp(self.hass, climate, "current_temperature")
                if device_temp is None:
                    continue
                # The offset written last is in what the TRV reports only once it
                # reported again after it: until then the same difference would be
                # added a second time (many TRVs report seldom, or only on a change).
                if last is not None and climate is not None and climate.last_reported <= last:
                    continue
                value = current + float(delta_from_celsius(external - device_temp, number_unit))  # type: ignore[operator]
            value = round(round(value / step) * step, 2)
            if mode == CALIBRATION_OFFSET:
                self._check_offset_limit(number_id, value, current, minimum, maximum, step)  # type: ignore[arg-type]
            if minimum is not None:
                value = max(minimum, value)
            if maximum is not None:
                value = min(maximum, value)
            # A change smaller than a step (or 0.1) is not sent, with a small
            # tolerance: in floating point 19.7 − 19.6 is 0.0999999… In the
            # external temperature mode the value is sent again at least every
            # CALIBRATION_REFRESH_MINUTES even when unchanged: some TRVs (Sonoff
            # TRVZB: after about 2 hours) go back to their own sensor when no
            # value comes.
            small = current is not None and abs(value - current) < max(step, 0.1) - 1e-6
            refresh_due = mode == CALIBRATION_EXTERNAL and (
                last is None or now - last >= timedelta(minutes=CALIBRATION_REFRESH_MINUTES)
            )
            if small and not refresh_due:
                continue
            if await self._call("number", "set_value", {ATTR_ENTITY_ID: number_id, "value": value}):
                self._calibration_written[number_id] = now

    def _check_offset_limit(
        self,
        number_id: str,
        wanted: float,
        current: float,
        minimum: float | None,
        maximum: float | None,
        step: float,
    ) -> None:
        """Alert while the offset sits at its limit and more would still be needed:
        the TRV measures too far from the room sensor (placed by a radiator or a
        cold wall, or the room sensor in a draught)."""
        key = f"calibration_limit_{number_id}"
        half = step / 2
        limit = None
        if minimum is not None and wanted < minimum - half:
            limit = minimum
        elif maximum is not None and wanted > maximum + half:
            limit = maximum
        if limit is None:
            self.house.clear_alert(key)
            return
        if abs(current - limit) > half:
            return  # not there yet: it is written now
        self.house.notify(
            key,
            f"{self.name}: the temperature offset of {number_id} sits at its limit ({limit:g}°) "
            "and the TRV still measures differently from the room sensor.",
            code="calibration_limit",
            params={"entity": number_id, "value": f"{limit:g}"},
            room=self.id,
        )

    def _climate_on_same_device(self, registry: er.EntityRegistry, entity_id: str) -> str | None:
        """Thermostat on the same device as a calibration entity."""
        entry = registry.async_get(entity_id)
        if entry is None or entry.device_id is None:
            return self.climates[0] if len(self.climates) == 1 else None
        for climate_id in self.climates:
            climate_entry = registry.async_get(climate_id)
            if climate_entry is not None and climate_entry.device_id == entry.device_id:
                return climate_id
        return None
