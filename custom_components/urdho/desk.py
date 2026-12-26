"""SAJ desk control box over BLE, as spoken by SAJ's I.E. Control app.

Frames are Modbus-style (01 03 = read, 01 06 = write) plus CRC16/CCITT-FALSE.
Values are in mm.
"""

import asyncio
from collections.abc import Callable
import logging

from bleak.backends.device import BLEDevice
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection

CTRL = "0000ffb1-0000-1000-8000-00805f9b34fb"  # phone mode + heartbeat
DATA = "0000ffb2-0000-1000-8000-00805f9b34fb"  # frames
FIRMWARE = "00002a26-0000-1000-8000-00805f9b34fb"

READ, WRITE = 0x03, 0x06
MOVE = 0x1001  # 1 up, 2 stop, 3 down. Never 4: bottom reset.
UP, STOP, DOWN = 1, 2, 3
PRESET_GO = (0x1002, 0x1003, 0x1004)  # 1 = go
LOCK = 0x1006  # write-only: 0 locks, 1 unlocks
PRESET_HEIGHT = (0x2001, 0x2002, 0x2003)
HEIGHT = 0x2004
TOP, BOTTOM = 0x2006, 0x2007

EARLY_STOP_MM = 30  # calibration: coast + poll lag at ~55 mm/s overshot 20 mm at 10
FULL_STROKE_S = 60
REPLY_S = 1  # replies take ~0.2 s; weak links drop some
TRIES = 3  # every request is safe to resend

_LOGGER = logging.getLogger(__name__)


def crc16(data: bytes) -> int:
    """CRC16/CCITT-FALSE."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = (crc << 1 ^ 0x1021 if crc & 0x8000 else crc << 1) & 0xFFFF
    return crc


def frame(func: int, reg: int, val: int) -> bytes:
    """Build a request frame."""
    body = bytes([0x01, func]) + reg.to_bytes(2, "big") + val.to_bytes(2, "big")
    return body + crc16(body).to_bytes(2, "big")


def parse(func: int, data: bytes) -> int | None:
    """Value from a reply: read = 01 03 02 VVVV, write echo = 01 06 RRRR VVVV."""
    if len(data) < 7 or data[1] != func or crc16(data[:-2]) != int.from_bytes(data[-2:]):
        return None
    return int.from_bytes(data[3:5] if func == READ else data[4:6])


class Desk:
    """One desk. A request waits for its reply before the next goes out."""

    def __init__(self, on_disconnect: Callable[[], None]) -> None:
        self._client: BleakClientWithServiceCache | None = None
        self._lock = asyncio.Lock()
        self._reply: asyncio.Future[bytes] | None = None
        self._on_disconnect = on_disconnect
        self.moving = 0  # 1 up, -1 down
        self._late: int | None = None  # register a slow reply may still answer

    @property
    def is_connected(self) -> bool:
        return self._client is not None and self._client.is_connected

    async def connect(self, device: BLEDevice) -> None:
        if self.is_connected:
            return
        self._client = await establish_connection(
            BleakClientWithServiceCache,
            device,
            device.name or device.address,
            disconnected_callback=lambda _: self._on_disconnect(),
        )
        await self._client.start_notify(CTRL, self._on_ctrl)
        await self._client.start_notify(DATA, self._on_data)
        await self._client.write_gatt_char(CTRL, b"\x06\x01", response=False)

    async def disconnect(self) -> None:
        if self._client:
            await self._client.disconnect()
            self._client = None

    async def firmware(self) -> str:
        return (await self._client.read_gatt_char(FIRMWARE)).rstrip(b"\0").decode()

    async def _on_ctrl(self, _: object, data: bytearray) -> None:
        if data[:1] == b"\x05":  # heartbeat: echo it
            await self._client.write_gatt_char(CTRL, b"\x05", response=False)

    def _on_data(self, _: object, data: bytearray) -> None:
        _LOGGER.debug("RX %s", data.hex(" "))
        if self._reply and not self._reply.done():
            self._reply.set_result(bytes(data))

    async def _send(self, func: int, reg: int, val: int) -> int:
        loop = asyncio.get_running_loop()
        request = frame(func, reg, val)
        async with self._lock:
            if func == READ and self._late not in (None, reg):
                await asyncio.sleep(REPLY_S)  # read replies name no register
                self._late = None
            for _ in range(TRIES):
                if not self.is_connected:
                    raise ConnectionError("Desk not connected")
                self._reply = loop.create_future()
                _LOGGER.debug("TX %s", request.hex(" "))
                await self._client.write_gatt_char(DATA, request, response=False)
                try:
                    async with asyncio.timeout(REPLY_S):
                        while (value := parse(func, await self._reply)) is None:
                            self._reply = loop.create_future()
                    return value
                except TimeoutError:
                    _LOGGER.debug("No reply, resending")
                    if func == READ:
                        self._late = reg
        raise TimeoutError(f"No reply from desk for register {reg:#06x}")

    async def read(self, reg: int) -> int:
        return await self._send(READ, reg, 1)

    async def write(self, reg: int, val: int) -> None:
        await self._send(WRITE, reg, val)

    async def goto(self, target: int, on_height: Callable[[int], None]) -> None:
        """Drive to target mm. Up/Down run until Stop, so Stop always follows."""
        height = await self.read(HEIGHT)
        self.moving = 1 if target > height else -1
        loop = asyncio.get_running_loop()
        deadline = loop.time() + FULL_STROKE_S  # out of reach: give up
        try:
            await self.write(MOVE, UP if self.moving > 0 else DOWN)
            while (target - height) * self.moving > EARLY_STOP_MM and loop.time() < deadline:
                await asyncio.sleep(0.3)
                height = await self.read(HEIGHT)
                on_height(height)
        finally:
            self.moving = 0
            await self.write(MOVE, STOP)
