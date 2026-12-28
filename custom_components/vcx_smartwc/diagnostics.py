"""Diagnostics file that the user can download. The address is removed."""

from typing import Any

from homeassistant.core import HomeAssistant

from .coordinator import VcxConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: VcxConfigEntry
) -> dict[str, Any]:
    """Return the current state without anything that identifies the device."""
    coordinator = entry.runtime_data
    return {
        "options": dict(entry.options),
        "connected": coordinator.client.is_connected,
        "reports_state": coordinator.client.reports_state,
        "last_update_success": coordinator.last_update_success,
        "signal_strength": coordinator.rssi,
        "state": coordinator.data,
    }
