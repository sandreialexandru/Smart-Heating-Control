"""A device that does not answer does not hold the house.

Every service call (a command to a device, the heat source, a forecast, a
notification) is waited for at most ``CALL_TIMEOUT_SECONDS``: past it the call
counts as failed, and the evaluation goes on with the other rooms.
"""

from __future__ import annotations

import asyncio
from datetime import timedelta

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse, callback
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.advanced_climate import util
from tests.ha.test_ha_devices import _house, _room, _unload

STUCK = "climate.stuck"
OTHER = "climate.other"


def _thermostat(hass: HomeAssistant, entity_id: str) -> None:
    hass.states.async_set(
        entity_id,
        "heat",
        {
            "hvac_modes": ["heat", "off"],
            "current_temperature": 20.0,
            "temperature": 21.0,
            "min_temp": 5,
            "max_temp": 30,
        },
    )


async def test_a_device_that_does_not_answer_does_not_hold_the_other_rooms(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch, caplog
) -> None:
    monkeypatch.setattr(util, "CALL_TIMEOUT_SECONDS", 30.0)
    answer = asyncio.Event()
    answer.set()  # answers at first
    started: list[str] = []
    sent: list[tuple[str, float]] = []

    async def _set_temperature(call: ServiceCall) -> None:
        entity_id = call.data["entity_id"]
        entity_id = entity_id[0] if isinstance(entity_id, list) else entity_id
        started.append(entity_id)
        if entity_id == STUCK:
            await answer.wait()
        sent.append((entity_id, call.data["temperature"]))
        st = hass.states.get(entity_id)
        attrs = {**st.attributes, "temperature": call.data["temperature"]}
        hass.states.async_set(entity_id, st.state, attrs, context=call.context)

    @callback
    def _set_mode(call: ServiceCall) -> None:
        pass

    hass.services.async_register("climate", "set_temperature", _set_temperature)
    hass.services.async_register("climate", "set_hvac_mode", _set_mode)
    _thermostat(hass, STUCK)
    _thermostat(hass, OTHER)
    room = {"source": "climate", "command_mode": "temperature"}
    entry = await _house(
        hass,
        freezer,
        [("Stuck", {**room, "climates": [STUCK]}), ("Other", {**room, "climates": [OTHER]})],
    )
    house = entry.runtime_data
    # Both rooms want 23 now; the first one no longer answers.
    for name in ("Stuck", "Other"):
        _room(entry, name).levels["home"] = 23.0
    answer.clear()
    started.clear()
    sent.clear()
    evaluation = asyncio.ensure_future(house.async_evaluate())
    for _ in range(20):
        await asyncio.sleep(0)
    assert started == [STUCK]
    assert not evaluation.done()
    # Its time is up: the evaluation goes on with the other room.
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=31))
    await asyncio.wait_for(evaluation, 5)
    assert (OTHER, 23.0) in sent
    assert "no answer in 30 s" in caplog.text
    # The device answers late: its value is ours, not a person's change.
    answer.set()
    await hass.async_block_till_done()
    assert (STUCK, 23.0) in sent
    assert _room(entry, "Stuck").override is None
    await _unload(hass, entry)


async def test_a_call_that_answers_in_time_returns_its_result(hass: HomeAssistant) -> None:
    @callback
    def _echo(call: ServiceCall) -> dict:
        return {"value": call.data["value"]}

    hass.services.async_register("test", "echo", _echo, supports_response=SupportsResponse.ONLY)
    result = await util.call_service(hass, "test", "echo", {"value": 3}, return_response=True)
    assert result == {"value": 3}


async def test_a_call_that_fails_fails_as_before(hass: HomeAssistant) -> None:
    from homeassistant.exceptions import HomeAssistantError

    @callback
    def _fail(call: ServiceCall) -> None:
        raise HomeAssistantError("device did not respond")

    hass.services.async_register("test", "fail", _fail)
    with pytest.raises(HomeAssistantError, match="device did not respond"):
        await util.call_service(hass, "test", "fail", {})
