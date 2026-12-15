"""Setup mistakes told in Repairs (Settings → Repairs).

Only what is certainly a mistake, from the settings alone, never from what a
device reports. Messages only: no decision changes because of them. Each goes
away by itself once the setting is fixed.

- ``room_heats_nothing``: a relay room without a relay, in a house without a
  heat source (or not heated from it): nothing heats the room. The form stops
  this; it happens when the heat source of the house is removed later.
- ``room_circuit_missing``: a room on a circuit relay that is no longer a
  circuit of the house: the room is taken as having no circuit, so its radiators
  may never get water while the room thinks it heats.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.helpers import issue_registry as ir

from .const import CONF_CIRCUIT, DOMAIN, SOURCE_SWITCH
from .util import as_list

if TYPE_CHECKING:
    from .house import House


def problems(house: House) -> list[tuple[str, Any, dict[str, str]]]:
    """(code, room, placeholders) of every setup mistake of the house."""
    found: list[tuple[str, Any, dict[str, str]]] = []
    for room in house.rooms.values():
        if (
            room.source == SOURCE_SWITCH
            and not as_list(room.config.get("switches"))
            and not (house.source_entity and room.uses_house_source)
        ):
            found.append(("room_heats_nothing", room, {}))
        circuit = room.config.get(CONF_CIRCUIT)
        if circuit and room.uses_house_source and circuit not in house.circuits:
            found.append(("room_circuit_missing", room, {"circuit": str(circuit)}))
    return found


def _issue_id(house: House, room_id: str, code: str) -> str:
    return f"setup_{house.entry.entry_id}_{room_id}_{code}"


def check(house: House) -> None:
    """Create the issues found, remove the ones that are fixed."""
    hass = house.hass
    current: set[str] = set()
    for code, room, placeholders in problems(house):
        iid = _issue_id(house, room.id, code)
        current.add(iid)
        ir.async_create_issue(
            hass,
            DOMAIN,
            iid,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=code,
            translation_placeholders={
                "room": room.name,
                "house": house.entry.title,
                **placeholders,
            },
        )
    prefix = f"setup_{house.entry.entry_id}_"
    for domain, iid in list(ir.async_get(hass).issues):
        if domain == DOMAIN and iid.startswith(prefix) and iid not in current:
            ir.async_delete_issue(hass, DOMAIN, iid)


def remove_issues(hass: Any, entry_id: str) -> None:
    """Remove the setup issues of a house (when it is deleted)."""
    prefix = f"setup_{entry_id}_"
    for domain, iid in list(ir.async_get(hass).issues):
        if domain == DOMAIN and iid.startswith(prefix):
            ir.async_delete_issue(hass, DOMAIN, iid)
