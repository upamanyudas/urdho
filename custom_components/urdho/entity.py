"""Shared base for desk entities."""

from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import DeskCoordinator


class DeskEntity(CoordinatorEntity[DeskCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: DeskCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_{key}"
        self._attr_device_info = DeviceInfo(
            connections={(CONNECTION_BLUETOOTH, coordinator.address)},
            manufacturer="SAJ",
            model="Smart Control Box",
            name=coordinator.config_entry.title,
            sw_version=coordinator.firmware,
        )

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.desk.is_connected
