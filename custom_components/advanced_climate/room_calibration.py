"""The calibration of the TRVs: the offset or the external temperature input, and its limit."""

from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.const import (
    ATTR_ENTITY_ID,
    STATE_UNKNOWN,
)
from homeassistant.core import State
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
from .offset_check import IGNORED, PROBE_JUMP, WORKS, OffsetCheck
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
            check = None
            proved = False
            if mode == CALIBRATION_OFFSET:
                check = self.offset_checks.setdefault(number_id, OffsetCheck())
                if check.verdict == IGNORED:
                    continue  # told; the offset stays where it was before
                # Any report after the last write counts, not only the one after the pause.
                seen = self._offset_reading(entity_reg, number_id, number, last)
                if seen is not None and check.report(seen[0], seen[1]) == WORKS:
                    self.house.clear_alert(f"calibration_ignored_{number_id}")
                    proved = True  # corrected again at once
            interval = timedelta(minutes=10 if mode == CALIBRATION_OFFSET else 5)
            if last is not None and now - last < interval and not proved:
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
                # The offset written last is in what the TRV reports only once it
                # reported again after it: until then the same difference would be
                # added a second time (many TRVs report seldom, or only on a change).
                seen = self._offset_reading(entity_reg, number_id, number, last)
                if seen is None:
                    continue
                assert current is not None and check is not None
                reading, device_temp = seen[1], seen[2]
                if check.judge(current, reading, now) == IGNORED:
                    self._offset_ignored(number_id, current)
                    continue
                value = current + float(delta_from_celsius(external - device_temp, number_unit))  # type: ignore[arg-type]
            value = round(round(value / step) * step, 2)
            if mode == CALIBRATION_OFFSET:
                assert current is not None and check is not None
                due = abs(value - current) >= max(step, 0.1) - 1e-6
                limit = _offset_limit(value, minimum, maximum, step)
                back = check.probe(
                    current,
                    at_limit=limit is not None and abs(current - limit) <= step / 2,
                    jump=float(delta_from_celsius(PROBE_JUMP, number_unit)),  # type: ignore[arg-type]
                )
                if back is not None and (due or check.probing):
                    if await self._call(
                        "number", "set_value", {ATTR_ENTITY_ID: number_id, "value": back}
                    ):
                        check.written(back, current, reading, now, probe=True)
                        self._calibration_written[number_id] = now
                    continue
                if check.probing:
                    continue
                self._check_offset_limit(number_id, current, limit, step)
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
                if check is not None:
                    check.written(value, current, reading, now)  # type: ignore[arg-type]

    def _offset_reading(
        self,
        registry: er.EntityRegistry,
        number_id: str,
        number: State,
        last: datetime | None,
    ) -> tuple[float, float, float] | None:
        """The offset, and what its TRV reports (in the unit of the offset, then in °C);
        None when it reported nothing since the offset was written (``last``)."""
        climate_id = self._climate_on_same_device(registry, number_id)
        climate = self.hass.states.get(climate_id) if climate_id else None
        current = finite(number.state)
        device_temp = climate_temp(self.hass, climate, "current_temperature")
        if climate is None or current is None or device_temp is None:
            return None
        if last is not None and climate.last_reported <= last:
            return None
        unit = number.attributes.get("unit_of_measurement") or system_unit(self.hass)
        return current, float(from_celsius(device_temp, unit)), device_temp

    def _offset_ignored(self, number_id: str, offset: float) -> None:
        """The TRV reports its temperature without the offset: no more corrections (they
        would go to the limit for nothing), until the room starts again."""
        self.house.clear_alert(f"calibration_limit_{number_id}")
        self.house.notify(
            f"calibration_ignored_{number_id}",
            f"{self.name}: the TRV does not take the temperature offset of {number_id} into "
            f"account. The calibration is stopped, the offset stays at {offset:g}°.",
            code="calibration_ignored",
            params={"entity": number_id, "value": f"{offset:g}"},
            room=self.id,
        )

    def _check_offset_limit(
        self, number_id: str, current: float, limit: float | None, step: float
    ) -> None:
        """Alert while the offset sits at its limit and more would still be needed:
        the TRV measures too far from the room sensor (placed by a radiator or a
        cold wall, or the room sensor in a draught)."""
        key = f"calibration_limit_{number_id}"
        if limit is None:
            self.house.clear_alert(key)
            return
        if abs(current - limit) > step / 2:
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


def _offset_limit(
    wanted: float, minimum: float | None, maximum: float | None, step: float
) -> float | None:
    """The limit of the offset entity that ``wanted`` goes past, or None."""
    if minimum is not None and wanted < minimum - step / 2:
        return minimum
    if maximum is not None and wanted > maximum + step / 2:
        return maximum
    return None
