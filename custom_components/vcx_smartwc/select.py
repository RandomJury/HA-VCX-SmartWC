"""Settings of the WC with a fixed list of choices."""

from dataclasses import dataclass

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import APP_LEVELS
from .coordinator import VcxConfigEntry
from .entity import VcxEntity
from .protocol import Command

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class VcxSelectDescription(SelectEntityDescription):
    """Describe a setting. The position of an option is its level."""

    command: Command
    level_key: str
    options: list[str]


SELECTS = (
    VcxSelectDescription(
        key="water_temperature",
        command=Command.WATER_TEMPERATURE,
        level_key="water_temperature_level",
        options=["off", "34", "37", "40"],
        entity_category=EntityCategory.CONFIG,
    ),
    VcxSelectDescription(
        key="seat_temperature",
        command=Command.SEAT_TEMPERATURE,
        level_key="seat_temperature_level",
        options=["off", "34", "37", "40"],
        entity_category=EntityCategory.CONFIG,
    ),
    VcxSelectDescription(
        key="dryer_temperature",
        command=Command.DRYER_TEMPERATURE,
        level_key="dryer_temperature_level",
        options=["off", "45", "50", "55"],
        entity_category=EntityCategory.CONFIG,
    ),
    VcxSelectDescription(
        key="water_pressure",
        command=Command.WATER_PRESSURE,
        level_key="water_pressure",
        options=["0", "1", "2", "3"],
        entity_category=EntityCategory.CONFIG,
    ),
    VcxSelectDescription(
        key="nozzle_position",
        command=Command.NOZZLE_POSITION,
        level_key="nozzle_position",
        options=["0", "1", "2", "3"],
        entity_category=EntityCategory.CONFIG,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VcxConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the settings."""
    async_add_entities(VcxSelect(entry.runtime_data, item) for item in SELECTS)


class VcxSelect(VcxEntity, SelectEntity, RestoreEntity):
    """A setting: the value the WC reports, or else the last one sent."""

    entity_description: VcxSelectDescription

    async def async_added_to_hass(self) -> None:
        """Restore the last value sent before a restart."""
        await super().async_added_to_hass()
        state = await self.async_get_last_state()
        if state is not None and state.state in self.options:
            self.coordinator.sent_levels.setdefault(
                self.entity_description.level_key, self.options.index(state.state)
            )

    @property
    def assumed_state(self) -> bool:
        """Return whether the value is only what was last sent."""
        return self.entity_description.level_key not in self.coordinator.client.state

    @property
    def current_option(self) -> str | None:
        """Return the current choice, or None if it was never set or reported."""
        level = self.coordinator.level(self.entity_description.level_key)
        if level is None or level >= len(self.options):
            return None
        return self.options[level]

    async def async_select_option(self, option: str) -> None:
        """Send the new choice."""
        description = self.entity_description
        level = self.options.index(option)
        if description.level_key in APP_LEVELS:
            await self.coordinator.async_set_temperature(
                description.command, description.level_key, level
            )
        else:
            await self.coordinator.async_send(description.command, level)
            self.coordinator.sent_levels[description.level_key] = level
        self.async_write_ha_state()
