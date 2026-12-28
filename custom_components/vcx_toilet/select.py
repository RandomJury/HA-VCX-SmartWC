"""Settings of the toilet with a fixed list of choices."""

from dataclasses import dataclass

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import VcxConfigEntry, VcxCoordinator
from .entity import VcxEntity
from .protocol import Command

PARALLEL_UPDATES = 1

_WATER_AND_SEAT = {"off": 0, "34": 1, "37": 2, "40": 3}
_DRYER = {"off": 0, "40": 1, "45": 2, "50": 3}
_LEVELS = {"off": 0, "low": 1, "medium": 2, "high": 3}
_SENSITIVITY = {"low": 1, "medium": 2, "high": 3}


@dataclass(frozen=True, kw_only=True)
class VcxSelectDescription(SelectEntityDescription):
    """Describe a setting, its command and where its value is reported."""

    command: Command
    values: dict[str, int]
    state_key: str | None = None


SELECTS = (
    VcxSelectDescription(
        key="water_temperature",
        command=Command.WATER_TEMPERATURE,
        values=_WATER_AND_SEAT,
        state_key="water_temperature_level",
        entity_category=EntityCategory.CONFIG,
    ),
    VcxSelectDescription(
        key="seat_temperature",
        command=Command.SEAT_TEMPERATURE,
        values=_WATER_AND_SEAT,
        state_key="seat_temperature_level",
        entity_category=EntityCategory.CONFIG,
    ),
    VcxSelectDescription(
        key="dryer_temperature",
        command=Command.DRYER_TEMPERATURE,
        values=_DRYER,
        state_key="dryer_temperature_level",
        entity_category=EntityCategory.CONFIG,
    ),
    # Unconfirmed command codes: disabled until the user turns them on.
    VcxSelectDescription(
        key="dryer_level",
        command=Command.DRYER_LEVEL,
        values=_LEVELS,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    VcxSelectDescription(
        key="light_brightness",
        command=Command.LIGHT_BRIGHTNESS,
        values=_LEVELS,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    VcxSelectDescription(
        key="radar_sensitivity",
        command=Command.RADAR_SENSITIVITY,
        values=_SENSITIVITY,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VcxConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the settings."""
    async_add_entities(VcxSelect(entry.runtime_data, item) for item in SELECTS)


class VcxSelect(VcxEntity, SelectEntity):
    """A setting of the toilet."""

    entity_description: VcxSelectDescription

    def __init__(
        self, coordinator: VcxCoordinator, description: VcxSelectDescription
    ) -> None:
        """Initialize the setting."""
        super().__init__(coordinator, description)
        self._attr_options = list(description.values)
        self._attr_assumed_state = description.state_key is None
        self._last_sent: str | None = None

    @property
    def current_option(self) -> str | None:
        """Return the reported choice, or the last one sent if none is reported."""
        description = self.entity_description
        if description.state_key is None:
            return self._last_sent
        level = self.coordinator.data.get(description.state_key)
        for option, value in description.values.items():
            if value == level:
                return option
        return None

    async def async_select_option(self, option: str) -> None:
        """Send the new choice."""
        description = self.entity_description
        await self.coordinator.async_send(
            description.command, description.values[option]
        )
        self._last_sent = option
        self.async_write_ha_state()
