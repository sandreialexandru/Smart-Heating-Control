"""The picture of a room, chosen in its settings: none by default, on the Decision sensor for the card."""

from __future__ import annotations

from pathlib import Path

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from custom_components.advanced_climate.const import ROOM_PICTURES
from tests.ha.test_ha_setup import _setup


async def _picture(hass: HomeAssistant, freezer: FrozenDateTimeFactory, **extra):
    entry = await _setup(hass, freezer, **extra)
    value = hass.states.get("sensor.bedroom_decision").attributes["picture"]
    return entry, value


async def test_no_picture_by_default(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """A room saved before the option, and the choice in its form."""
    entry, value = await _picture(hass, freezer)
    assert value is None
    room = next(iter(entry.subentries.values()))
    result = await entry.start_subentry_reconfigure_flow(hass, room.subentry_id)
    assert result["step_id"] == "basics"
    field = next(k for k in result["data_schema"].schema if k == "room_picture")
    assert field.default() == "none"
    options = result["data_schema"].schema[field].config["options"]
    assert options == ["none", *ROOM_PICTURES, "media"]
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_the_picture_chosen(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    entry, value = await _picture(hass, freezer, room_picture="office")
    assert value == "office"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_an_unknown_picture_is_none(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, value = await _picture(hass, freezer, room_picture="castle")
    assert value is None
    assert await hass.config_entries.async_unload(entry.entry_id)


IMAGE = {
    "media_content_id": "media-source://media_source/local/bedroom.jpg",
    "media_content_type": "image/jpeg",
}


def _media(hass: HomeAssistant, folder: Path) -> None:
    """A media folder: one image of the limit, one over it, a format browsers do not show."""
    hass.config.media_dirs = {"local": str(folder)}
    (folder / "limit.jpg").write_bytes(b"0" * 1_000_000)
    (folder / "large.jpg").write_bytes(b"0" * 1_000_001)
    (folder / "photo.tiff").write_bytes(b"0")


async def test_only_a_small_image_that_browsers_show(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, tmp_path: Path
) -> None:
    """Refused: over 1 MB, another format, gone, not a file. The limit itself is accepted."""
    _media(hass, tmp_path)
    assert await async_setup_component(hass, "media_source", {})
    entry, _ = await _picture(hass, freezer)
    room = next(iter(entry.subentries.values()))
    configure = hass.config_entries.subentries.async_configure
    result = await entry.start_subentry_reconfigure_flow(hass, room.subentry_id)
    result = await configure(
        result["flow_id"],
        {"name": "Bedroom", "source": room.data["source"], "room_picture": "media"},
    )

    async def choose(name: str):
        return await configure(
            result["flow_id"],
            {
                "room_picture_media": {
                    "media_content_id": f"media-source://{name}",
                    "media_content_type": "image/jpeg",
                }
            },
        )

    answer = await choose("media_source/local/large.jpg")
    assert answer["errors"] == {"room_picture_media": "picture_too_large"}
    assert answer["description_placeholders"] == {"size": "1.1"}
    for name in ("media_source/local/photo.tiff", "media_source/local/gone.jpg", "nothing/x"):
        answer = await choose(name)
        assert answer["step_id"] == "picture"
        assert answer["errors"] == {"room_picture_media": "picture_not_usable"}, name
    assert (await choose("media_source/local/limit.jpg"))["step_id"] == "devices"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_a_picture_from_the_media(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Its id on the sensor; the form asks for the image only for this choice."""
    entry, value = await _picture(hass, freezer, room_picture="media", room_picture_media=IMAGE)
    assert value == IMAGE["media_content_id"]
    room = next(iter(entry.subentries.values()))
    basics = {"name": "Bedroom", "source": room.data["source"]}
    configure = hass.config_entries.subentries.async_configure

    result = await entry.start_subentry_reconfigure_flow(hass, room.subentry_id)
    result = await configure(result["flow_id"], {**basics, "room_picture": "media"})
    assert result["step_id"] == "picture"
    field = next(iter(result["data_schema"].schema))
    assert field.description == {"suggested_value": IMAGE}
    result = await configure(result["flow_id"], {"room_picture_media": IMAGE})
    assert result["step_id"] == "devices"

    result = await entry.start_subentry_reconfigure_flow(hass, room.subentry_id)
    result = await configure(result["flow_id"], {**basics, "room_picture": "office"})
    assert result["step_id"] == "devices"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_media_without_an_image_is_none(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, value = await _picture(hass, freezer, room_picture="media")
    assert value is None
    assert await hass.config_entries.async_unload(entry.entry_id)
