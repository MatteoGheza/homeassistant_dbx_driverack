"""Config flow tests."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_HOST, CONF_PASSWORD
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pydbxdriverack import PA2AuthError, PA2ConnectionError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dbx_driverack.const import DOMAIN

from .conftest import HOST


async def test_user_flow(
    hass: HomeAssistant, mock_pa2: tuple[MagicMock, MagicMock]
) -> None:
    """A reachable PA2 creates an entry named after the device."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: f" {HOST} ", CONF_PASSWORD: "secret"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "My DriveRack"
    assert result["data"] == {CONF_HOST: HOST, CONF_PASSWORD: "secret"}
    assert result["result"].unique_id == HOST


@pytest.mark.parametrize(
    ("error", "key"),
    [
        (PA2ConnectionError("down"), "cannot_connect"),
        (PA2AuthError("nope"), "invalid_auth"),
        (RuntimeError("boom"), "unknown"),
    ],
)
async def test_user_flow_errors_recover(
    hass: HomeAssistant,
    mock_pa2: tuple[MagicMock, MagicMock],
    error: Exception,
    key: str,
) -> None:
    """Errors are shown on the form and the user can try again."""
    connection, _ = mock_pa2
    original = connection.connect.side_effect
    connection.connect.side_effect = error

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: HOST, CONF_PASSWORD: "administrator"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": key}

    connection.connect.side_effect = original
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: HOST, CONF_PASSWORD: "administrator"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_user_flow_already_configured(
    hass: HomeAssistant,
    mock_pa2: tuple[MagicMock, MagicMock],
    mock_config_entry: MockConfigEntry,
) -> None:
    """The same host cannot be added twice."""
    mock_config_entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: HOST, CONF_PASSWORD: "administrator"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reauth_flow(
    hass: HomeAssistant,
    mock_pa2: tuple[MagicMock, MagicMock],
    mock_config_entry: MockConfigEntry,
) -> None:
    """A new password is validated and stored."""
    connection, _ = mock_pa2
    mock_config_entry.add_to_hass(hass)
    result = await mock_config_entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"

    original = connection.connect.side_effect
    connection.connect.side_effect = PA2AuthError("nope")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_PASSWORD: "wrong"}
    )
    assert result["errors"] == {"base": "invalid_auth"}

    connection.connect.side_effect = original
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_PASSWORD: "new-password"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert mock_config_entry.data[CONF_PASSWORD] == "new-password"


async def test_reconfigure_flow(
    hass: HomeAssistant,
    mock_pa2: tuple[MagicMock, MagicMock],
    mock_config_entry: MockConfigEntry,
) -> None:
    """Host and password can be changed."""
    mock_config_entry.add_to_hass(hass)
    result = await mock_config_entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "reconfigure"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "192.0.2.20", CONF_PASSWORD: "pw"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert mock_config_entry.data == {CONF_HOST: "192.0.2.20", CONF_PASSWORD: "pw"}
    assert mock_config_entry.unique_id == "192.0.2.20"


async def test_reconfigure_flow_cannot_connect(
    hass: HomeAssistant,
    mock_pa2: tuple[MagicMock, MagicMock],
    mock_config_entry: MockConfigEntry,
) -> None:
    """A wrong new host keeps the form open."""
    connection, _ = mock_pa2
    mock_config_entry.add_to_hass(hass)
    result = await mock_config_entry.start_reconfigure_flow(hass)
    connection.connect.side_effect = PA2ConnectionError("down")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "192.0.2.99", CONF_PASSWORD: "pw"}
    )
    assert result["errors"] == {"base": "cannot_connect"}
