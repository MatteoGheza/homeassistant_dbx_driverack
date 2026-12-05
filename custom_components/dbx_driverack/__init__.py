"""The dbx DriveRack PA2 integration."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from pydbxdriverack import PA2AuthError, PA2ConnectionError

from .const import DOMAIN
from .coordinator import DriveRackConfigEntry, DriveRackCoordinator

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.EVENT,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]


async def async_setup_entry(hass: HomeAssistant, entry: DriveRackConfigEntry) -> bool:
    """
    Set up a PA2 from a config entry.

    If the PA2 is switched off, ConfigEntryNotReady makes Home Assistant retry
    in the background (up to every ~80 s). Only the first failure is logged at
    warning level, later retries are logged at debug level.
    """
    coordinator = DriveRackCoordinator(hass, entry)
    try:
        await coordinator.async_connect()
    except PA2AuthError as err:
        await coordinator.connection.disconnect()
        raise ConfigEntryAuthFailed(
            translation_domain=DOMAIN, translation_key="invalid_auth"
        ) from err
    except PA2ConnectionError as err:
        await coordinator.connection.disconnect()
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="cannot_connect",
            translation_placeholders={"host": coordinator.connection.host},
        ) from err

    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: DriveRackConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        await entry.runtime_data.async_shutdown()
    return unload_ok
