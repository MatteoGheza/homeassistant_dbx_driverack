"""Connection handling and data updates for the dbx DriveRack PA2."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PASSWORD
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from pydbxdriverack import PA2AuthError, PA2Connection, PA2ConnectionError, PA2Device

from .const import DOMAIN, OFFLINE_RETRY_MAX, OFFLINE_RETRY_MIN, ONLINE_UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)

type DriveRackConfigEntry = ConfigEntry[DriveRackCoordinator]
type FeedbackListener = Callable[[int, str, bool], None]


@dataclass
class DriveRackData:
    """Polled meter data. Pushed state lives on ``coordinator.device``."""

    meters: dict[str, dict[str, Any]] = field(default_factory=dict)


class DriveRackCoordinator(DataUpdateCoordinator[DriveRackData]):
    """
    Keep one TCP session to the PA2 and reconnect when it comes back.

    The PA2 is usually switched off most of the week. While it is off, the
    update interval grows up to OFFLINE_RETRY_MAX so Home Assistant makes one
    connection attempt every couple of minutes, and DataUpdateCoordinator logs
    the outage once and the recovery once.
    """

    config_entry: DriveRackConfigEntry

    def __init__(self, hass: HomeAssistant, entry: DriveRackConfigEntry) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=ONLINE_UPDATE_INTERVAL,
        )
        self.connection = PA2Connection(
            entry.data[CONF_HOST], password=entry.data[CONF_PASSWORD]
        )
        self.device = PA2Device(self.connection)
        self.presets: dict[int, str] = {}
        self._feedback_listeners: list[FeedbackListener] = []
        self._retry_interval = OFFLINE_RETRY_MIN
        self._remove_device_listener: CALLBACK_TYPE | None = None

    async def async_connect(self) -> None:
        """
        Open the session and load everything that is pushed afterwards.

        Raises PA2AuthError or PA2ConnectionError; callers translate them.
        """
        await self.connection.connect()
        await self.device.async_update_info()
        self.presets = await self.device.async_get_preset_names()
        await self.device.async_subscribe_state()
        await self.device.async_monitor_afs_filters(self._on_feedback)
        if self._remove_device_listener is None:
            self._remove_device_listener = self.device.add_listener(
                self._on_device_push
            )

    async def async_shutdown(self) -> None:
        """Close the connection when the entry is unloaded."""
        await super().async_shutdown()
        if self._remove_device_listener is not None:
            self._remove_device_listener()
            self._remove_device_listener = None
        await self.connection.disconnect()

    @callback
    def _on_device_push(self) -> None:
        """Mute, preset or AFS changed on the device: update entities right away."""
        self.async_update_listeners()

    @callback
    def _on_feedback(self, band: int, frequency: str, active: bool) -> None:
        for listener in list(self._feedback_listeners):
            listener(band, frequency, active)

    @callback
    def async_add_feedback_listener(self, listener: FeedbackListener) -> CALLBACK_TYPE:
        """Register a callback for AFS filter changes. Returns a remove function."""
        self._feedback_listeners.append(listener)

        @callback
        def remove() -> None:
            self._feedback_listeners.remove(listener)

        return remove

    async def _async_go_offline(self) -> None:
        await self.connection.disconnect()
        self.update_interval = self._retry_interval
        self._retry_interval = min(self._retry_interval * 2, OFFLINE_RETRY_MAX)

    async def _async_update_data(self) -> DriveRackData:
        if not self.connection.is_online:
            try:
                await self.async_connect()
            except PA2AuthError as err:
                await self._async_go_offline()
                raise ConfigEntryAuthFailed(
                    translation_domain=DOMAIN, translation_key="invalid_auth"
                ) from err
            except PA2ConnectionError as err:
                await self._async_go_offline()
                raise UpdateFailed(
                    translation_domain=DOMAIN,
                    translation_key="cannot_connect",
                    translation_placeholders={"host": self.connection.host},
                ) from err

        try:
            meters = await self.device.async_poll_meters()
        except PA2ConnectionError as err:
            await self._async_go_offline()
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="connection_lost",
                translation_placeholders={"host": self.connection.host},
            ) from err

        self.update_interval = ONLINE_UPDATE_INTERVAL
        self._retry_interval = OFFLINE_RETRY_MIN
        return DriveRackData(meters=meters)
