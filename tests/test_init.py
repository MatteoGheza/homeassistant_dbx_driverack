"""Setup, unload and connection handling tests."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import MagicMock

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from pydbxdriverack import PA2AuthError, PA2ConnectionError, PA2TimeoutError
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.dbx_driverack.const import (
    OFFLINE_RETRY_MAX,
    OFFLINE_RETRY_MIN,
    ONLINE_UPDATE_INTERVAL,
)

PRESET_ENTITY = "select.my_driverack_preset"


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_setup_and_unload(
    hass: HomeAssistant,
    mock_pa2: tuple[MagicMock, MagicMock],
    mock_config_entry: MockConfigEntry,
) -> None:
    """The entry loads, subscribes to pushes and closes the socket on unload."""
    connection, device = mock_pa2
    await _setup(hass, mock_config_entry)
    assert mock_config_entry.state is ConfigEntryState.LOADED
    device.async_subscribe_state.assert_awaited_once()
    device.async_monitor_afs_filters.assert_awaited_once()

    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
    assert mock_config_entry.state is ConfigEntryState.NOT_LOADED
    assert connection.is_online is False


async def test_setup_retry_when_switched_off(
    hass: HomeAssistant,
    mock_pa2: tuple[MagicMock, MagicMock],
    mock_config_entry: MockConfigEntry,
) -> None:
    """A PA2 that is off puts the entry in setup retry, not in error."""
    connection, _ = mock_pa2
    connection.connect.side_effect = PA2ConnectionError("unreachable")
    await _setup(hass, mock_config_entry)
    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_setup_auth_failed_starts_reauth(
    hass: HomeAssistant,
    mock_pa2: tuple[MagicMock, MagicMock],
    mock_config_entry: MockConfigEntry,
) -> None:
    """A rejected password asks the user for a new one."""
    connection, _ = mock_pa2
    connection.connect.side_effect = PA2AuthError("nope")
    await _setup(hass, mock_config_entry)
    assert mock_config_entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert [flow["context"]["source"] for flow in flows] == ["reauth"]


async def test_switched_off_then_on(
    hass: HomeAssistant,
    mock_pa2: tuple[MagicMock, MagicMock],
    mock_config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Going offline backs off up to OFFLINE_RETRY_MAX, coming back resumes polling."""
    connection, device = mock_pa2
    await _setup(hass, mock_config_entry)
    coordinator = mock_config_entry.runtime_data
    assert hass.states.get(PRESET_ENTITY).state == "GREST"

    # Switched off: the next meter poll times out.
    device.async_poll_meters.side_effect = PA2TimeoutError("no answer")
    connection.connect.side_effect = PA2ConnectionError("unreachable")
    freezer.tick(ONLINE_UPDATE_INTERVAL)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(PRESET_ENTITY).state == STATE_UNAVAILABLE
    assert coordinator.update_interval == OFFLINE_RETRY_MIN

    # Each failed reconnect doubles the wait, up to the maximum.
    intervals = []
    for _ in range(5):
        freezer.tick(coordinator.update_interval)
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        intervals.append(coordinator.update_interval)
    assert intervals[-1] == OFFLINE_RETRY_MAX
    assert intervals == sorted(intervals)

    # Switched on again.
    device.async_poll_meters.side_effect = None
    connection.connect.side_effect = None
    connection.connect.side_effect = lambda: setattr(connection, "is_online", True)
    freezer.tick(coordinator.update_interval)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(PRESET_ENTITY).state == "GREST"
    assert coordinator.update_interval == ONLINE_UPDATE_INTERVAL


async def test_auth_failure_while_running_starts_reauth(
    hass: HomeAssistant,
    mock_pa2: tuple[MagicMock, MagicMock],
    mock_config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """If the password changes on the device, reauth is requested on reconnect."""
    connection, device = mock_pa2
    await _setup(hass, mock_config_entry)
    device.async_poll_meters.side_effect = PA2ConnectionError("dropped")
    freezer.tick(ONLINE_UPDATE_INTERVAL)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    connection.connect.side_effect = PA2AuthError("nope")
    freezer.tick(timedelta(seconds=OFFLINE_RETRY_MIN.total_seconds()))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    flows = hass.config_entries.flow.async_progress()
    assert [flow["context"]["source"] for flow in flows] == ["reauth"]
