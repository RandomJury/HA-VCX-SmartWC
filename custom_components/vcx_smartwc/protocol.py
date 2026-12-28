"""Wire protocol of the VCX-Knob WC.

This module is pure Python: no Home Assistant, Bluetooth or I/O imports.

Every frame is eight bytes long:

    command  AA 08 02 <command> <d1> <d2> <d3> <checksum>
    status   AA 08 88 <type>    <d1> <d2> <d3> <checksum>

The checksum is the low byte of the sum of the first seven bytes.
Many WCs only accept commands and never send a status frame.

Commands follow the DM Toilet Control app, as documented by the MIT-licensed
projects rafal83/ha-smart-toilet-ble and AidenShaw2020/ha-vcx-knob-mod. The
status frames come from the MIT-licensed NNNNzs/ha-vcx-knob.
"""

from collections.abc import Callable
from enum import IntEnum
from typing import Final

SERVICE_UUID: Final = "0000ffa0-0000-1000-8000-00805f9b34fb"
WRITE_UUID: Final = "0000ffa1-0000-1000-8000-00805f9b34fb"
NOTIFY_UUID: Final = "0000ffa2-0000-1000-8000-00805f9b34fb"

FRAME_SIZE: Final = 8
_COMMAND_PREFIX: Final = bytes((0xAA, 0x08, 0x02))
_STATUS_PREFIX: Final = bytes((0xAA, 0x08, 0x88))

STATUS_TYPES: Final = frozenset(range(1, 7))

type StateValue = bool | int
type State = dict[str, StateValue]


class Command(IntEnum):
    """Command codes, as used by the DM Toilet Control app 1.0.6.

    The last group is not in the app. It comes from ha-vcx-knob.
    """

    FRONT_WASH = 0x01
    REAR_WASH = 0x02
    CHILD_WASH = 0x03
    DRY = 0x04
    LID = 0x05
    SEAT = 0x06
    FLUSH = 0x07
    AUTO_MODE = 0x08
    STOP = 0x09
    POWER = 0x0E
    LIGHT = 0x0F
    WATER_TEMPERATURE = 0x10
    SELF_CLEAN = 0x11
    FOAM = 0x12
    ENERGY_SAVING = 0x13
    MASSAGE = 0x14
    DRYER_TEMPERATURE = 0x20
    WATER_PRESSURE = 0x21
    NOZZLE_POSITION = 0x22
    SEAT_TEMPERATURE = 0x30
    VOLUME_UP = 0x81
    VOLUME_DOWN = 0x82
    FLUSH_TIME_UP = 0x91
    FLUSH_TIME_DOWN = 0x92
    AUTO_NIGHT_LIGHT_ON = 0xA1
    AUTO_NIGHT_LIGHT_OFF = 0xA2
    RADAR_UP = 0xB1
    RADAR_DOWN = 0xB2
    AUTO_FLUSH_ON = 0xC1
    AUTO_FLUSH_OFF = 0xC2
    AUTO_CLOSE_UP = 0xD1
    AUTO_CLOSE_DOWN = 0xD2
    AUTO_FOAM_ON = 0xE1
    AUTO_FOAM_OFF = 0xE2

    LIGHT_FLUSH = 0x17
    NIGHT_LIGHT = 0x1A
    PRE_WET = 0xE3
    QUERY_STATUS = 0xFF


def checksum(data: bytes) -> int:
    """Return the checksum of the first seven bytes of a frame."""
    return sum(data) & 0xFF


def build_command(command: int, d1: int = 0, d2: int = 0, d3: int = 0) -> bytes:
    """Build a command frame. Raises ValueError if a value is not one byte."""
    body = _COMMAND_PREFIX + bytes((command, d1, d2, d3))
    return body + bytes((checksum(body),))


