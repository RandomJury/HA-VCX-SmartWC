"""Buttons that trigger one action on the WC."""

from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import VcxConfigEntry
from .entity import VcxEntity
from .protocol import Command

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class VcxButtonDescription(ButtonEntityDescription):
    """Describe a button and the command it sends."""

    command: Command


BUTTONS = (
    VcxButtonDescription(key="flush", command=Command.FLUSH),
    VcxButtonDescription(key="front_wash", command=Command.FRONT_WASH),
    VcxButtonDescription(key="rear_wash", command=Command.REAR_WASH),
    VcxButtonDescription(key="child_wash", command=Command.CHILD_WASH),
    VcxButtonDescription(key="massage", command=Command.MASSAGE),
    VcxButtonDescription(key="dry", command=Command.DRY),
    VcxButtonDescription(key="stop", command=Command.STOP),
    VcxButtonDescription(key="foam", command=Command.FOAM),
    VcxButtonDescription(key="lid", command=Command.LID),
    VcxButtonDescription(key="seat", command=Command.SEAT),
    VcxButtonDescription(key="self_clean", command=Command.SELF_CLEAN),
    VcxButtonDescription(key="auto_mode", command=Command.AUTO_MODE),
    VcxButtonDescription(key="light", command=Command.LIGHT),
    VcxButtonDescription(key="energy_saving", command=Command.ENERGY_SAVING),
    VcxButtonDescription(key="power", command=Command.POWER),
    # Not in the DM Toilet Control app, so they may not work on every WC.
    VcxButtonDescription(
        key="light_flush",
        command=Command.LIGHT_FLUSH,
        entity_registry_enabled_default=False,
    ),
    VcxButtonDescription(
        key="night_light",
        command=Command.NIGHT_LIGHT,
        entity_registry_enabled_default=False,
    ),
    VcxButtonDescription(
        key="pre_wet", command=Command.PRE_WET, entity_registry_enabled_default=False
    ),
    # Settings that the app changes one step at a time.
    VcxButtonDescription(
        key="volume_up",
        command=Command.VOLUME_UP,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    VcxButtonDescription(
        key="volume_down",
        command=Command.VOLUME_DOWN,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    VcxButtonDescription(
        key="flush_time_up",
        command=Command.FLUSH_TIME_UP,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    VcxButtonDescription(
        key="flush_time_down",
        command=Command.FLUSH_TIME_DOWN,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    VcxButtonDescription(
        key="radar_up",
        command=Command.RADAR_UP,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    VcxButtonDescription(
        key="radar_down",
        command=Command.RADAR_DOWN,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    VcxButtonDescription(
        key="auto_close_up",
        command=Command.AUTO_CLOSE_UP,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    VcxButtonDescription(
        key="auto_close_down",
        command=Command.AUTO_CLOSE_DOWN,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VcxConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the buttons."""
    async_add_entities(VcxButton(entry.runtime_data, item) for item in BUTTONS)


class VcxButton(VcxEntity, ButtonEntity):
    """A button that sends one command."""

    entity_description: VcxButtonDescription

    async def async_press(self) -> None:
        """Send the command."""
        await self.coordinator.async_send_action(self.entity_description.command)
