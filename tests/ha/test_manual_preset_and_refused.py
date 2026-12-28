"""Thermostats that show auto while they keep a temperature, and commands refused
by an integration with an error of its own (#130, Netatmo)."""

from __future__ import annotations

import logging
from datetime import timedelta

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import Context, HomeAssistant, ServiceCall
from homeassistant.util import dt as dt_util

from tests.ha.test_ha_devices import _house, _room, _tick, _unload

E = "climate.office"
ROOM = {"source": "climate", "climates": [E], "command_mode": "temperature"}
NETATMO = {
    "hvac_modes": ["auto", "heat", "off"],
    "preset_modes": ["away", "boost", "frost_guard", "schedule"],
    "current_temperature": 21.8,
    "min_temp": 7,
    "max_temp": 30,
    "target_temp_step": 0.5,
    "hvac_action": "idle",
}


@pytest.fixture(autouse=True)
def _clock(freezer: FrozenDateTimeFactory) -> None:
    """The first report of the device is from before the house starts."""
    freezer.move_to("2026-10-12 08:55:00+00:00")


class ApiError(Exception):
    """An error of a library, not one of Home Assistant (pyatmo)."""


class Netatmo:
    """A Netatmo thermostat as Home Assistant shows it.

    A temperature is kept for 3 hours, then its schedule comes back. Heat is a
    boost to the maximum. Read from the cloud, a kept temperature is auto with the
    preset manual; only its push messages (``push``) show heat, at once.
    """

    def __init__(self, hass: HomeAssistant, *, schedule: float, push: bool) -> None:
        self.hass = hass
        self.schedule = schedule
        self.push = push
        self.mode, self.temp = "schedule", schedule
        self.until = None
        self.got: list[tuple[str, float | None]] = []
        self.refuse: set[str] = set()
        hass.services.async_register("climate", "set_temperature", self._temperature)
        hass.services.async_register("climate", "set_hvac_mode", self._mode)
        self.read()

    def _show(self, state: str, preset: str) -> None:
        attrs = {**NETATMO, "preset_mode": preset, "temperature": self.temp}
        self.hass.states.async_set(E, state, attrs, context=Context(), force_update=True)

    def _keep(self, mode: str, temp: float) -> None:
        self.mode, self.temp = mode, temp
        self.until = dt_util.utcnow() + timedelta(hours=3)
        if self.push:
            preset = self.hass.states.get(E).attributes["preset_mode"]
            self._show("heat", "boost" if mode == "max" else preset)

    async def _temperature(self, call: ServiceCall) -> None:
        self.got.append(("temperature", call.data["temperature"]))
        if "temperature" in self.refuse:
            raise ApiError("429 - Too Many Requests")
        self._keep("manual", call.data["temperature"])

    async def _mode(self, call: ServiceCall) -> None:
        self.got.append((call.data["hvac_mode"], None))
        if "mode" in self.refuse:
            raise ApiError("429 - Too Many Requests")
        self._keep("max", 30.0)

    def read(self) -> None:
        """Home Assistant reads it from the cloud."""
        if self.until is not None and dt_util.utcnow() >= self.until:
            self.mode, self.temp, self.until = "schedule", self.schedule, None
        self._show(
            "heat" if self.mode == "max" else "auto",
            "boost" if self.mode == "max" else self.mode,
        )

    @property
    def boosts(self) -> int:
        return sum(what == "heat" for what, _ in self.got)


async def _run(hass, freezer, device: Netatmo, hours: float) -> None:
    """The time passes, the device read every 150 s (Home Assistant's own pace)."""
    for _ in range(int(hours * 3600 / 150)):
        await _tick(hass, freezer, 150)
        device.read()
        await hass.async_block_till_done()


# ------------------------------------------------------------ 1, 3. no boost
@pytest.mark.parametrize("verify", [True, False])
@pytest.mark.parametrize("push", [False, True])
@pytest.mark.parametrize("schedule", [17.0, 21.0])
async def test_a_thermostat_that_keeps_the_temperature_in_auto_gets_no_heat(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, schedule: float, push: bool, verify: bool
) -> None:
    """Never a boost, also when its own schedule already has the target (21), and one
    temperature each time its schedule is back (after 3 h), not every 5 minutes."""
    device = Netatmo(hass, schedule=schedule, push=push)
    entry = await _house(hass, freezer, [("Office", ROOM)], verify_commands=verify)
    await _run(hass, freezer, device, 8)
    assert device.boosts == 0
    # At the start, after 3 h and after 6 h; each may be sent twice at most.
    assert 3 <= len(device.got) <= 6, device.got
    assert device.temp == 21.0 and device.mode == "manual"
    room = _room(entry, "Office")
    assert room.decision.rule == "schedule"
    assert not room.keeps_auto and not room.not_accepted
    await _unload(hass, entry)


