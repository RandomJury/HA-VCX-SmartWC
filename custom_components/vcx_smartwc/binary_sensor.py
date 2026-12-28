"""Binary sensors of the WC."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import VcxConfigEntry
from .entity import VcxEntity, async_add_once_reported

PARALLEL_UPDATES = 0

CONNECTION = BinarySensorEntityDescription(
    key="connection",
    device_class=BinarySensorDeviceClass.CONNECTIVITY,
    entity_category=EntityCategory.DIAGNOSTIC,
)

# Status bits that are reported but whose exact meaning is less certain.
_DIAGNOSTIC_FLAGS = (
    "flush_active",
    "seat_flag",
    "foam_active",
    "air_active",
    "radar_enabled",
    "energy_saving",
    "water_surface",
    "auto_ambient_light",
    "ambient_light",
    "breathing_light",
    "night_light",
    "pre_wet_enabled",
    "auto_flush",
    "virtual_seat",
)

STATUS_FLAGS = (
    BinarySensorEntityDescription(
        key="occupied", device_class=BinarySensorDeviceClass.OCCUPANCY
    ),
    *(
        BinarySensorEntityDescription(
            key=key,
            entity_category=EntityCategory.DIAGNOSTIC,
            entity_registry_enabled_default=False,
        )
        for key in _DIAGNOSTIC_FLAGS
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VcxConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors."""
    coordinator = entry.runtime_data
    async_add_entities([VcxConnectionSensor(coordinator, CONNECTION)])
    async_add_once_reported(
        coordinator,
        async_add_entities,
        lambda: [VcxStatusFlag(coordinator, item) for item in STATUS_FLAGS],
    )


class VcxStatusFlag(VcxEntity, BinarySensorEntity):
    """One on/off value from the WC's status."""

    @property
    def is_on(self) -> bool | None:
        """Return the reported value, or None if not reported yet."""
        value = self.coordinator.data.get(self.entity_description.key)
        return None if value is None else bool(value)


class VcxConnectionSensor(VcxEntity, BinarySensorEntity):
    """Whether the WC can be reached."""

    @property
    def available(self) -> bool:
        """Stay available, so that a lost connection is visible."""
        return True

    @property
    def is_on(self) -> bool:
        """Return whether the WC is connected or answered the last poll."""
        if self.coordinator.keep_connected:
            return self.coordinator.client.is_connected
        return self.coordinator.last_update_success
