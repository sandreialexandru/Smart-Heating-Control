"""A relay room without a relay (#60): plain radiators on the heat source.

The room asks for heat by its sensor and starts the boiler; it heats whenever
the boiler runs (and its circuit is open), also for other rooms. Next to a TRV
room on the same boiler, in the situations around it.
"""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from custom_components.advanced_climate.const import DOMAIN, SUBENTRY_ROOM
from tests.ha.test_combinations import BOILER, FLOOR, RADIATORS, Trvs, _on, _steps
from tests.ha.test_ha_config_flow import _house_with_rooms, _until
from tests.ha.test_ha_devices import _house, _room, _tick, _unload

TRV = {
    "hvac_modes": ["heat", "off"],
    "current_temperature": 20.0,
    "min_temp": 5.0,
    "max_temp": 30.0,
}
LIVING = {"source": "switch", "switches": [], "temperature_sensors": ["sensor.living"]}
BEDROOM = {"source": "climate", "command_mode": "temperature", "climates": ["climate.bedroom"]}


def _temp(hass: HomeAssistant, value: float) -> None:
    hass.states.async_set(
        "sensor.living", str(value), {"unit_of_measurement": "°C", "device_class": "temperature"}
    )


async def _setup(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, living=None, bedroom=None, **opts
):
    trvs = Trvs(hass)
    assert await async_setup_component(
        hass, "input_boolean", {"input_boolean": {"boiler": {}, "floor": {}, "radiators": {}}}
    )
    hass.states.async_set("binary_sensor.window", "off")
    hass.states.async_set(
        "climate.bedroom", "heat", {**TRV, "temperature": 21.0, "hvac_action": "idle"}
    )
    _temp(hass, 25.0)
    entry = await _house(
        hass,
        freezer,
        [("Living", {**LIVING, **(living or {})}), ("Bedroom", {**BEDROOM, **(bedroom or {})})],
        boiler_entity=BOILER,
        **opts,
    )
    await _steps(hass, freezer)
    return entry, trvs


