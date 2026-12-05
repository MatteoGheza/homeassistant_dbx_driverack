"""Base entity for the dbx DriveRack PA2."""

from __future__ import annotations

from collections.abc import Awaitable

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from pydbxdriverack import PA2ConnectionError

from .const import DOMAIN
from .coordinator import DriveRackCoordinator


class DriveRackEntity(CoordinatorEntity[DriveRackCoordinator]):
    """Entity attached to the PA2 device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: DriveRackCoordinator, key: str) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        entry = coordinator.config_entry
        device = coordinator.device
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="dbx",
            model="DriveRack PA2",
            sw_version=device.software_version,
        )

    async def _async_send(self, command: Awaitable[object]) -> None:
        """Run a device command, turning library errors into a translated HA error."""
        try:
            await command
        except PA2ConnectionError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="command_failed",
                translation_placeholders={"error": str(err)},
            ) from err
