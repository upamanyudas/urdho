"""The desk as a cover: open = top, closed = bottom."""

from typing import Any

from homeassistant.components.cover import ATTR_POSITION, CoverEntity, CoverEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import UrdhoConfigEntry
from .entity import DeskEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: UrdhoConfigEntry, add: AddConfigEntryEntitiesCallback
) -> None:
    add([DeskCover(entry.runtime_data, "cover")])


class DeskCover(DeskEntity, CoverEntity):
    _attr_name = None
    _attr_icon = "mdi:desk"
    _attr_supported_features = (
        CoverEntityFeature.OPEN
        | CoverEntityFeature.CLOSE
        | CoverEntityFeature.STOP
        | CoverEntityFeature.SET_POSITION
    )

    @property
    def current_cover_position(self) -> int | None:
        c = self.coordinator
        if c.data is None or c.top <= c.bottom:
            return None
        return round(min(max((c.data - c.bottom) / (c.top - c.bottom), 0), 1) * 100)

    @property
    def is_closed(self) -> bool | None:
        position = self.current_cover_position
        return None if position is None else position == 0

    @property
    def is_opening(self) -> bool:
        return self.coordinator.desk.moving > 0

    @property
    def is_closing(self) -> bool:
        return self.coordinator.desk.moving < 0

    async def async_open_cover(self, **kwargs: Any) -> None:
        self.coordinator.async_goto(self.coordinator.top)

    async def async_close_cover(self, **kwargs: Any) -> None:
        self.coordinator.async_goto(self.coordinator.bottom)

    async def async_stop_cover(self, **kwargs: Any) -> None:
        await self.coordinator.async_stop()

    async def async_set_cover_position(self, **kwargs: Any) -> None:
        c = self.coordinator
        c.async_goto(c.bottom + round(kwargs[ATTR_POSITION] / 100 * (c.top - c.bottom)))