@pytest.mark.parametrize("schedule", [17.0, 21.0])
async def test_a_refused_temperature_never_leaves_a_boost(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, schedule: float
) -> None:
    """The cloud refuses the temperatures for half an hour: no boost is left on it, no
    manual change is seen, and the target comes once it takes commands again."""
    device = Netatmo(hass, schedule=schedule, push=False)
    device.refuse = {"temperature"}
    entry = await _house(hass, freezer, [("Office", ROOM)])
    await _run(hass, freezer, device, 0.5)
    assert device.boosts == 0 and device.mode == "schedule"
    device.refuse = set()
    await _run(hass, freezer, device, 0.25)
    assert (device.mode, device.temp, device.boosts) == ("manual", 21.0, 0)
    assert _room(entry, "Office").decision.rule == "schedule"
    await _unload(hass, entry)


# ------------------------------------- 3. TRVs with a schedule of their own
class Trv:
    """A TRV that stays on its schedule when a temperature is set (Sonoff TRVZB)."""

    def __init__(self, hass, attrs: dict, temperature: float) -> None:
        self.hass, self.got = hass, []
        self.attrs = {"hvac_modes": ["heat", "auto", "off"], "min_temp": 5, "max_temp": 30, **attrs}
        self.attrs |= {"current_temperature": 19.0, "temperature": temperature}
        for service in ("set_temperature", "set_hvac_mode", "set_preset_mode"):
            hass.services.async_register("climate", service, self._call)
        self.show("auto")

    def show(self, state: str) -> None:
        self.hass.states.async_set(E, state, self.attrs, context=Context(), force_update=True)

    async def _call(self, call: ServiceCall) -> None:
        state = self.hass.states.get(E).state
        if "temperature" in call.data:
            self.got.append(call.data["temperature"])
            self.attrs = {**self.attrs, "temperature": call.data["temperature"]}
        elif "preset_mode" in call.data:
            self.got.append(call.data["preset_mode"])
            self.attrs = {**self.attrs, "preset_mode": call.data["preset_mode"]}
        else:
            state = call.data["hvac_mode"]
            self.got.append(state)
            if "preset_modes" in self.attrs:
                self.attrs = {**self.attrs, "preset_mode": "none"}
        self.show(state)

    async def live(self, freezer, minutes: int) -> None:
        for _ in range(minutes):
            await _tick(self.hass, freezer, 60)
            self.show(self.hass.states.get(E).state)
            await self.hass.async_block_till_done()


@pytest.mark.parametrize("own", [17.0, 21.0])
async def test_a_trv_without_presets_is_put_in_heat_as_before(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, own: float
) -> None:
    """Sonoff and the like: heat as soon as it holds the target in auto, also when its
    schedule had that temperature already; then it is left alone."""
    trv = Trv(hass, {}, own)
    entry = await _house(hass, freezer, [("Office", ROOM)])
    await trv.live(freezer, 6)
    assert hass.states.get(E).state == "heat" and trv.attrs["temperature"] == 21.0
    assert trv.got.count("heat") == 1
    sent = len(trv.got)
    await trv.live(freezer, 60)
    assert len(trv.got) == sent
    await _unload(hass, entry)


@pytest.mark.parametrize("own", [17.0, 21.0])
async def test_a_trv_that_stays_on_its_schedule_preset_is_put_in_heat(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, own: float
) -> None:
    """A schedule preset and no manual one: it took the temperature and is still on its
    schedule after the time of a late answer, so it is put in heat."""
    trv = Trv(hass, {"preset_modes": ["none", "schedule"], "preset_mode": "schedule"}, own)
    entry = await _house(hass, freezer, [("Office", ROOM)])
    await trv.live(freezer, 3)
    assert trv.got == [21.0]  # asked once, its answer waited for
    await trv.live(freezer, 12)
    assert hass.states.get(E).state == "heat" and trv.attrs["temperature"] == 21.0
    assert trv.got.count("heat") == 1
    assert not _room(entry, "Office").not_accepted
    await _unload(hass, entry)


