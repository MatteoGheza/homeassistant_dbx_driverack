"""Feedback (Larsen) event for the dbx DriveRack PA2."""

from __future__ import annotations

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import EVENT_FEEDBACK_CLEARED, EVENT_FEEDBACK_DETECTED
from .coordinator import DriveRackConfigEntry, DriveRackCoordinator
from .entity import DriveRackEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DriveRackConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the event entity."""
    async_add_entities([DriveRackFeedbackEvent(entry.runtime_data)])


class DriveRackFeedbackEvent(DriveRackEntity, EventEntity):
    """Fires when AFS places or releases one of its 12 feedback filters."""

    _attr_translation_key = "feedback"
    _attr_event_types = [EVENT_FEEDBACK_DETECTED, EVENT_FEEDBACK_CLEARED]

    def __init__(self, coordinator: DriveRackCoordinator) -> None:
        """Initialize the event entity."""
        super().__init__(coordinator, "larsen_event")

    async def async_added_to_hass(self) -> None:
        """Listen for AFS filter changes."""
        await super().async_added_to_hass()
        self.async_on_remove(
            self.coordinator.async_add_feedback_listener(self._on_feedback)
        )

    @callback
    def _on_feedback(self, band: int, frequency: str, active: bool) -> None:
        self._trigger_event(
            EVENT_FEEDBACK_DETECTED if active else EVENT_FEEDBACK_CLEARED,
            {"band": band, "frequency": frequency, "active": active},
        )
        self.async_write_ha_state()