class FrameReader:
    """Rebuild status frames from notifications.

    A notification can hold several frames or only part of one, so bytes are
    buffered and anything that is not a valid status frame is skipped.
    """

    def __init__(self) -> None:
        """Initialize an empty buffer."""
        self._buffer = bytearray()

    def reset(self) -> None:
        """Drop buffered bytes, for example after a reconnect."""
        self._buffer.clear()

    def feed(self, data: bytes) -> list[bytes]:
        """Add received bytes and return every complete, valid status frame."""
        self._buffer.extend(data)
        frames: list[bytes] = []
        while len(self._buffer) >= FRAME_SIZE:
            frame = bytes(self._buffer[:FRAME_SIZE])
            if frame.startswith(_STATUS_PREFIX) and checksum(frame[:7]) == frame[7]:
                frames.append(frame)
                del self._buffer[:FRAME_SIZE]
            else:
                del self._buffer[0]
        return frames


def _decode_flags(d1: int, d2: int, d3: int) -> State:
    return {
        "flush_active": bool(d1 & 0x80),
        "seat_flag": bool(d1 & 0x40),
        "foam_active": bool(d1 & 0x20),
        "air_active": bool(d1 & 0x10),
        "radar_enabled": bool(d1 & 0x08),
        "voice_enabled": bool(d1 & 0x04),
        "occupied": bool(d1 & 0x02),
        "energy_saving": bool(d1 & 0x01),
        "water_surface": bool(d2 & 0x80),
        "auto_ambient_light": bool(d2 & 0x40),
        "ambient_light": bool(d2 & 0x20),
        "breathing_light": bool(d2 & 0x10),
        "night_light": bool(d2 & 0x04),
        "pre_wet_enabled": bool(d3 & 0x80),
        "auto_flush": bool(d3 & 0x40),
        "virtual_seat": bool(d3 & 0x20),
        "full_flush_mode": d3 & 0x0F,
    }


def _decode_temperatures(d1: int, d2: int, d3: int) -> State:
    return {
        "water_temperature_level": d1 >> 5,
        "dryer_temperature_level": (d1 >> 2) & 0x07,
        "seat_temperature_level": d2 >> 5,
        "water_pressure": (d2 >> 2) & 0x07,
        "ambient_light_brightness": (d3 >> 4) * 10,
    }


def _decode_levels(d1: int, d2: int, d3: int) -> State:
    return {
        "air_percentage": d1,
        "water_percentage": d2,
        "radar_level": d3 >> 4,
        "lid_close_time": d3 & 0x0F,
    }


def _decode_motors(d1: int, d2: int, d3: int) -> State:
    return {
        "lid_open_force": d1 >> 4,
        "seat_open_force": d1 & 0x0F,
        "lid_close_force": d2 >> 4,
        "seat_close_force": d2 & 0x0F,
    }


def _decode_flush(d1: int, d2: int, d3: int) -> State:
    return {
        "foam_level": d1 >> 4,
        "full_flush_lower": d1 & 0x0F,
        "full_flush_volume": d2 >> 4,
        "light_flush_upper": d2 & 0x0F,
        "light_flush_volume": d3 >> 4,
        "light_flush_lower": d3 & 0x0F,
    }


def _decode_sensors(d1: int, d2: int, d3: int) -> State:
    return {
        "foot_sensor_level": d1 >> 4,
        "foot_sensor_distance": d1 & 0x0F,
        "sterilization_time": d3 >> 4,
    }


_DECODERS: Final[dict[int, Callable[[int, int, int], State]]] = {
    1: _decode_flags,
    2: _decode_temperatures,
    3: _decode_levels,
    4: _decode_motors,
    5: _decode_flush,
    6: _decode_sensors,
}


def decode_status(frame: bytes) -> tuple[int, State]:
    """Decode a valid status frame into its type and values.

    Unknown types return an empty state, so newer firmware does no harm.
    """
    decoder = _DECODERS.get(frame[3])
    return frame[3], decoder(*frame[4:7]) if decoder else {}
