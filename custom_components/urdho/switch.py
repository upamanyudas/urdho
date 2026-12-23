"""Standing and Sitting (made for HomeKit and Siri), and the handset child lock."""

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import SIT, STAND
from .coordinator import DeskCoordinator, UrdhoConfigEntry
from .entity import DeskEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: UrdhoConfigEntry, add: AddConfigEntryEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    add(
        [
            PostureSwitch(coordinator, STAND),
            PostureSwitch(coordinator, SIT),
            ChildLockSwitch(coordinator, "child_lock"),
        ]
    )


class PostureSwitch(DeskEntity, SwitchEntity):
    """On at its posture (judged by the midpoint of sit and stand). Off goes to the other."""

    def __init__(self, coordinator: DeskCoordinator, posture: str) -> None:
        standing = posture == STAND
        super().__init__(coordinator, "standing" if standing else "sitting")
        self._posture, self._other = (STAND, SIT) if standing else (SIT, STAND)
        self._attr_name = "Standing" if standing else "Sitting"
        self._attr_icon = "mdi:human-handsup" if standing else "mdi:chair-rolling"

    @property
    def is_on(self) -> bool | None:
        c = self.coordinator
        if c.data is None:
            return None
        midpoint = (c.target_mm(SIT) + c.target_mm(STAND)) / 2
        return (c.data >= midpoint) == (self._posture == STAND)

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_go(self._posture)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_go(self._other)


class ChildLockSwitch(DeskEntity, SwitchEntity):
    _attr_name = "Child lock"
    _attr_icon = "mdi:lock"
    _attr_entity_category = EntityCategory.CONFIG

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.locked

    @property
    def assumed_state(self) -> bool:
        return self.coordinator.locked is None

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_lock(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_lock(False)
