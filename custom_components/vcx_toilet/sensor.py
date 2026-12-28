"""Sensors of the toilet."""

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    EntityCategory,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import VcxConfigEntry
from .entity import VcxEntity

PARALLEL_UPDATES = 0

SIGNAL_STRENGTH = SensorEntityDescription(
    key="signal_strength",
    device_class=SensorDeviceClass.SIGNAL_STRENGTH,
    native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    state_class=SensorStateClass.MEASUREMENT,
    entity_category=EntityCategory.DIAGNOSTIC,
)

# Raw level numbers. The toilet does not say which unit they stand for.
_RAW_LEVELS = (
    "radar_level",
    "lid_close_time",
    "lid_open_force",
    "seat_open_force",
    "lid_close_force",
    "seat_close_force",
    "foam_level",
    "full_flush_mode",
    "full_flush_volume",
    "full_flush_lower",
    "light_flush_volume",
    "light_flush_upper",
    "light_flush_lower",
    "foot_sensor_level",
    "foot_sensor_distance",
    "sterilization_time",
)

SENSORS = (
    SensorEntityDescription(
        key="air_percentage",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="water_percentage",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="water_pressure", state_class=SensorStateClass.MEASUREMENT
    ),
    SensorEntityDescription(
        key="ambient_light_brightness",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    *(
        SensorEntityDescription(
            key=key,
            entity_category=EntityCategory.DIAGNOSTIC,
            entity_registry_enabled_default=False,
        )
        for key in _RAW_LEVELS
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VcxConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            VcxSignalSensor(coordinator, SIGNAL_STRENGTH),
            *(VcxSensor(coordinator, item) for item in SENSORS),
        ]
    )


class VcxSensor(VcxEntity, SensorEntity):
    """One number from the toilet's status."""

    @property
    def native_value(self) -> int | None:
        """Return the reported value."""
        return self.coordinator.data.get(self.entity_description.key)


class VcxSignalSensor(VcxEntity, SensorEntity):
    """Bluetooth signal strength of the last advertisement."""

    @property
    def native_value(self) -> int | None:
        """Return the signal strength."""
        return self.coordinator.rssi
