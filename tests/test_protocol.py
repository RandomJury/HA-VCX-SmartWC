"""Tests of the wire protocol."""

import pytest

from custom_components.vcx_smartwc.protocol import (
    Command,
    FrameReader,
    build_command,
    decode_status,
)

from .conftest import status


def test_known_frames() -> None:
    """These frames were worked out by hand from the documented format."""
    assert build_command(Command.FULL_FLUSH).hex() == "aa080207000000bb"
    assert build_command(Command.QUERY_STATUS).hex() == "aa0802ff000000b3"
    assert build_command(Command.WATER_TEMPERATURE, 2).hex() == "aa080210020000c6"


@pytest.mark.parametrize("value", [-1, 256])
def test_rejects_values_outside_one_byte(value: int) -> None:
    with pytest.raises(ValueError):
        build_command(1, value)


def test_reader_handles_joined_split_and_damaged_frames() -> None:
    reader = FrameReader()
    one, two = status(1, 1), status(2, 2)
    assert reader.feed(one + two) == [one, two]
    assert reader.feed(one[:3]) == []
    assert reader.feed(one[3:]) == [one]
    damaged = one[:-1] + bytes((one[-1] ^ 1,))
    assert reader.feed(damaged + two) == [two]
    assert reader.feed(b"\x00\xaa\x08" + one) == [one]


def test_decoding() -> None:
    assert decode_status(status(1, 0x02, 0x04, 0x01))[1]["occupied"] is True
    assert decode_status(status(1, 0x02, 0x04, 0x01))[1]["night_light"] is True
    assert decode_status(status(1, 0x02, 0x04, 0x01))[1]["full_flush_mode"] == 1
    assert decode_status(status(2, 0x24, 0x48, 0x50))[1] == {
        "water_temperature_level": 1,
        "dryer_temperature_level": 1,
        "seat_temperature_level": 2,
        "water_pressure": 2,
        "ambient_light_brightness": 50,
    }
    assert decode_status(status(3, 40, 60, 0x23))[1] == {
        "air_percentage": 40,
        "water_percentage": 60,
        "radar_level": 2,
        "lid_close_time": 3,
    }
    assert decode_status(status(9, 1, 2, 3)) == (9, {})
