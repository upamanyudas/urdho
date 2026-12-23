"""Preset recall, save-to-preset, and connect/disconnect."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import DeskCoordinator, UrdhoConfigEntry
from .entity import DeskEntity


@dataclass(frozen=True, kw_only=True)
class DeskButtonDescription(ButtonEntityDescription):
    press: Callable[[DeskCoordinator], Awaitable[Any]]
    always_available: bool = False


BUTTONS = [
    *(
        DeskButtonDescription(
            key=f"preset_{n}",
            name=f"Preset {n}",
            icon=f"mdi:numeric-{n}-box",
            press=lambda c, i=n - 1: c.async_preset(i),
        )
        for n in (1, 2, 3)
    ),
    *(
        DeskButtonDescription(
            key=f"save_preset_{n}",
            name=f"Save to preset {n}",
            icon="mdi:content-save",
            entity_category=EntityCategory.CONFIG,
            press=lambda c, i=n - 1: c.async_save_preset(i, c.data),
        )
        for n in (1, 2, 3)
    ),
    DeskButtonDescription(
        key="connect",
        name="Connect",
        icon="mdi:bluetooth-connect",
        entity_category=EntityCategory.CONFIG,
        press=lambda c: c.async_connect(),
        always_available=True,
    ),
    DeskButtonDescription(
        key="disconnect",
        name="Disconnect",
        icon="mdi:bluetooth-off",
        entity_category=EntityCategory.CONFIG,
        press=lambda c: c.async_disconnect(),
        always_available=True,
    ),
]


async def async_setup_entry(
    hass: HomeAssistant, entry: UrdhoConfigEntry, add: AddConfigEntryEntitiesCallback
) -> None:
    add(DeskButton(entry.runtime_data, description) for description in BUTTONS)


class DeskButton(DeskEntity, ButtonEntity):
    entity_description: DeskButtonDescription

    def __init__(self, coordinator: DeskCoordinator, description: DeskButtonDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def available(self) -> bool:
        return self.entity_description.always_available or super().available

    async def async_press(self) -> None:
        await self.entity_description.press(self.coordinator)
