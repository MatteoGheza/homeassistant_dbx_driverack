"""Clip and limiter binary sensors for the dbx DriveRack PA2."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import BANDS, CHANNELS
from .coordinator import DriveRackConfigEntry, DriveRackCoordinator
from .entity import DriveRackEntity

# Read-only, data comes from the coordinator.
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DriveRackConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors."""
    coordinator = entry.runtime_data
    entities: list[BinarySensorEntity] = [
        DriveRackInputClipSensor(coordinator, channel) for channel in CHANNELS
    ]
    entities.extend(DriveRackLimiterSensor(coordinator, band) for band in BANDS)
    async_add_entities(entities)


class DriveRackInputClipSensor(DriveRackEntity, BinarySensorEntity):
    """Input clip indicator."""

    _attr_translation_key = "input_clip"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator: DriveRackCoordinator, channel: str) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, f"clipping_{channel}")
        self._channel = channel
        self._attr_translation_placeholders = {"channel": channel}

    @property
    def is_on(self) -> bool:
        """Return True while the input is clipping."""
        meters = self.coordinator.data.meters
        return bool(meters.get("input", {}).get(self._channel, {}).get("clip", False))


class DriveRackLimiterSensor(DriveRackEntity, BinarySensorEntity):
    """Output limiter active (Knee or Over) for one band."""

    _attr_translation_key = "limiter"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator: DriveRackCoordinator, band: str) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, f"limiter_{band}")
        self._band = band
        self._attr_translation_placeholders = {"band": band}

    @property
    def available(self) -> bool:
        """Only bands used by the current preset's crossover are available."""
        return super().available and self._band in self.coordinator.device.active_bands

    @property
    def is_on(self) -> bool:
        """Return True while the limiter is acting."""
        limiter = self.coordinator.data.meters.get("limiter", {}).get(self._band, {})
        return bool(limiter.get("triggered", False))

    @property
    def extra_state_attributes(self) -> dict[str, str | None]:
        """Expose the raw limiter state (Under, Knee, Over)."""
        limiter = self.coordinator.data.meters.get("limiter", {}).get(self._band, {})
        return {"state": limiter.get("raw_value")}
