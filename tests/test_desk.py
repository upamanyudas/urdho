"""Frames checked against what a real SAJ SC01 box accepted and replied."""

import importlib.util
from pathlib import Path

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
