"""Mute all / unmute all buttons for the dbx DriveRack PA2."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import DriveRackConfigEntry, DriveRackCoordinator
from .entity import DriveRackEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DriveRackConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the buttons."""
    coordinator = entry.runtime_data
    async_add_entities(
        [DriveRackMuteAllButton(coordinator), DriveRackUnmuteAllButton(coordinator)]
    )


class DriveRackMuteAllButton(DriveRackEntity, ButtonEntity):
    """Mute every output used by the current preset."""

    _attr_translation_key = "mute_all"

    def __init__(self, coordinator: DriveRackCoordinator) -> None:
        """Initialize the button."""
        super().__init__(coordinator, "mute_all")

    async def async_press(self) -> None:
        """Mute all outputs."""
        await self._async_send(self.coordinator.device.async_mute_all())


class DriveRackUnmuteAllButton(DriveRackEntity, ButtonEntity):
    """Unmute every output used by the current preset."""

    _attr_translation_key = "unmute_all"

    def __init__(self, coordinator: DriveRackCoordinator) -> None:
        """Initialize the button."""
        super().__init__(coordinator, "unmute_all")

    async def async_press(self) -> None:
        """Unmute all outputs."""
        await self._async_send(self.coordinator.device.async_unmute_all())
