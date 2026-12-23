"""Preset heights, editable."""

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.const import EntityCategory, UnitOfLength
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import DeskCoordinator, UrdhoConfigEntry
from .entity import DeskEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: UrdhoConfigEntry, add: AddConfigEntryEntitiesCallback
) -> None:
    add(PresetHeight(entry.runtime_data, index) for index in range(3))


class PresetHeight(DeskEntity, NumberEntity):
    _attr_icon = "mdi:arrow-expand-vertical"
    _attr_device_class = NumberDeviceClass.DISTANCE
    _attr_native_unit_of_measurement = UnitOfLength.CENTIMETERS
    _attr_native_step = 0.1
    _attr_mode = NumberMode.BOX
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: DeskCoordinator, index: int) -> None:
        super().__init__(coordinator, f"preset_{index + 1}_height")
        self._index = index
        self._attr_name = f"Preset {index + 1} height"

    @property
    def native_min_value(self) -> float:
        return self.coordinator.bottom / 10

    @property
    def native_max_value(self) -> float:
        return self.coordinator.top / 10

    @property
    def native_value(self) -> float:
        return self.coordinator.presets[self._index] / 10

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_save_preset(self._index, round(value * 10))
