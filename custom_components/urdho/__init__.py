"""Urdho: SAJ standing desks over Bluetooth."""

from homeassistant.components import bluetooth
from homeassistant.components.bluetooth.match import ADDRESS, BluetoothCallbackMatcher
from homeassistant.const import CONF_ADDRESS, EVENT_HOMEASSISTANT_STOP, Platform
from homeassistant.core import Event, HomeAssistant, callback

from .coordinator import DeskCoordinator, UrdhoConfigEntry

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.COVER,
    Platform.NUMBER,
    Platform.SENSOR,
    Platform.SWITCH,
]


async def async_setup_entry(hass: HomeAssistant, entry: UrdhoConfigEntry) -> bool:
    address = entry.data[CONF_ADDRESS].upper()
    coordinator = DeskCoordinator(hass, entry, address)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    @callback
    def _advertised(*_: object) -> None:
        # The desk only advertises while free: the cue to take it back.
        entry.async_create_background_task(
            hass, coordinator.async_request_refresh(), "urdho reconnect"
        )

    async def _stop(_: Event) -> None:
        await coordinator.async_disconnect()

    entry.async_on_unload(
        bluetooth.async_register_callback(
            hass,
            _advertised,
            BluetoothCallbackMatcher({ADDRESS: address}),
            bluetooth.BluetoothScanningMode.ACTIVE,
        )
    )
    entry.async_on_unload(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, _stop))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: UrdhoConfigEntry) -> bool:
    if unloaded := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        await entry.runtime_data.async_disconnect()
    return unloaded
