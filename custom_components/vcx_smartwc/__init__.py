"""Local Bluetooth control for VCX-Knob smart WCs."""

import voluptuous as vol

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import EVENT_HOMEASSISTANT_STOP, Platform
from homeassistant.core import (
    Event,
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_admin_service
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN, SERVICE_FIND_STATUS, SERVICE_SEND_COMMAND
from .coordinator import VcxConfigEntry, VcxCoordinator

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

_BYTE = vol.All(vol.Coerce(int), vol.Range(min=0, max=255))


def _hex_byte(value: object) -> int:
    """Validate a command code written as two hex digits, such as 1A."""
    text = str(value).strip().removeprefix("0x")
    try:
        number = int(text, 16)
    except ValueError as err:
        raise vol.Invalid("expected a hex byte such as 07 or 1A") from err
    if len(text) != 2 or not 0 <= number <= 255:
        raise vol.Invalid("expected exactly two hex digits such as 07 or 1A")
    return number


SEND_COMMAND_SCHEMA = vol.Schema(
    {
        vol.Required("config_entry_id"): cv.string,
        vol.Required("command"): _hex_byte,
        vol.Optional("d1", default=0): _BYTE,
        vol.Optional("d2", default=0): _BYTE,
        vol.Optional("d3", default=0): _BYTE,
    }
)

FIND_STATUS_SCHEMA = vol.Schema(
    {
        vol.Required("config_entry_id"): cv.string,
        vol.Optional("duration", default=60): vol.All(
            vol.Coerce(int), vol.Range(min=10, max=180)
        ),
    }
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the integration's actions."""

    def get_coordinator(call: ServiceCall) -> VcxCoordinator:
        entry = hass.config_entries.async_get_entry(call.data["config_entry_id"])
        if (
            entry is None
            or entry.domain != DOMAIN
            or entry.state is not ConfigEntryState.LOADED
        ):
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="entry_not_loaded"
            )
        return entry.runtime_data

    async def send_command(call: ServiceCall) -> None:
        await get_coordinator(call).async_send(
            call.data["command"], call.data["d1"], call.data["d2"], call.data["d3"]
        )

    async def find_status(call: ServiceCall) -> ServiceResponse:
        return await get_coordinator(call).async_find_status(call.data["duration"])

    async_register_admin_service(
        hass,
        DOMAIN,
        SERVICE_FIND_STATUS,
        find_status,
        FIND_STATUS_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
    async_register_admin_service(
        hass, DOMAIN, SERVICE_SEND_COMMAND, send_command, SEND_COMMAND_SCHEMA
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: VcxConfigEntry) -> bool:
    """Set up one WC."""
    coordinator = VcxCoordinator(hass, entry)

    async def stop(_event: Event) -> None:
        await coordinator.async_shutdown()

    entry.async_on_unload(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, stop))
    # Also closes the connection on unload or if setup fails.
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: VcxConfigEntry) -> bool:
    """Unload one WC."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_reload(hass: HomeAssistant, entry: VcxConfigEntry) -> None:
    """Apply changed options or a changed title."""
    await hass.config_entries.async_reload(entry.entry_id)
