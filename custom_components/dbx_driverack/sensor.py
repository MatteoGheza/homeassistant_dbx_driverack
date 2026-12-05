"""Input level sensors for the dbx DriveRack PA2."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CHANNELS
from .coordinator import DriveRackConfigEntry, DriveRackCoordinator
from .entity import DriveRackEntity

# Read-only, data comes from the coordinator.
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DriveRackConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        DriveRackInputLevelSensor(coordinator, channel) for channel in CHANNELS
    )


def _parse_db(raw: object) -> float | None:
    """Turn "-12.5dB" or "-12.5 dB" into -12.5."""
    if raw is None:
        return None
    try:
        return float(str(raw).replace("dB", "").strip())
    except ValueError:
        return None


class DriveRackInputLevelSensor(DriveRackEntity, SensorEntity):
    """
    Input level meter.

    Disabled by default: it changes every second while audio is playing and
    would fill the recorder database quickly.
    """

    _attr_translation_key = "input_level"
    _attr_native_unit_of_measurement = "dB"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 1
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator: DriveRackCoordinator, channel: str) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, f"level_{channel}")
        self._channel = channel
        self._attr_translation_placeholders = {"channel": channel}

    @property
    def native_value(self) -> float | None:
        """Return the input level in dB."""
        meters = self.coordinator.data.meters
        return _parse_db(meters.get("input", {}).get(self._channel, {}).get("level"))
