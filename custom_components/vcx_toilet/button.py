"""Buttons that trigger one action on the toilet."""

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
    VcxButtonDescription(key="full_flush", command=Command.FULL_FLUSH),
    VcxButtonDescription(key="light_flush", command=Command.LIGHT_FLUSH),
    VcxButtonDescription(key="front_wash", command=Command.FRONT_WASH),
    VcxButtonDescription(key="rear_wash", command=Command.REAR_WASH),
    VcxButtonDescription(key="massage", command=Command.MASSAGE),
    VcxButtonDescription(key="dry", command=Command.DRY),
    VcxButtonDescription(key="stop", command=Command.STOP),
    VcxButtonDescription(key="foam", command=Command.FOAM),
    VcxButtonDescription(key="open_lid", command=Command.OPEN_LID),
    VcxButtonDescription(key="open_seat", command=Command.OPEN_SEAT),
    VcxButtonDescription(key="close", command=Command.CLOSE),
    VcxButtonDescription(key="pre_wet", command=Command.PRE_WET),
    VcxButtonDescription(key="self_clean", command=Command.SELF_CLEAN),
    # Wipes the toilet's settings with one press, so it must be enabled first.
    VcxButtonDescription(
        key="factory_reset",
        command=Command.FACTORY_RESET,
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
        await self.coordinator.async_send(self.entity_description.command)