async def test_it_starts_the_boiler_by_its_sensor(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, _ = await _setup(hass, freezer)
    living = _room(entry, "Living")
    assert living.follows_source
    assert not _on(hass, BOILER) and not living.heating
    _temp(hass, 15.0)
    await _steps(hass, freezer)
    assert living.heat_demand and _on(hass, BOILER) and living.heating
    _temp(hass, 25.0)
    await _steps(hass, freezer)
    assert not living.heat_demand and not _on(hass, BOILER) and not living.heating
    await _unload(hass, entry)


async def test_it_heats_while_the_boiler_runs_for_another_room(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, trvs = await _setup(hass, freezer)
    living = _room(entry, "Living")
    trvs.report("climate.bedroom", "heating", 18.0)
    await _steps(hass, freezer)
    assert _on(hass, BOILER)
    # Warm enough, it asks for nothing, but its radiators heat with the boiler.
    assert not living.heat_demand and living.heating
    before = living.runtime_s
    await _tick(hass, freezer, 600)
    assert living.runtime_s > before  # its heating time counts
    await _unload(hass, entry)


async def test_an_open_window_does_not_start_the_boiler(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, _ = await _setup(hass, freezer, living={"window_sensors": ["binary_sensor.window"]})
    living = _room(entry, "Living")
    hass.states.async_set("binary_sensor.window", "on")
    _temp(hass, 15.0)
    await _tick(hass, freezer, 120)
    await _steps(hass, freezer)
    assert living.decision.rule == "window_open"
    assert not living.heat_demand and not _on(hass, BOILER)
    await _unload(hass, entry)


async def test_on_a_circuit_it_heats_only_while_its_circuit_is_open(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, trvs = await _setup(
        hass,
        freezer,
        living={"circuit": FLOOR},
        bedroom={"circuit": RADIATORS},
        circuits=[FLOOR, RADIATORS],
    )
    living = _room(entry, "Living")
    trvs.report("climate.bedroom", "heating", 18.0)
    await _steps(hass, freezer)
    assert _on(hass, BOILER) and _on(hass, RADIATORS) and not _on(hass, FLOOR)
    assert not living.heating
    _temp(hass, 15.0)
    await _steps(hass, freezer)
    assert _on(hass, FLOOR) and living.heating
    await _unload(hass, entry)


async def test_a_secondary_room_without_a_relay_never_starts_the_boiler(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, trvs = await _setup(hass, freezer, living={"starts_house_source": False})
    living = _room(entry, "Living")
    _temp(hass, 15.0)
    await _steps(hass, freezer)
    assert living.heat_demand and not _on(hass, BOILER) and not living.heating
    trvs.report("climate.bedroom", "heating", 18.0)
    await _steps(hass, freezer)
    assert _on(hass, BOILER) and living.heating
    await _unload(hass, entry)


async def test_the_minimum_on_time_holds_its_demand(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, _ = await _setup(hass, freezer, living={"min_on_minutes": 10, "inertia_control": True})
    living = _room(entry, "Living")
    _temp(hass, 15.0)
    await _steps(hass, freezer)
    assert living.heat_demand
    _temp(hass, 25.0)
    await _tick(hass, freezer, 120)
    assert living.heat_demand  # 2 of the 10 minutes
    await _tick(hass, freezer, 9 * 60)
    await _steps(hass, freezer)
    assert not living.heat_demand
    await _unload(hass, entry)


async def test_pause_off_mode_and_frost_protection(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, _ = await _setup(hass, freezer)
    living = _room(entry, "Living")
    await hass.services.async_call(
        "select", "select_option", {"entity_id": "select.home_mode", "option": "off"}, blocking=True
    )
    _temp(hass, 15.0)
    await _steps(hass, freezer)
    assert not living.heat_demand and not _on(hass, BOILER)
    # Below frost protection (7 °C): the boiler starts for it.
    _temp(hass, 5.0)
    await _steps(hass, freezer)
    assert living.heat_demand and _on(hass, BOILER)
    await _unload(hass, entry)


async def test_kept_over_a_restart(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    entry, _ = await _setup(hass, freezer)
    _temp(hass, 15.0)
    await _steps(hass, freezer)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    await _steps(hass, freezer)
    living = _room(entry, "Living")
    assert living.follows_source and living.heat_demand and _on(hass, BOILER)
    await _unload(hass, entry)


async def test_the_form_allows_no_relay_only_on_the_heat_source(hass: HomeAssistant) -> None:
    hass.states.async_set("sensor.room_temp", "18.0", {"unit_of_measurement": "°C"})
    hass.states.async_set("input_boolean.boiler", "off")
    entry = _house_with_rooms(hass)
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, "boiler_entity": "input_boolean.boiler"}
    )
    rooms = hass.config_entries.subentries

    async def devices(**data):
        result = await rooms.async_init(
            (entry.entry_id, SUBENTRY_ROOM), context={"source": SOURCE_USER}
        )
        result = await rooms.async_configure(result["flow_id"], {"name": "Den", "source": "switch"})
        return await rooms.async_configure(result["flow_id"], data)

    result = await devices(switches=[], use_house_source=False)
    assert result["errors"] == {"switches": "no_relay_needs_source"}
    result = await devices(switches=[], use_house_source=True)
    assert not result.get("errors")
    result = await _until(hass, result, rooms, stop={"sensors"})
    result = await rooms.async_configure(
        result["flow_id"], {"temperature_sensors": [], "occupancy_sensors": [], "room_users": []}
    )
    assert result["errors"] == {"temperature_sensors": "sensor_required"}


async def test_a_house_without_a_heat_source_needs_a_relay(hass: HomeAssistant) -> None:
    entry = _house_with_rooms(hass)
    rooms = hass.config_entries.subentries
    result = await rooms.async_init(
        (entry.entry_id, SUBENTRY_ROOM), context={"source": SOURCE_USER}
    )
    result = await rooms.async_configure(result["flow_id"], {"name": "Den", "source": "switch"})
    result = await rooms.async_configure(result["flow_id"], {"switches": []})
    assert result["errors"] == {"switches": "no_devices"}
    assert DOMAIN
