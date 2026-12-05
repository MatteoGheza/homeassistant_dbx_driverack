"""Fixtures for the dbx DriveRack PA2 tests."""

from __future__ import annotations

from collections.abc import Generator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.const import CONF_HOST, CONF_PASSWORD
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dbx_driverack.const import DOMAIN

HOST = "192.0.2.10"
PRESETS = {1: "BASE", 2: "GREST", 5: "M.2WaywST.Sub", 30: "M.2WaywST.Sub"}
METERS = {
    "input": {
        "Left": {"level": "-12.5dB", "clip": False},
        "Right": {"level": "-120.0dB", "clip": True},
    },
    "output": {},
    "limiter": {
        "High": {"triggered": False, "raw_value": "Under"},
        "Low": {"triggered": True, "raw_value": "Over"},
    },
}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Load custom_components/ in every test."""


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """Return a config entry for a PA2."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="My DriveRack",
        unique_id=HOST,
        data={CONF_HOST: HOST, CONF_PASSWORD: "administrator"},
    )


def _make_device() -> MagicMock:
    device = MagicMock()
    device.device_name = "My DriveRack"
    device.software_version = "1.2.0.1"
    device.current_preset = 2
    device.num_bands = 2
    device.mono_sub = False
    device.active_bands = ["High", "Low"]
    device.afs_enabled = True
    device.afs_mode = "Live"
    device.mutes = {b: {"Left": False, "Right": False} for b in ("High", "Mid", "Low")}
    device.async_update_info = AsyncMock(return_value={})
    device.async_get_preset_names = AsyncMock(return_value=dict(PRESETS))
    device.async_subscribe_state = AsyncMock()
    device.async_monitor_afs_filters = AsyncMock()
    device.async_poll_meters = AsyncMock(return_value=METERS)
    device.async_recall_preset = AsyncMock()
    device.async_set_mute = AsyncMock()
    device.async_mute_all = AsyncMock()
    device.async_unmute_all = AsyncMock()
    device.async_set_afs_enabled = AsyncMock()
    device.async_set_afs_mode = AsyncMock()
    device.add_listener = MagicMock(return_value=MagicMock())
    device.as_dict = MagicMock(return_value={"device_name": "My DriveRack"})
    return device


@pytest.fixture
def mock_pa2() -> Generator[tuple[MagicMock, MagicMock]]:
    """Patch the library in the coordinator and in the config flow."""
    connection = MagicMock()
    connection.host = HOST
    connection.is_online = False

    async def connect() -> None:
        connection.is_online = True

    async def disconnect() -> None:
        connection.is_online = False

    connection.connect = AsyncMock(side_effect=connect)
    connection.disconnect = AsyncMock(side_effect=disconnect)
    device = _make_device()

    with (
        patch(
            "custom_components.dbx_driverack.coordinator.PA2Connection",
            return_value=connection,
        ),
        patch(
            "custom_components.dbx_driverack.coordinator.PA2Device", return_value=device
        ),
        patch(
            "custom_components.dbx_driverack.config_flow.PA2Connection",
            return_value=connection,
        ),
        patch(
            "custom_components.dbx_driverack.config_flow.PA2Device", return_value=device
        ),
    ):
        yield connection, device
