"""AFS and output mute switches for the dbx DriveRack PA2."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import BANDS, CHANNELS
from .coordinator import DriveRackConfigEntry, DriveRackCoordinator
from .entity import DriveRackEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DriveRackConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the switches."""
    coordinator = entry.runtime_data
    entities: list[SwitchEntity] = [DriveRackAfsSwitch(coordinator)]
    entities.extend(
        DriveRackMuteSwitch(coordinator, band, channel)
        for band in BANDS
        for channel in CHANNELS
    )
    async_add_entities(entities)


class DriveRackAfsSwitch(DriveRackEntity, SwitchEntity):
    """Advanced Feedback Suppression on/off."""

    _attr_translation_key = "afs"

    def __init__(self, coordinator: DriveRackCoordinator) -> None:
        """Initialize the switch."""
        super().__init__(coordinator, "afs_status")

    @property
    def is_on(self) -> bool | None:
        """Return True if AFS is enabled."""
        return self.coordinator.device.afs_enabled

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable AFS."""
        await self._async_send(self.coordinator.device.async_set_afs_enabled(True))

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable AFS."""
        await self._async_send(self.coordinator.device.async_set_afs_enabled(False))


class DriveRackMuteSwitch(DriveRackEntity, SwitchEntity):
    """Mute of one output (band and side). On means muted."""

    _attr_translation_key = "output_mute"

    def __init__(
        self, coordinator: DriveRackCoordinator, band: str, channel: str
    ) -> None:
        """Initialize the switch."""
        super().__init__(coordinator, f"mute_{band}_{channel}")
        self._band = band
        self._channel = channel
        self._attr_translation_placeholders = {"band": band, "channel": channel}

    @property
    def available(self) -> bool:
        """Only outputs used by the current preset's crossover are available."""
        return super().available and self._band in self.coordinator.device.active_bands

    @property
    def is_on(self) -> bool:
        """Return True if the output is muted."""
        return self.coordinator.device.mutes[self._band][self._channel]

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Mute the output."""
        await self._async_send(
            self.coordinator.device.async_set_mute(self._band, self._channel, True)
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Unmute the output."""
        await self._async_send(
            self.coordinator.device.async_set_mute(self._band, self._channel, False)
        )
