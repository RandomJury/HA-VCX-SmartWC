"""Test that Home Assistant finds the integration's own icon."""

from custom_components.vcx_smartwc.const import DOMAIN
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration


async def test_icon_is_found(hass: HomeAssistant) -> None:
    integration = await async_get_integration(hass, DOMAIN)
    # Older Home Assistant versions do not support icons inside integrations.
    assert getattr(integration, "has_branding", True)
    for name in ("icon.png", "icon@2x.png"):
        data = (integration.file_path / "brand" / name).read_bytes()
        assert data.startswith(b"\x89PNG")
