"""Base entity for the VCX Smart WC integration."""

from collections.abc import Callable, Iterable

from homeassistant.core import callback
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER, MODEL
from .coordinator import VcxCoordinator


@callback
def async_add_once_reported(
    coordinator: VcxCoordinator,
    async_add_entities: AddConfigEntryEntitiesCallback,
    create: Callable[[], Iterable["VcxEntity"]],
) -> None:
    """Add status entities as soon as the WC reports a status.

    Many WCs never do. They get no entities that would stay unknown forever.
    """
    added = False

    @callback
    def add_if_reported() -> None:
        nonlocal added
        if not added and coordinator.client.state:
            added = True
            async_add_entities(create())

    add_if_reported()
    coordinator.config_entry.async_on_unload(
        coordinator.async_add_listener(add_if_reported)
    )


class VcxEntity(CoordinatorEntity[VcxCoordinator]):
    """An entity that belongs to the WC.

    Names come from the translation files, never from code.
    """

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: VcxCoordinator, description: EntityDescription
    ) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_translation_key = description.key
        self._attr_unique_id = f"{coordinator.address}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.address)},
            connections={(CONNECTION_BLUETOOTH, coordinator.address)},
            manufacturer=MANUFACTURER,
            model=MODEL,
            name=coordinator.config_entry.title,
        )
