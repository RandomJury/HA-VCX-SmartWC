"""Polling and command handling for one toilet."""

from datetime import timedelta
import logging

from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import VcxClient, VcxError
from .const import (
    CONF_KEEP_CONNECTED,
    CONF_PAIR,
    CONF_POLL_INTERVAL,
    DEFAULT_KEEP_CONNECTED,
    DEFAULT_PAIR,
    DEFAULT_POLL_INTERVAL,
    DOMAIN,
)
from .protocol import State

_LOGGER = logging.getLogger(__name__)

# Give the toilet a moment to act before reading its state back.
REFRESH_DELAY = 1.5

type VcxConfigEntry = ConfigEntry[VcxCoordinator]


class VcxCoordinator(DataUpdateCoordinator[State]):
    """Keep the state of one toilet up to date."""

    config_entry: VcxConfigEntry

    def __init__(self, hass: HomeAssistant, entry: VcxConfigEntry) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=entry.title,
            update_interval=timedelta(
                seconds=entry.options.get(CONF_POLL_INTERVAL, DEFAULT_POLL_INTERVAL)
            ),
            request_refresh_debouncer=Debouncer(
                hass, _LOGGER, cooldown=REFRESH_DELAY, immediate=False
            ),
        )
        self.address: str = entry.data[CONF_ADDRESS]
        self.keep_connected: bool = entry.options.get(
            CONF_KEEP_CONNECTED, DEFAULT_KEEP_CONNECTED
        )
        self.client = VcxClient(
            entry.title,
            lambda: bluetooth.async_ble_device_from_address(
                hass, self.address, connectable=True
            ),
            pair=entry.options.get(CONF_PAIR, DEFAULT_PAIR),
            on_state=self._handle_state,
            on_disconnect=self.async_update_listeners,
        )

    @property
    def rssi(self) -> int | None:
        """Return the signal strength of the last advertisement."""
        info = bluetooth.async_last_service_info(
            self.hass, self.address, connectable=True
        )
        return info.rssi if info else None

    async def _async_update_data(self) -> State:
        try:
            return await self.client.query()
        except VcxError as err:
            raise UpdateFailed(str(err)) from err
        finally:
            if not self.keep_connected:
                await self.client.disconnect()

    @callback
    def _handle_state(self) -> None:
        """Publish changes the toilet reports by itself, without a poll."""
        if self.data is not None:
            self.data = dict(self.client.state)
            self.async_update_listeners()

    async def async_send(
        self, command: int, d1: int = 0, d2: int = 0, d3: int = 0
    ) -> None:
        """Send a command, then read the new state back shortly after."""
        try:
            await self.client.send(command, d1, d2, d3)
        except VcxError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="command_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        finally:
            await self.async_request_refresh()

    async def async_shutdown(self) -> None:
        """Stop polling and release the Bluetooth connection."""
        await super().async_shutdown()
        await self.client.disconnect()
