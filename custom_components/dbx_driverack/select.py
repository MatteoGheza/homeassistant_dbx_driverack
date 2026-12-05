"""Preset and AFS mode selects for the dbx DriveRack PA2."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import AFS_MODES
from .coordinator import DriveRackConfigEntry, DriveRackCoordinator
from .entity import DriveRackEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DriveRackConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the selects."""
    coordinator = entry.runtime_data
    async_add_entities(
        [DriveRackPresetSelect(coordinator), DriveRackAfsModeSelect(coordinator)]
    )


class DriveRackPresetSelect(DriveRackEntity, SelectEntity):
    """The active preset."""

    _attr_translation_key = "preset"

    def __init__(self, coordinator: DriveRackCoordinator) -> None:
        """Initialize the select."""
        # Keep the unique ID used by version 0.1.0 so existing entities survive.
        super().__init__(coordinator, "preset_select")

    @property
    def _labels(self) -> dict[int, str]:
        """
        Slot -> option label.

        User presets can repeat a factory preset name (on the test unit slot 5
        and slot 30 are both "M.2WaywST.Sub"). Duplicates get the slot number so
        every option is unique and recalls the right slot.
        """
        presets = self.coordinator.presets
        names = list(presets.values())
        return {
            slot: f"{name} (#{slot})" if names.count(name) > 1 else name
            for slot, name in presets.items()
        }

    @property
    def options(self) -> list[str]:
        """Return the preset names."""
        return list(self._labels.values())

    @property
    def current_option(self) -> str | None:
        """Return the active preset."""
        slot = self.coordinator.device.current_preset
        return self._labels.get(slot) if slot is not None else None

    async def async_select_option(self, option: str) -> None:
        """Recall the selected preset."""
        slot = next(s for s, label in self._labels.items() if label == option)
        await self._async_send(self.coordinator.device.async_recall_preset(slot))


class DriveRackAfsModeSelect(DriveRackEntity, SelectEntity):
    """AFS filter mode: Live or Fixed."""

    _attr_translation_key = "afs_mode"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_options = list(AFS_MODES)

    def __init__(self, coordinator: DriveRackCoordinator) -> None:
        """Initialize the select."""
        super().__init__(coordinator, "afs_mode")

    @property
    def current_option(self) -> str | None:
        """Return the AFS mode."""
        mode = self.coordinator.device.afs_mode
        return mode.lower() if mode and mode.lower() in AFS_MODES else None

    async def async_select_option(self, option: str) -> None:
        """Change the AFS mode."""
        await self._async_send(
            self.coordinator.device.async_set_afs_mode(option.capitalize())
        )