@pytest.mark.parametrize("own", [17.0, 21.0])
async def test_a_trv_with_a_manual_preset_is_put_on_it(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, own: float
) -> None:
    """Moes, Aqara: off its schedule (by the manual preset, or by heat when it already
    holds the target), at once and as before; then nothing more to send."""
    trv = Trv(hass, {"preset_modes": ["schedule", "manual"], "preset_mode": "schedule"}, own)
    entry = await _house(hass, freezer, [("Office", ROOM)])
    await trv.live(freezer, 15)
    assert trv.attrs["preset_mode"] != "schedule" and trv.attrs["temperature"] == 21.0
    assert trv.got[0] == ("manual" if own == 17.0 else "heat")
    sent = len(trv.got)
    await trv.live(freezer, 60)
    assert len(trv.got) == sent
    await _unload(hass, entry)


async def test_the_schedule_moves_to_the_new_target_by_itself(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A temperature sent before does not count for another one: the new target, which
    its schedule has too, is sent as well."""
    trv = Trv(hass, {"preset_modes": ["none", "schedule"], "preset_mode": "schedule"}, 17.0)
    entry = await _house(hass, freezer, [("Office", ROOM)])
    room = _room(entry, "Office")
    state = hass.states.get(E)
    assert room.schedule_asked[E][0] == 21.0 and room._heat_not_yet(state)
    trv.attrs = {**trv.attrs, "temperature": 19.0}
    trv.show("auto")
    assert room._schedule_asked_for(hass.states.get(E)) is None
    assert room._heat_not_yet(hass.states.get(E))
    await _unload(hass, entry)


# --------------------------------------------------- 2. refused commands
async def test_an_unexpected_error_of_a_command_does_not_stop_the_room(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, caplog: pytest.LogCaptureFixture
) -> None:
    """The room goes on (next wakeup, no room error), the error is in the log once
    with its trace, and the command is not repeated at every evaluation."""
    device = Netatmo(hass, schedule=17.0, push=False)
    device.refuse = {"temperature", "mode"}
    entry = await _house(hass, freezer, [("Office", ROOM)])
    house, room = entry.runtime_data, _room(entry, "Office")
    assert room.next_wakeup is not None
    first = len(device.got)
    # Evaluated every 10 seconds (sensors that change): at most every 2 minutes.
    for _ in range(60):
        await _tick(hass, freezer, 10)
        await house.async_evaluate()
    assert 1 <= len(device.got) - first <= 5
    errors = [r for r in caplog.records if r.levelno >= logging.ERROR]
    assert len(errors) == 1 and errors[0].exc_info[0] is ApiError
    assert "climate.office" in errors[0].getMessage()
    assert not house._errors
    # It works again: sent, and told.
    device.refuse = set()
    caplog.set_level(logging.INFO)
    await _run(hass, freezer, device, 0.25)
    assert device.temp == 21.0 and "works again" in caplog.text
    await _unload(hass, entry)


async def test_another_target_is_sent_at_once_after_an_error(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Only the same command waits: a new target does not."""
    device = Netatmo(hass, schedule=17.0, push=False)
    device.refuse = {"temperature"}
    entry = await _house(hass, freezer, [("Office", ROOM)])
    assert device.got[-1] == ("temperature", 21.0)
    device.refuse = set()
    room = _room(entry, "Office")
    assert await room._send(E, "set_temperature", "temperature", 18.0)
    assert device.got[-1] == ("temperature", 18.0)
    await _unload(hass, entry)


async def test_a_person_who_leaves_the_schedule_is_still_a_manual_change(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Off the schedule by our temperature is no person; another temperature is one."""
    device = Netatmo(hass, schedule=21.0, push=False)
    entry = await _house(hass, freezer, [("Office", ROOM)])
    device.mode, device.temp = "manual", 24.0  # turned on the thermostat itself
    device.read()
    await _tick(hass, freezer, 5)
    assert _room(entry, "Office").decision.rule == "manual_override"
    await _unload(hass, entry)
