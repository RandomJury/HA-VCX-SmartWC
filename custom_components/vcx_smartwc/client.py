"""Bluetooth connection to the WC.

All traffic goes through Home Assistant's own Bluetooth stack, so local
adapters and ESPHome Bluetooth proxies both work. Nothing here uses a network.
"""

import asyncio
from collections.abc import Callable
import logging
from typing import Final

from bleak import BleakClient
from bleak.backends.characteristic import BleakGATTCharacteristic
from bleak.backends.device import BLEDevice
from bleak_retry_connector import (
    BLEAK_RETRY_EXCEPTIONS,
    BleakClientWithServiceCache,
    establish_connection,
)

from .protocol import (
    NOTIFY_UUID,
    STATUS_TYPES,
    WRITE_UUID,
    Command,
    FrameReader,
    State,
    build_command,
    decode_status,
)

_LOGGER = logging.getLogger(__name__)

WRITE_TIMEOUT: Final = 10.0
STATUS_TIMEOUT: Final = 5.0
# Stop waiting once frames have arrived and then stayed quiet for this long.
STATUS_QUIET_TIME: Final = 1.5

BLE_ERRORS: Final = (*BLEAK_RETRY_EXCEPTIONS, NotImplementedError)


class VcxError(Exception):
    """The WC could not be reached or did not answer."""


class VcxNotFoundError(VcxError):
    """No Bluetooth adapter or proxy can currently see the WC."""


class VcxUnsupportedError(VcxError):
    """The device does not offer the expected Bluetooth service."""


