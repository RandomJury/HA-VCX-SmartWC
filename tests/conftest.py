"""Shared fixtures: a simulated WC behind Home Assistant's Bluetooth API."""

from collections.abc import Generator
from types import SimpleNamespace
from unittest.mock import patch

from bleak.backends.device import BLEDevice
from bleak.exc import BleakError
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.vcx_smartwc import client as client_module
from custom_components.vcx_smartwc.const import DOMAIN
from custom_components.vcx_smartwc.protocol import NOTIFY_UUID, WRITE_UUID, checksum
from homeassistant.const import CONF_ADDRESS

ADDRESS = "AA:BB:CC:DD:EE:FF"
NAME = "VCX-Knob-1234"
EXTRA_UUID = "0000ff02-0000-1000-8000-00805f9b34fb"


def status(kind: int, d1: int = 0, d2: int = 0, d3: int = 0) -> bytes:
    """Build a status frame as the WC would send it."""
    body = bytes((0xAA, 0x08, 0x88, kind, d1, d2, d3))
    return body + bytes((checksum(body),))


class FakeWC:
    """Simulates the WC's side of the Bluetooth connection."""

    def __init__(self) -> None:
        self.in_range = True
        self.silent = False
        self.fail_connect = False
        self.fail_write = False
        self.fail_pair = False
        self.has_notify = True
        self.readable = b"\x01"
        self.extra_notify = None
        self.fail_notify = False
        self.pair_calls = 0
        self.connect_calls = 0
        self.is_connected = False
        self.has_service = True
        self.properties = ["write"]
        self.writes: list[tuple[bytes, bool]] = []
        self.frames = {
            1: [0x02, 0x00, 0x00],
            2: [0x24, 0x48, 0x50],
            3: [40, 60, 0x23],
            4: [0x12, 0x34, 0],
            5: [0x12, 0x34, 0x56],
            6: [0x12, 0, 0x30],
        }
        self.services = self
        self._notify = None
        self._disconnected = None

    @property
    def commands(self) -> list[bytes]:
        """Commands received, without status queries."""
        return [data[3:7] for data, _ in self.writes if data[3] != 0xFF]

    def get_characteristic(self, uuid: str):
        if self.has_service and (
            uuid == WRITE_UUID or (uuid == NOTIFY_UUID and self.has_notify)
        ):
            return SimpleNamespace(uuid=uuid, properties=self.properties)
        return None

    def __iter__(self):
        """List the Bluetooth services, as bleak does."""
        base = "-0000-1000-8000-00805f9b34fb"
        services = {
            f"0000ff00{base}": {EXTRA_UUID: ["read", "notify"]},
            f"0000ffa0{base}": {WRITE_UUID: self.properties, NOTIFY_UUID: ["notify"]},
        }
        return iter(
            SimpleNamespace(
                uuid=service,
                characteristics=[
                    SimpleNamespace(uuid=uuid, properties=properties)
                    for uuid, properties in items.items()
                ],
            )
            for service, items in services.items()
        )

    async def read_gatt_char(self, uuid: str) -> bytearray:
        assert uuid == EXTRA_UUID
        return bytearray(self.readable)

    async def stop_notify(self, uuid: str) -> None:
        self.extra_notify = None

    async def establish(self, _cls, device, name, disconnected, **_kwargs):
        self.connect_calls += 1
        if self.fail_connect:
            raise BleakError("no slot")
        self.is_connected = True
        self._disconnected = disconnected
        return self

    async def pair(self) -> None:
        self.pair_calls += 1
        if self.fail_pair:
            raise BleakError("rejected")

    async def clear_cache(self) -> bool:
        return True

    async def start_notify(self, uuid: str, handler) -> None:
        if uuid == EXTRA_UUID:
            self.extra_notify = handler
            return
        assert uuid == NOTIFY_UUID
        if self.fail_notify:
            raise BleakError("not permitted")
        self._notify = handler

    async def write_gatt_char(self, uuid: str, data: bytes, response: bool) -> None:
        assert uuid == WRITE_UUID
        if self.fail_write:
            raise BleakError("write failed")
        self.writes.append((bytes(data), response))
        if data[3] == 0xFF and not self.silent:
            self.push(*(status(kind, *body) for kind, body in self.frames.items()))

    def push(self, *frames: bytes) -> None:
        """Send notifications."""
        self._notify(None, bytearray(b"".join(frames)))

    async def disconnect(self) -> None:
        self.drop()

    def drop(self) -> None:
        """Lose the connection."""
        if self.is_connected:
            self.is_connected = False
            self._disconnected(self)


@pytest.fixture(autouse=True)
def _custom_integrations(enable_custom_integrations: None) -> None:
    """Load integrations from this repository."""


@pytest.fixture(autouse=True)
def _bluetooth(enable_bluetooth: None) -> None:
    """Use Home Assistant's simulated Bluetooth adapter."""


@pytest.fixture
def wc() -> Generator[FakeWC]:
    """Provide a simulated WC."""
    fake = FakeWC()
    device = BLEDevice(ADDRESS, NAME, {})
    with (
        patch.object(client_module, "establish_connection", fake.establish),
        patch.object(client_module, "STATUS_TIMEOUT", 0.2),
        patch.object(client_module, "STATUS_QUIET_TIME", 0.05),
        patch.object(client_module, "SETTLE_TIME", 0.01),
        patch(
            "homeassistant.components.bluetooth.async_ble_device_from_address",
            lambda *_args, **_kwargs: device if fake.in_range else None,
        ),
    ):
        yield fake


@pytest.fixture
def entry() -> MockConfigEntry:
    """Provide a configured WC."""
    return MockConfigEntry(
        domain=DOMAIN, title=NAME, unique_id=ADDRESS, data={CONF_ADDRESS: ADDRESS}
    )
