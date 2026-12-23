"""Desk height."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import UnitOfLength
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import UrdhoConfigEntry
from .entity import DeskEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: UrdhoConfigEntry, add: AddConfigEntryEntitiesCallback
) -> None:
    add([HeightSensor(entry.runtime_data, "height")])


class HeightSensor(DeskEntity, SensorEntity):
    _attr_name = "Height"
    _attr_icon = "mdi:human-male-height-variant"
    _attr_device_class = SensorDeviceClass.DISTANCE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfLength.CENTIMETERS
    _attr_suggested_display_precision = 1

    @property
    def native_value(self) -> float | None:
        return None if self.coordinator.data is None else self.coordinator.data / 10
