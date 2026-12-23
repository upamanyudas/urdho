"""Standing (sit/stand presets, made for HomeKit) and the handset child lock."""

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_SIT_PRESET, CONF_STAND_PRESET
from .coordinator import UrdhoConfigEntry
from .entity import DeskEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: UrdhoConfigEntry, add: AddConfigEntryEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    add([StandingSwitch(coordinator, "standing"), ChildLockSwitch(coordinator, "child_lock")])


class StandingSwitch(DeskEntity, SwitchEntity):
    """On above the midpoint of the sit and stand presets."""

    _attr_name = "Standing"
    _attr_icon = "mdi:human-handsup"

    def _preset(self, key: str, default: int) -> int:
        return int(self.coordinator.config_entry.options.get(key, default)) - 1

    @property
    def is_on(self) -> bool | None:
        c = self.coordinator
        if c.data is None:
            return None
        sit, stand = (
            c.presets[self._preset(CONF_SIT_PRESET, 1)],
            c.presets[self._preset(CONF_STAND_PRESET, 2)],
        )
        return c.data >= (sit + stand) / 2

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_preset(self._preset(CONF_STAND_PRESET, 2))

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_preset(self._preset(CONF_SIT_PRESET, 1))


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
