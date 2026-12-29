"""The devices that left the rooms while SHC had them on.

A relay, an on / off thermostat or a second device taken out of its room (or whose
room was deleted) is no longer looked at by anyone: left on, it would heat until a
person notices. SHC turns it off once, after the room is saved, only when it was SHC
that turned it on; one a person turned on, or one SHC still uses (another room, the
heat source, a circuit, another house), is left alone.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

from homeassistant.const import (
    ATTR_ENTITY_ID,
    ATTR_TEMPERATURE,
    SERVICE_TURN_OFF,
    STATE_OFF,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .const import (
    CONF_BOILER_ENTITY,
    CONF_CIRCUITS,
    CONF_CLIMATES,
    CONF_SECOND_DEVICES,
    CONF_SECONDARY_SOURCE,
    CONF_SOURCE,
    CONF_SWITCHES,
    DOMAIN,
    ROOM_DEFAULTS,
    SOURCE_SWITCH,
    SUBENTRY_ROOM,
    VERIFY_DELAY,
)
from .room_second import _is_on, _off_at_minimum
from .util import as_list, call_service, float_attr, valid

# The same logger as the rest of the house, so the log lines keep their name.
_LOGGER = logging.getLogger(__name__.rsplit(".", 1)[0] + ".house")


class HouseRelease:
    """The devices that left the rooms while SHC had them on (mixin of the house)."""

    def _init_release(self) -> None:
        # Still to be turned off: {entity: when it was last tried}.
        self.released: dict[str, datetime | None] = {}

    def _find_released(self, waiting: Any, stored_rooms: dict[str, Any]) -> None:
        """At the start (also after a room is saved): the devices SHC had on in the
        rooms, as saved, that it no longer uses; with those still ``waiting``."""
        on = {str(entity_id) for entity_id in waiting or []}
        for stored in stored_rooms.values():
            on |= {str(e) for e in stored.get("relays_on") or []}
            on |= {str(e) for e in (stored.get("second") or {}).get("on") or []}
        if not on:
            return
        used = self._used_devices()
        self.released = dict.fromkeys(sorted(on - used))
        # Moved to be the relay of a room of this house: SHC's there too.
        for room in self.rooms.values():
            room.relays_on |= on & set(room.on_off_devices)

    def _used_devices(self) -> set[str]:
        """Every device SHC commands, in all its houses (from the settings)."""
        used: set[str] = set()
        for entry in self.hass.config_entries.async_entries(DOMAIN, include_disabled=False):
            options = {**entry.data, **entry.options}
            if options.get(CONF_BOILER_ENTITY):
                used |= {options[CONF_BOILER_ENTITY], options.get(CONF_SECONDARY_SOURCE) or ""}
            used |= set(as_list(options.get(CONF_CIRCUITS)))
            for subentry in entry.subentries.values():
                if subentry.subentry_type != SUBENTRY_ROOM:
                    continue
                data = {**ROOM_DEFAULTS, **subentry.data}
                own = CONF_SWITCHES if data[CONF_SOURCE] == SOURCE_SWITCH else CONF_CLIMATES
                used |= set(as_list(data.get(own))) | set(as_list(data.get(CONF_SECOND_DEVICES)))
        return used

    async def _async_turn_off_released(self, now: datetime) -> None:
        """Turn off, once, what left the rooms; one unavailable when it is back."""
        for entity_id, tried in list(self.released.items()):
            state = self.hass.states.get(entity_id)
            if not valid(state):
                continue
            assert state is not None
            if (
                not _is_on(state)
                or self.unmanaged_mode(entity_id) is not None  # set to cool by hand
                or (entity_id.startswith("climate.") and _off_at_minimum(state))
            ):
                del self.released[entity_id]
                continue
            if tried is not None and now - tried < timedelta(seconds=VERIFY_DELAY):
                continue  # the command failed a moment ago
            domain, service = entity_id.split(".", 1)[0], SERVICE_TURN_OFF
            data: dict[str, Any] = {ATTR_ENTITY_ID: entity_id}
            if domain == "climate":
                if STATE_OFF in (state.attributes.get("hvac_modes") or []):
                    service, data["hvac_mode"] = "set_hvac_mode", STATE_OFF
                elif (minimum := float_attr(state, "min_temp")) is not None:
                    # No off mode: its minimum, as SHC turns off a second device.
                    service, data[ATTR_TEMPERATURE] = "set_temperature", minimum
                else:
                    del self.released[entity_id]
                    continue
            log = _LOGGER.warning if tried is None else _LOGGER.debug
            self.released[entity_id] = dt_util.utcnow()
            try:
                await call_service(self.hass, domain, service, data, context=self.new_context())
            except (HomeAssistantError, ValueError) as err:
                log("Could not turn off %s, no longer in a room: %s", entity_id, err)
                continue
            del self.released[entity_id]
            _LOGGER.info(
                "%s: %s is no longer in a room and SHC had it on: turned off",
                self.entry.title,
                entity_id,
            )
