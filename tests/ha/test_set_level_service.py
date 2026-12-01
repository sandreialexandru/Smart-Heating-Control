"""A level asked for by an automation (#65): set_override with a level, clear_override.

The room is given as a target (any entity of the room, e.g. its decision
sensor), the level by its role; without a duration the rule of the house for
manual changes applies. The duration the action form offers is the one the
service accepts.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError

from custom_components.advanced_climate.const import (
    DOMAIN,
    OVERRIDE_HOURS_MAX,
    OVERRIDE_HOURS_MIN,
)
from tests.ha.test_ha_setup import _setup, _tick

DECISION = "sensor.bedroom_decision"
SERVICES = Path(__file__).parents[2] / "custom_components" / DOMAIN / "services.yaml"


async def test_a_level_by_target_then_back_to_the_schedule(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _setup(hass, freezer)
    await _tick(hass, freezer, 15)
    assert hass.states.get(DECISION).state == "schedule"

    await hass.services.async_call(
        DOMAIN, "set_override", {"preset": "comfort"}, target={"entity_id": DECISION}, blocking=True
    )
    await hass.async_block_till_done()
    state = hass.states.get(DECISION)
    assert state.state == "manual_override"
    assert state.attributes["override"]["preset"] == "comfort"
    assert hass.states.get("binary_sensor.bedroom_manual_change").state == "on"

    await hass.services.async_call(
        DOMAIN, "clear_override", {}, target={"entity_id": DECISION}, blocking=True
    )
    await hass.async_block_till_done()
    assert hass.states.get(DECISION).state == "schedule"
    assert hass.states.get("binary_sensor.bedroom_manual_change").state == "off"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_the_duration_of_the_form_is_the_one_accepted(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    number = yaml.safe_load(SERVICES.read_text("utf-8"))["set_override"]["fields"][
        "duration_hours"
    ]["selector"]["number"]
    assert (number["min"], number["max"]) == (OVERRIDE_HOURS_MIN, OVERRIDE_HOURS_MAX)

    entry = await _setup(hass, freezer)
    await _tick(hass, freezer, 15)
    data = {"room": "Bedroom", "preset": "comfort"}
    await hass.services.async_call(
        DOMAIN, "set_override", {**data, "duration_hours": number["max"]}, blocking=True
    )
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "set_override",
            {**data, "duration_hours": number["max"] + number["step"]},
            blocking=True,
        )
    assert await hass.config_entries.async_unload(entry.entry_id)
