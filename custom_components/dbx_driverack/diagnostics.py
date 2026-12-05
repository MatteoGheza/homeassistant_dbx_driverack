"""Diagnostics for the dbx DriveRack PA2."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_PASSWORD
from homeassistant.core import HomeAssistant

from .coordinator import DriveRackConfigEntry

TO_REDACT = {CONF_PASSWORD}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: DriveRackConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = entry.runtime_data
    return {
        "entry": async_redact_data(entry.as_dict(), TO_REDACT),
        "online": coordinator.connection.is_online,
        "last_update_success": coordinator.last_update_success,
        "update_interval": str(coordinator.update_interval),
        "device": coordinator.device.as_dict(),
        "active_bands": coordinator.device.active_bands,
        "presets": coordinator.presets,
        "meters": coordinator.data.meters if coordinator.data else None,
    }
