"""Keeps one desk connected and its height fresh."""

import asyncio
from contextlib import suppress
from datetime import timedelta
import logging

from bleak.exc import BleakError

from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DEFAULT_HEIGHT_CM, DEFAULT_TARGET
from .desk import BOTTOM, HEIGHT, LOCK, MOVE, PRESET_GO, PRESET_HEIGHT, STOP, TOP, Desk

_LOGGER = logging.getLogger(__name__)
IDLE = timedelta(seconds=30)  # notices handset moves
FAST = timedelta(seconds=0.5)  # while the height changes
STILL_POLLS = 6  # unchanged reads before going idle again
MAX_MISSES = 4  # failed polls in a row before entities go unavailable

type UrdhoConfigEntry = ConfigEntry[DeskCoordinator]


class DeskCoordinator(DataUpdateCoordinator[int | None]):
    """Height in mm. Limits, presets and lock are read on connect."""

    config_entry: UrdhoConfigEntry

    def __init__(self, hass: HomeAssistant, entry: UrdhoConfigEntry, address: str) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=entry.title, update_interval=IDLE)
        self.address = address
        self.desk = Desk(self._disconnected)
        self.expected_connected = True
        self.top = self.bottom = 0
        self.presets = [0, 0, 0]
        self.locked: bool | None = None  # write-only on the box: unknown until set
        self.firmware: str | None = None
        self._still = STILL_POLLS
        self._misses = 0
        self._move: asyncio.Task | None = None
        self._cut_off = False  # link dropped mid-move

    async def async_connect(self) -> None:
        self.expected_connected = True
        await self.async_refresh()
        if not self.last_update_success:
            raise HomeAssistantError(str(self.last_exception))

    @callback
    def _disconnected(self) -> None:
        self._cut_off |= self.desk.moving != 0 or self.update_interval == FAST
        # Desk adverts never change. Forget them so the next one calls back (HA 2026.5+).
        if forget := getattr(bluetooth, "async_clear_advertisement_history", None):
            forget(self.hass, self.address)
        self.async_update_listeners()

    async def _async_connect(self) -> None:
        device = bluetooth.async_ble_device_from_address(self.hass, self.address, connectable=True)
        if device is None:
            raise UpdateFailed(f"{self.address} is out of Bluetooth range")
        try:
            await self.desk.connect(device)
            if self._cut_off:  # the box keeps driving after a dropped link
                await self.desk.write(MOVE, STOP)
                self._cut_off = False
            self.top, self.bottom = await self.desk.read(TOP), await self.desk.read(BOTTOM)
            self.presets = [await self.desk.read(reg) for reg in PRESET_HEIGHT]
            self.firmware = self.firmware or await self.desk.firmware()
        except BaseException:
            await self.desk.disconnect()
            raise

    async def async_disconnect(self) -> None:
        self.expected_connected = False
        if self._move:
            self._move.cancel()
            await asyncio.wait([self._move])
        # Dropping the link mid-move leaves the desk running: stop presets too.
        with suppress(TimeoutError, BleakError, ConnectionError):
            await self.desk.write(MOVE, STOP)
        await self.desk.disconnect()
        self.async_update_listeners()

    async def _async_update_data(self) -> int | None:
        if not self.desk.is_connected:
            self.update_interval = IDLE  # retry every 30 s
            if not self.expected_connected:
                return self.data
            try:
                await self._async_connect()
            except (TimeoutError, BleakError, ConnectionError) as err:
                raise UpdateFailed(f"Can't connect to {self.address}: {err}") from err
        try:
            height = await self.desk.read(HEIGHT)
        except (TimeoutError, BleakError, ConnectionError) as err:
            # A weak link drops replies, mostly while the motor runs: keep the last height.
            self._misses += 1
            if self._misses < MAX_MISSES:
                return self.data
            raise UpdateFailed(f"Height read failed: {err}") from err
        self._misses = 0
        self._still = 0 if height != self.data else self._still + 1
        self.update_interval = FAST if self._still < STILL_POLLS else IDLE
        return height

    async def async_fast_poll(self) -> None:
        self._still = 0
        await self.async_refresh()

    @callback
    def async_goto(self, target: int) -> None:
        if self._move:
            self._move.cancel()
        self._move = self.config_entry.async_create_background_task(
            self.hass, self._goto(target), "urdho goto"
        )

    async def _goto(self, target: int) -> None:
        try:
            await self.desk.goto(target, self.async_set_updated_data)
        finally:
            await self.async_fast_poll()

    async def async_stop(self) -> None:
        if self._move and not self._move.done():
            self._move.cancel()  # its finally sends Stop
        else:
            await self.desk.write(MOVE, STOP)
            await self.async_fast_poll()

    def target_mm(self, posture: str) -> int:
        """Where Sitting or Standing points: a preset's height, or a fixed height."""
        options = self.config_entry.options
        choice = options.get(posture, DEFAULT_TARGET[posture])
        if choice == "height":
            return round(options.get(f"{posture}_height", DEFAULT_HEIGHT_CM[posture]) * 10)
        return self.presets[int(choice[-1]) - 1]

    async def async_go(self, posture: str) -> None:
        choice = self.config_entry.options.get(posture, DEFAULT_TARGET[posture])
        if choice == "height":
            self.async_goto(self.target_mm(posture))
        else:  # the box drives to its own presets
            await self.async_preset(int(choice[-1]) - 1)

    async def async_preset(self, index: int) -> None:
        await self.desk.write(PRESET_GO[index], 1)
        await self.async_fast_poll()

    async def async_save_preset(self, index: int, mm: int) -> None:
        await self.desk.write(PRESET_HEIGHT[index], mm)
        self.presets[index] = await self.desk.read(PRESET_HEIGHT[index])
        self.async_update_listeners()

    async def async_set_lock(self, locked: bool) -> None:
        await self.desk.write(LOCK, 0 if locked else 1)
        self.locked = locked
        self.async_update_listeners()
