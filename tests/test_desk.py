"""Protocol and client behaviour, against a fake box that answers like a real SAJ SC01."""

import asyncio
import importlib.util
from pathlib import Path

import pytest

# desk.py alone, so CI needs bleak but not all of Home Assistant
_path = Path(__file__).parents[1] / "custom_components/urdho/desk.py"
_spec = importlib.util.spec_from_file_location("desk", _path)
desk = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(desk)


def test_frames() -> None:
    assert desk.crc16(b"123456789") == 0x29B1  # CCITT-FALSE check value
    assert desk.frame(desk.READ, desk.HEIGHT, 1).hex() == "010320040001" + "5ecd"
    assert desk.frame(desk.WRITE, desk.MOVE, desk.UP).hex() == "010610010001" + "ba83"
    assert desk.frame(desk.WRITE, desk.MOVE, desk.STOP).hex() == "010610010002" + "8ae0"


def test_parse() -> None:
    assert desk.parse(desk.READ, bytes.fromhex("0103020279c73d")) == 633  # mm
    assert desk.parse(desk.WRITE, bytes.fromhex("010610010001ba83")) == 1  # write echo
    assert desk.parse(desk.READ, bytes.fromhex("0103020279c73e")) is None  # bad CRC
    assert desk.parse(desk.READ, bytes.fromhex("010610010001ba83")) is None  # not a read reply


class FakeDesk:
    """Answers frames like the box; can drop replies or go silent."""

    def __init__(self, desk_obj, height: int, step=0, drop=0, late=(), regs=None) -> None:
        self.desk, self.height, self.step, self.drop = desk_obj, height, step, drop
        self.late, self.regs = list(late), regs or {}  # reply delays, fixed registers
        self.sent: list[bytes] = []
        self.silent = False
        self.is_connected = True

    async def write_gatt_char(self, _uuid: str, data: bytes, response: bool) -> None:
        self.sent.append(data)
        if self.drop or self.silent:
            self.drop = max(0, self.drop - 1)
            return
        if data[1] == desk.READ:
            self.height += self.step
            value = self.regs.get(int.from_bytes(data[2:4]), self.height)
            body = bytes([1, desk.READ, 2]) + value.to_bytes(2)
            reply = body + desk.crc16(body).to_bytes(2)
        else:
            reply = data  # writes are echoed
        delay = self.late.pop(0) if self.late else 0
        if delay:
            asyncio.get_running_loop().call_later(delay, self.desk._on_data, None, bytearray(reply))
        else:
            self.desk._on_data(None, bytearray(reply))


def _desk(**fake) -> tuple:
    d = desk.Desk(lambda: None)
    d._client = FakeDesk(d, **fake)
    return d, d._client


def test_resends_a_lost_reply(monkeypatch) -> None:
    monkeypatch.setattr(desk, "REPLY_S", 0.01)
    d, fake = _desk(height=633, drop=1)
    assert asyncio.run(d.read(desk.HEIGHT)) == 633
    assert len(fake.sent) == 2


def test_gives_up_after_tries(monkeypatch) -> None:
    monkeypatch.setattr(desk, "REPLY_S", 0.01)
    d, fake = _desk(height=633)
    fake.silent = True
    with pytest.raises(TimeoutError):
        asyncio.run(d.read(desk.HEIGHT))
    assert len(fake.sent) == desk.TRIES


def test_a_late_reply_is_not_taken_for_the_next_register(monkeypatch) -> None:
    monkeypatch.setattr(desk, "REPLY_S", 0.05)
    limits = {desk.TOP: 1250, desk.BOTTOM: 620}
    d, _ = _desk(height=633, regs=limits, late=(0.07, 0, 0.03))

    async def limits_in_turn() -> list[int]:
        return [await d.read(desk.TOP), await d.read(desk.BOTTOM)]

    assert asyncio.run(limits_in_turn()) == [1250, 620]


def test_goto_stops_inside_the_early_stop_margin(monkeypatch) -> None:
    monkeypatch.setattr(asyncio, "sleep", _no_sleep)
    d, fake = _desk(height=600, step=20)
    seen: list[int] = []
    asyncio.run(d.goto(800, seen.append))
    assert 800 - desk.EARLY_STOP_MM <= seen[-1] < 800
    assert fake.sent[-1] == desk.frame(desk.WRITE, desk.MOVE, desk.STOP)


def test_goto_always_stops_when_the_desk_goes_quiet(monkeypatch) -> None:
    monkeypatch.setattr(asyncio, "sleep", _no_sleep)
    monkeypatch.setattr(desk, "REPLY_S", 0.01)
    d, fake = _desk(height=600, step=20)

    def go_quiet(height: int) -> None:
        fake.silent = height >= 700

    with pytest.raises(TimeoutError):
        asyncio.run(d.goto(1000, go_quiet))
    assert fake.sent[-1] == desk.frame(desk.WRITE, desk.MOVE, desk.STOP)


async def _no_sleep(_: float) -> None:
    pass