class VcxClient:
    """Send commands to one WC and keep track of its reported state."""

    def __init__(
        self,
        name: str,
        get_device: Callable[[], BLEDevice | None],
        *,
        pair: bool = False,
        on_state: Callable[[], None] | None = None,
        on_disconnect: Callable[[], None] | None = None,
    ) -> None:
        """Initialize the client without connecting."""
        self._name = name
        self._get_device = get_device
        self._pair = pair
        self._on_state = on_state
        self._on_disconnect = on_disconnect
        self._client: BleakClient | None = None
        self._lock = asyncio.Lock()
        self._reader = FrameReader()
        self._received: set[int] = set()
        self._frame_event = asyncio.Event()
        self.state: State = {}
        # None until known. Many WCs accept commands but never report anything.
        self.reports_state: bool | None = None

    @property
    def is_connected(self) -> bool:
        """Return whether a connection is open."""
        return self._client is not None and self._client.is_connected

    @property
    def in_range(self) -> bool:
        """Return whether an adapter or proxy can currently see the WC."""
        return self._get_device() is not None

    async def send(self, command: int, d1: int = 0, d2: int = 0, d3: int = 0) -> None:
        """Send one command, connecting first if needed."""
        frame = build_command(command, d1, d2, d3)
        async with self._lock:
            await self._write(await self._connect(), frame)

    async def connect(self) -> None:
        """Open the connection and check that this is a supported WC."""
        async with self._lock:
            await self._connect()

    async def query(self) -> State:
        """Connect, ask for the status if the WC reports one, and return it."""
        async with self._lock:
            client = await self._connect()
            if self.reports_state is False:
                return dict(self.state)
            self._received.clear()
            await self._write(client, build_command(Command.QUERY_STATUS))
            await self._wait_for_status()
            if not self._received:
                if self.reports_state:
                    # It used to answer, so this link is dead: start fresh next time.
                    await self._close()
                    raise VcxError("The WC stopped answering")
                _LOGGER.debug("This WC does not report its status")
                self.reports_state = False
            return dict(self.state)

    async def disconnect(self) -> None:
        """Close the connection."""
        async with self._lock:
            await self._close()

    async def _connect(self) -> BleakClient:
        if self._client is not None and self._client.is_connected:
            return self._client
        if (device := self._get_device()) is None:
            raise VcxNotFoundError("The WC is not in Bluetooth range")

        client: BleakClient | None = None
        try:
            client = await establish_connection(
                BleakClientWithServiceCache,
                device,
                self._name,
                self._handle_disconnect,
                max_attempts=3,
                ble_device_callback=lambda: self._get_device() or device,
            )
            if self._pair:
                await self._try_pair(client)
            if client.services.get_characteristic(WRITE_UUID) is None:
                found = ", ".join(service.uuid[4:8] for service in client.services)
                await client.clear_cache()
                raise VcxUnsupportedError(
                    f"Bluetooth service ffa0 is missing (found: {found or 'none'})"
                )
            await self._try_subscribe(client)
        except (VcxError, *BLE_ERRORS) as err:
            if client is not None:
                await self._disconnect_quietly(client)
            if isinstance(err, VcxError):
                raise
            raise VcxError(f"Could not connect: {err or type(err).__name__}") from err
        except asyncio.CancelledError:
            if client is not None:
                await self._disconnect_quietly(client)
            raise

        self._client = client
        return client

    async def _try_subscribe(self, client: BleakClient) -> None:
        """Listen for status reports; commands work without them."""
        self._reader.reset()
        if client.services.get_characteristic(NOTIFY_UUID) is None:
            self.reports_state = False
            return
        try:
            await client.start_notify(NOTIFY_UUID, self._handle_notification)
        except BLE_ERRORS as err:
            _LOGGER.debug("Status reports are not available: %s", err)
            self.reports_state = False

    async def _try_pair(self, client: BleakClient) -> None:
        """Bond with the WC; some units refuse, yet still accept commands."""
        try:
            await client.pair()
        except BLE_ERRORS as err:
            _LOGGER.warning("Pairing failed, continuing without it: %s", err)

    async def _write(self, client: BleakClient, frame: bytes) -> None:
        characteristic = client.services.get_characteristic(WRITE_UUID)
        # Prefer a confirmed write, but only if the WC offers it.
        response = characteristic is not None and "write" in characteristic.properties
        _LOGGER.debug("Sending %s", frame.hex(" "))
        try:
            async with asyncio.timeout(WRITE_TIMEOUT):
                await client.write_gatt_char(WRITE_UUID, frame, response=response)
        except BLE_ERRORS as err:
            await self._close()
            raise VcxError(f"Sending failed: {err or type(err).__name__}") from err

    async def _wait_for_status(self) -> None:
        loop = asyncio.get_running_loop()
        deadline = loop.time() + STATUS_TIMEOUT
        while not self._received >= STATUS_TYPES:
            remaining = deadline - loop.time()
            if self._received:
                remaining = min(remaining, STATUS_QUIET_TIME)
            self._frame_event.clear()
            try:
                async with asyncio.timeout(remaining):
                    await self._frame_event.wait()
            except TimeoutError:
                return

    async def _close(self) -> None:
        client, self._client = self._client, None
        if client is not None:
            await self._disconnect_quietly(client)

    @staticmethod
    async def _disconnect_quietly(client: BleakClient) -> None:
        try:
            await client.disconnect()
        except BLE_ERRORS as err:
            _LOGGER.debug("Error while disconnecting: %s", err)

    def _handle_notification(
        self, _characteristic: BleakGATTCharacteristic, data: bytearray
    ) -> None:
        _LOGGER.debug("Received %s", data.hex(" "))
        before = dict(self.state)
        for frame in self._reader.feed(bytes(data)):
            status_type, values = decode_status(frame)
            self._received.add(status_type)
            self.reports_state = True
            self.state.update(values)
            self._frame_event.set()
        if self._on_state is not None and self.state != before:
            self._on_state()

    def _handle_disconnect(self, client: BleakClient) -> None:
        if self._client is not None and client is not self._client:
            return
        _LOGGER.debug("Disconnected")
        if self._on_disconnect is not None:
            self._on_disconnect()
