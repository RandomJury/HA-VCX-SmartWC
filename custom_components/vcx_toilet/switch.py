"""Switches of the toilet."""

from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .coordinator import VcxConfigEntry, VcxCoordinator
from .entity import VcxEntity
from .protocol import Command

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class VcxSwitchDescription(SwitchEntityDescription):
    """Describe a switch, its command and where its state is reported."""

    command: Command
    state_key: str | None = None


SWITCHES = (
    VcxSwitchDescription(
        key="night_light",
        command=Command.NIGHT_LIGHT,
        state_key="night_light",
        entity_category=EntityCategory.CONFIG,
    ),
    VcxSwitchDescription(
        key="auto_mode",
        command=Command.AUTO_MODE,
        entity_category=EntityCategory.CONFIG,
    ),
    # Unconfirmed command code: disabled until the user turns it on.
    VcxSwitchDescription(
        key="voice_control",
        command=Command.VOICE_CONTROL,
        state_key="voice_enabled",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VcxConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the switches."""
    async_add_entities(VcxSwitch(entry.runtime_data, item) for item in SWITCHES)


class VcxSwitch(VcxEntity, SwitchEntity):
    """An on/off setting of the toilet."""

    entity_description: VcxSwitchDescription

    def __init__(
        self, coordinator: VcxCoordinator, description: VcxSwitchDescription
    ) -> None:
        """Initialize the switch."""
        super().__init__(coordinator, description)
        self._attr_assumed_state = description.state_key is None
        self._last_sent: bool | None = None

    @property
    def is_on(self) -> bool | None:
        """Return the reported state, or the last one sent if none is reported."""
        if (key := self.entity_description.state_key) is None:
            return self._last_sent
        value = self.coordinator.data.get(key)
        return None if value is None else bool(value)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the setting on."""
        await self._async_set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the setting off."""
        await self._async_set(False)

    async def _async_set(self, on: bool) -> None:
        if self.entity_description.state_key is not None:
            # The command appears to toggle, whatever value it carries. Read the
            # state first, so that "turn on" can never turn the setting off.
            await self.coordinator.async_refresh()
            if not self.coordinator.last_update_success:
                raise HomeAssistantError(
                    translation_domain=DOMAIN, translation_key="state_unknown"
                )
            if self.is_on is on:
                return
        await self.coordinator.async_send(self.entity_description.command, int(on))
        self._last_sent = on
        self.async_write_ha_state()
