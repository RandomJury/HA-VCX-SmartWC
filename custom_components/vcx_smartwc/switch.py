"""Switches of the WC."""

from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import STATE_OFF, STATE_ON, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .coordinator import VcxConfigEntry
from .entity import VcxEntity
from .protocol import Command

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class VcxSwitchDescription(SwitchEntityDescription):
    """Describe a switch with separate commands for on and off."""

    on: Command
    off: Command


SWITCHES = (
    VcxSwitchDescription(
        key="auto_flush",
        on=Command.AUTO_FLUSH_ON,
        off=Command.AUTO_FLUSH_OFF,
        entity_category=EntityCategory.CONFIG,
    ),
    VcxSwitchDescription(
        key="auto_foam",
        on=Command.AUTO_FOAM_ON,
        off=Command.AUTO_FOAM_OFF,
        entity_category=EntityCategory.CONFIG,
    ),
    VcxSwitchDescription(
        key="auto_night_light",
        on=Command.AUTO_NIGHT_LIGHT_ON,
        off=Command.AUTO_NIGHT_LIGHT_OFF,
        entity_category=EntityCategory.CONFIG,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VcxConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the switches."""
    async_add_entities(VcxSwitch(entry.runtime_data, item) for item in SWITCHES)


class VcxSwitch(VcxEntity, SwitchEntity, RestoreEntity):
    """An on/off setting. It shows the last value sent from Home Assistant."""

    entity_description: VcxSwitchDescription
    _attr_assumed_state = True

    async def async_added_to_hass(self) -> None:
        """Restore the last value sent before a restart."""
        await super().async_added_to_hass()
        state = await self.async_get_last_state()
        if state is not None and state.state in (STATE_ON, STATE_OFF):
            self._attr_is_on = state.state == STATE_ON

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the setting on."""
        await self.coordinator.async_send_action(self.entity_description.on)
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the setting off."""
        await self.coordinator.async_send_action(self.entity_description.off)
        self._attr_is_on = False
        self.async_write_ha_state()
