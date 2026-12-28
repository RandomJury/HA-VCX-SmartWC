"""Setup and options dialogs."""

import logging
from typing import Any

import voluptuous as vol

from homeassistant.components import bluetooth
from homeassistant.components.bluetooth import BluetoothServiceInfoBleak
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
)

from .client import VcxClient, VcxError, VcxNotFoundError, VcxUnsupportedError
from .const import (
    CONF_KEEP_CONNECTED,
    CONF_PAIR,
    CONF_POLL_INTERVAL,
    DEFAULT_KEEP_CONNECTED,
    DEFAULT_PAIR,
    DEFAULT_POLL_INTERVAL,
    DOMAIN,
    LOCAL_NAME_PREFIX,
    MAX_POLL_INTERVAL,
    MIN_POLL_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)


class VcxConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a WC, either discovered or picked from a list."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the flow."""
        self._devices: dict[str, BluetoothServiceInfoBleak] = {}
        self._selected: BluetoothServiceInfoBleak | None = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options dialog."""
        return VcxOptionsFlow()

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        """Handle a WC that Home Assistant discovered."""
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        self._selected = discovery_info
        self.context["title_placeholders"] = {"name": discovery_info.name}
        return await self.async_step_confirm()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user pick one of the WCs in range."""
        if user_input is not None:
            self._selected = self._devices[user_input[CONF_ADDRESS]]
            await self.async_set_unique_id(
                self._selected.address, raise_on_progress=False
            )
            self._abort_if_unique_id_configured()
            return await self.async_step_confirm()

        configured = self._async_current_ids(include_ignore=False)
        self._devices = {
            info.address: info
            for info in bluetooth.async_discovered_service_info(
                self.hass, connectable=True
            )
            if info.name.startswith(LOCAL_NAME_PREFIX)
            and info.address not in configured
        }
        if not self._devices:
            return self.async_abort(reason="no_devices_found")
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ADDRESS): vol.In(
                        {
                            address: f"{info.name} ({address}, {info.rssi} dBm)"
                            for address, info in self._devices.items()
                        }
                    )
                }
            ),
        )

    async def async_step_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Test the connection, then add the WC."""
        assert self._selected is not None
        info = self._selected
        errors: dict[str, str] = {}
        details = ""
        if user_input is not None:
            client = VcxClient(
                info.name,
                lambda: bluetooth.async_ble_device_from_address(
                    self.hass, info.address, connectable=True
                ),
            )
            try:
                # Only connect: many WCs never answer, although commands work.
                await client.connect()
            except VcxError as err:
                _LOGGER.warning("Setup of %s failed: %s", info.name, err)
                details = str(err)
                if isinstance(err, VcxNotFoundError):
                    errors["base"] = "not_in_range"
                elif isinstance(err, VcxUnsupportedError):
                    errors["base"] = "unsupported"
                else:
                    errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(
                    title=info.name, data={CONF_ADDRESS: info.address}
                )
            finally:
                await client.disconnect()

        self._set_confirm_only()
        return self.async_show_form(
            step_id="confirm",
            description_placeholders={
                "name": info.name,
                "address": info.address,
                "details": details,
            },
            errors=errors,
        )


class VcxOptionsFlow(OptionsFlow):
    """Change how the integration connects."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show and save the options."""
        if user_input is not None:
            user_input[CONF_POLL_INTERVAL] = int(user_input[CONF_POLL_INTERVAL])
            return self.async_create_entry(data=user_input)

        options = self.config_entry.options
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_KEEP_CONNECTED,
                        default=options.get(
                            CONF_KEEP_CONNECTED, DEFAULT_KEEP_CONNECTED
                        ),
                    ): BooleanSelector(),
                    vol.Required(
                        CONF_POLL_INTERVAL,
                        default=options.get(CONF_POLL_INTERVAL, DEFAULT_POLL_INTERVAL),
                    ): NumberSelector(
                        NumberSelectorConfig(
                            min=MIN_POLL_INTERVAL,
                            max=MAX_POLL_INTERVAL,
                            step=5,
                            unit_of_measurement="s",
                            mode=NumberSelectorMode.BOX,
                        )
                    ),
                    vol.Required(
                        CONF_PAIR, default=options.get(CONF_PAIR, DEFAULT_PAIR)
                    ): BooleanSelector(),
                }
            ),
        )
