"""Frames checked against what a real SAJ SC01 box accepted and replied."""

from custom_components.urdho.desk import (
    HEIGHT,
    MOVE,
    READ,
    STOP,
    UP,
    WRITE,
    crc16,
    frame,
    parse,
)


def test_frames() -> None:
    assert crc16(b"123456789") == 0x29B1  # CCITT-FALSE check value
    assert frame(READ, HEIGHT, 1).hex() == "010320040001" + "5ecd"
    assert frame(WRITE, MOVE, UP).hex() == "010610010001" + "ba83"
    assert frame(WRITE, MOVE, STOP).hex() == "010610010002" + "8ae0"


def test_parse() -> None:
    assert parse(READ, bytes.fromhex("0103020279c73d")) == 633  # mm
    assert parse(WRITE, bytes.fromhex("010610010001ba83")) == 1  # write echo
    assert parse(READ, bytes.fromhex("0103020279c73e")) is None  # bad CRC
    assert parse(READ, bytes.fromhex("010610010001ba83")) is None  # not a read reply


if __name__ == "__main__":
    test_frames()
    test_parse()
    print("ok")
