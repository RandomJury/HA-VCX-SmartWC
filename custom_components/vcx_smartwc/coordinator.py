"""Polling and command handling for one WC."""

from datetime import timedelta
import logging
from typing import Any

from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import VcxClient, VcxError, VcxNotFoundError
from .const import (
    APP_LEVELS,
    CONF_KEEP_CONNECTED,
    CONF_PAIR,
    CONF_POLL_INTERVAL,
    DEFAULT_KEEP_CONNECTED,
    DEFAULT_PAIR,
    DEFAULT_POLL_INTERVAL,
    DOMAIN,
)
from .protocol import Command, State

_LOGGER = logging.getLogger(__name__)

# Give the WC a moment to act before reading its state back.
REFRESH_DELAY = 1.5

type VcxConfigEntry = ConfigEntry[VcxCoordinator]


class VcxCoordinator(DataUpdateCoordinator[State]):
    """Keep the state of one WC up to date."""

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
        self.sent_levels: dict[str, int] = {}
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

    def level(self, key: str) -> int | None:
        """Return a level as reported by the WC, or else as last sent."""
        if (value := self.client.state.get(key)) is not None:
            return int(value)
        return self.sent_levels.get(key)

    async def _async_update_data(self) -> State:
        if not self.keep_connected and self.client.reports_state is False:
            # Nothing to read, so leave the connection free for a phone.
            await self.client.disconnect()
            if not self.client.in_range:
                raise UpdateFailed(str(VcxNotFoundError("Not in Bluetooth range")))
            return dict(self.client.state)
        try:
            return await self.client.query()
        except VcxError as err:
            raise UpdateFailed(str(err)) from err
        finally:
            if not self.keep_connected:
                await self.client.disconnect()

    @callback
    def _handle_state(self) -> None:
        """Publish changes the WC reports by itself, without a poll."""
        if self.data is not None:
            self.data = dict(self.client.state)
            self.async_update_listeners()

    async def async_send_action(self, command: Command) -> None:
        """Send an action with the current temperature levels, as the app does."""
        await self.async_send(command, *self._app_levels())

    async def async_set_temperature(
        self, command: Command, key: str, level: int
    ) -> None:
        """Set one temperature; its position in the frame decides which one."""
        await self.async_send(command, *self._app_levels({key: level}))
        self.sent_levels[key] = level

    def _app_levels(self, changed: dict[str, int] | None = None) -> list[int]:
        levels = []
        for key, default in APP_LEVELS.items():
            level = (changed or {}).get(key, self.level(key))
            levels.append(default if level is None else level)
        return levels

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

    async def async_find_status(self, duration: int) -> dict[str, Any]:
        """Run the status test and add what the WC broadcasts."""
        info = bluetooth.async_last_service_info(
            self.hass, self.address, connectable=True
        )
        try:
            result = await self.client.find_status(duration)
        except VcxError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="command_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        finally:
            await self.async_request_refresh()
        if info is not None:
            result["broadcast"] = {
                "manufacturer_data": {
                    str(key): value.hex(" ")
                    for key, value in info.manufacturer_data.items()
                },
                "service_data": {
                    key: value.hex(" ") for key, value in info.service_data.items()
                },
            }
        return result

    async def async_shutdown(self) -> None:
        """Stop polling and release the Bluetooth connection."""
        await super().async_shutdown()
        await self.client.disconnect()
