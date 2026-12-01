"""Who uses a room (room option *Used by*, #57).

Monday 12:00 local (the setup): the schedule is home. Andrei is a person of the
house and is home. The bedroom is used by the people (or switches) listed: while
the house is home but none of them is, it goes to away (eco when one of them is
nearby), with the arrival and departure delays of the house (0 and 10 minutes).
"""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant

from custom_components.advanced_climate.const import SUBENTRY_ROOM
from tests.ha.test_ha_config_flow import _house_with_rooms, _until
from tests.ha.test_ha_setup import _setup, _tick

DECISION = "sensor.bedroom_decision"


def _state(hass: HomeAssistant) -> tuple[str, str | None]:
    st = hass.states.get(DECISION)
    return st.state, st.attributes.get("preset")


async def test_nobody_of_the_room_home_goes_to_away_and_back(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set("person.ioana", "not_home")
    entry = await _setup(hass, freezer, room_users=["person.ioana"])
    await _tick(hass, freezer, 15)
    assert hass.states.get("sensor.home_presence").state == "home"  # Andrei is home
    assert _state(hass) == ("room_users", "away")
    assert hass.states.get(DECISION).attributes["reason_key"] == "room_users_away"

    # She comes home: at once (no arrival delay).
    hass.states.async_set("person.ioana", "home")
    await _tick(hass, freezer, 15)
    assert _state(hass) == ("schedule", "home")

    # She leaves: the departure delay of the house (10 minutes) first.
    hass.states.async_set("person.ioana", "not_home")
    await _tick(hass, freezer, 5 * 60)
    assert _state(hass) == ("schedule", "home")
    await _tick(hass, freezer, 6 * 60)
    assert _state(hass) == ("room_users", "away")
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_one_of_them_nearby_is_eco(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set(
        "zone.city",
        "0",
        {"friendly_name": "City", "latitude": 44.4, "longitude": 26.1, "radius": 20000},
    )
    hass.states.async_set("person.ioana", "City")
    entry = await _setup(
        hass, freezer, house_options={"nearby_zones": ["zone.city"]}, room_users=["person.ioana"]
    )
    await _tick(hass, freezer, 15)
    assert _state(hass) == ("room_users", "eco")
    assert hass.states.get(DECISION).attributes["reason_key"] == "room_users_nearby"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_a_switch_of_the_room_counts_while_on(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set("input_boolean.guests", "off")
    entry = await _setup(hass, freezer, room_users=["input_boolean.guests"])
    await _tick(hass, freezer, 15)
    assert _state(hass) == ("room_users", "away")
    hass.states.async_set("input_boolean.guests", "on")
    await _tick(hass, freezer, 15)
    assert _state(hass) == ("schedule", "home")
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_when_the_house_is_away_the_house_rule_applies(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set("person.ioana", "not_home")
    entry = await _setup(hass, freezer, room_users=["person.ioana"])
    await _tick(hass, freezer, 15)
    hass.states.async_set("person.andrei", "not_home")
    await _tick(hass, freezer, 11 * 60)
    assert hass.states.get("sensor.home_presence").state == "far"
    assert _state(hass) == ("presence_far", "away")
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_guest_mode_does_not_heat_a_room_of_someone_away(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _setup(hass, freezer, room_users=["person.andrei"])
    await _tick(hass, freezer, 15)
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": "switch.home_guest_mode"}, blocking=True
    )
    hass.states.async_set("person.andrei", "not_home")
    await _tick(hass, freezer, 11 * 60)
    assert hass.states.get("sensor.home_presence").state == "home"  # the guests
    assert _state(hass) == ("room_users", "away")
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_unknown_keeps_what_was_known(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set("person.ioana", "home")
    entry = await _setup(hass, freezer, room_users=["person.ioana"])
    await _tick(hass, freezer, 15)
    assert _state(hass) == ("schedule", "home")
    hass.states.async_set("person.ioana", "unavailable")
    await _tick(hass, freezer, 20 * 60)
    assert _state(hass) == ("schedule", "home")
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_nothing_known_from_the_start_is_home(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set("person.ioana", "unknown")
    entry = await _setup(hass, freezer, room_users=["person.ioana"])
    await _tick(hass, freezer, 15)
    assert _state(hass) == ("schedule", "home")
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_the_occupancy_counts_from_the_return_of_the_room_people(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Like #52 for the room: the motion before she left does not empty it at once."""
    hass.states.async_set("binary_sensor.motion", "off")
    hass.states.async_set("person.ioana", "home")
    entry = await _setup(
        hass, freezer, room_users=["person.ioana"], occupancy_sensors=["binary_sensor.motion"]
    )
    await _tick(hass, freezer, 15)
    hass.states.async_set("binary_sensor.motion", "on")
    await _tick(hass, freezer, 15)
    hass.states.async_set("binary_sensor.motion", "off")
    hass.states.async_set("person.ioana", "not_home")
    await _tick(hass, freezer, 2 * 3600)
    assert _state(hass)[0] == "room_users"
    hass.states.async_set("person.ioana", "home")
    await _tick(hass, freezer, 60)
    assert _state(hass) == ("schedule", "home")
    await _tick(hass, freezer, 31 * 60)
    assert _state(hass)[0] == "room_unoccupied"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_the_form_refuses_a_device_of_the_room(hass: HomeAssistant) -> None:
    hass.states.async_set("input_boolean.heater", "off")
    hass.states.async_set("sensor.room_temp", "18.0", {"unit_of_measurement": "°C"})
    entry = _house_with_rooms(hass)
    rooms = hass.config_entries.subentries
    result = await rooms.async_init(
        (entry.entry_id, SUBENTRY_ROOM), context={"source": SOURCE_USER}
    )
    result = await rooms.async_configure(result["flow_id"], {"name": "Den", "source": "switch"})
    result = await rooms.async_configure(result["flow_id"], {"switches": ["input_boolean.heater"]})
    result = await _until(hass, result, rooms, stop={"sensors"})
    assert result["step_id"] == "sensors"
    data = {"temperature_sensors": ["sensor.room_temp"], "occupancy_sensors": []}
    result = await rooms.async_configure(
        result["flow_id"], {**data, "room_users": ["input_boolean.heater"]}
    )
    assert result["errors"] == {"room_users": "room_users_own_device"}
    result = await rooms.async_configure(
        result["flow_id"], {**data, "room_users": ["person.ioana"]}
    )
    assert result.get("errors") in (None, {})


async def test_not_offered_for_the_whole_house_zone(hass: HomeAssistant) -> None:
    """The whole-house zone is used by everyone: no *Used by* there; a room has it."""
    from homeassistant.config_entries import SOURCE_RECONFIGURE

    from tests.ha.test_ha_config_flow import RELAY_ROOM, _gt_climate, _house_with_zone, _keys

    climate = _gt_climate(hass, "switch.gt_relay")
    entry = _house_with_zone(
        hass, {"source": "generic_thermostat", "climates": [climate], "switches": []}
    )
    zone_id = next(iter(entry.subentries))
    rooms = hass.config_entries.subentries
    result = await rooms.async_init(
        (entry.entry_id, SUBENTRY_ROOM),
        context={"source": SOURCE_RECONFIGURE, "subentry_id": zone_id},
    )
    result = await _until(hass, result, rooms, stop={"sensors", "sensors_gt"})
    assert result["step_id"] == "sensors_gt"
    assert "room_users" not in _keys(result) and "occupancy_sensors" in _keys(result)

    hass.states.async_set("input_boolean.heater", "off")
    hass.states.async_set("sensor.room_temp", "18.0", {"unit_of_measurement": "°C"})
    other = _house_with_rooms(hass, rooms=[("Den", RELAY_ROOM)])
    room_id = next(iter(other.subentries))
    result = await rooms.async_init(
        (other.entry_id, SUBENTRY_ROOM),
        context={"source": SOURCE_RECONFIGURE, "subentry_id": room_id},
    )
    result = await _until(hass, result, rooms, stop={"sensors", "sensors_gt"})
    assert "room_users" in _keys(result)
