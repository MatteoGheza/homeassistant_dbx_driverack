"""Entity tests."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from homeassistant.components.button import DOMAIN as BUTTON_DOMAIN
from homeassistant.components.button import SERVICE_PRESS
from homeassistant.components.select import (
    ATTR_OPTION,
    ATTR_OPTIONS,
    SERVICE_SELECT_OPTION,
)
from homeassistant.components.select import (
    DOMAIN as SELECT_DOMAIN,
)
from homeassistant.components.switch import DOMAIN as SWITCH_DOMAIN
from homeassistant.const import (
    ATTR_ENTITY_ID,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from pydbxdriverack import PA2TimeoutError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dbx_driverack.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.dbx_driverack.sensor import _parse_db


@pytest.fixture
async def loaded(
    hass: HomeAssistant,
    mock_pa2: tuple[MagicMock, MagicMock],
    mock_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
) -> MagicMock:
    """Set up the entry with the level sensors enabled."""
    mock_config_entry.add_to_hass(hass)
    for channel in ("Left", "Right"):
        entity_registry.async_get_or_create(
            "sensor",
            "dbx_driverack",
            f"{mock_config_entry.entry_id}_level_{channel}",
            config_entry=mock_config_entry,
            suggested_object_id=f"my_driverack_input_{channel.lower()}_level",
            disabled_by=None,
        )
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    return mock_pa2[1]


async def test_preset_select(hass: HomeAssistant, loaded: MagicMock) -> None:
    """Duplicate names get the slot number, selecting recalls the right slot."""
    state = hass.states.get("select.my_driverack_preset")
    assert state.state == "GREST"
    assert state.attributes[ATTR_OPTIONS] == [
        "BASE",
        "GREST",
        "M.2WaywST.Sub (#5)",
        "M.2WaywST.Sub (#30)",
    ]
    await hass.services.async_call(
        SELECT_DOMAIN,
        SERVICE_SELECT_OPTION,
        {
            ATTR_ENTITY_ID: "select.my_driverack_preset",
            ATTR_OPTION: "M.2WaywST.Sub (#30)",
        },
        blocking=True,
    )
    loaded.async_recall_preset.assert_awaited_once_with(30)


async def test_afs_mode_select(hass: HomeAssistant, loaded: MagicMock) -> None:
    """AFS mode uses translated lowercase options."""
    assert hass.states.get("select.my_driverack_afs_mode").state == "live"
    await hass.services.async_call(
        SELECT_DOMAIN,
        SERVICE_SELECT_OPTION,
        {ATTR_ENTITY_ID: "select.my_driverack_afs_mode", ATTR_OPTION: "fixed"},
        blocking=True,
    )
    loaded.async_set_afs_mode.assert_awaited_once_with("Fixed")


async def test_switches(hass: HomeAssistant, loaded: MagicMock) -> None:
    """AFS and mute switches call the library; unused bands are unavailable."""
    assert hass.states.get("switch.my_driverack_afs").state == STATE_ON
    assert hass.states.get("switch.my_driverack_high_left_mute").state == STATE_OFF
    assert (
        hass.states.get("switch.my_driverack_mid_left_mute").state == STATE_UNAVAILABLE
    )

    await hass.services.async_call(
        SWITCH_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: "switch.my_driverack_low_right_mute"},
        blocking=True,
    )
    loaded.async_set_mute.assert_awaited_once_with("Low", "Right", True)

    await hass.services.async_call(
        SWITCH_DOMAIN,
        SERVICE_TURN_OFF,
        {ATTR_ENTITY_ID: "switch.my_driverack_afs"},
        blocking=True,
    )
    loaded.async_set_afs_enabled.assert_awaited_once_with(False)


async def test_push_updates_state(hass: HomeAssistant, loaded: MagicMock) -> None:
    """A pushed mute change is written without waiting for the next poll."""
    listener = loaded.add_listener.call_args.args[0]
    loaded.mutes["High"]["Left"] = True
    listener()
    await hass.async_block_till_done()
    assert hass.states.get("switch.my_driverack_high_left_mute").state == STATE_ON


async def test_command_error(hass: HomeAssistant, loaded: MagicMock) -> None:
    """Library errors become a HomeAssistantError."""
    loaded.async_mute_all.side_effect = PA2TimeoutError("no answer")
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            BUTTON_DOMAIN,
            SERVICE_PRESS,
            {ATTR_ENTITY_ID: "button.my_driverack_mute_all"},
            blocking=True,
        )


async def test_buttons(hass: HomeAssistant, loaded: MagicMock) -> None:
    """Mute all and unmute all."""
    for entity_id in ("button.my_driverack_mute_all", "button.my_driverack_unmute_all"):
        await hass.services.async_call(
            BUTTON_DOMAIN, SERVICE_PRESS, {ATTR_ENTITY_ID: entity_id}, blocking=True
        )
    loaded.async_mute_all.assert_awaited_once()
    loaded.async_unmute_all.assert_awaited_once()


async def test_meters(hass: HomeAssistant, loaded: MagicMock) -> None:
    """Levels, clip and limiter come from the polled meters."""
    assert hass.states.get("sensor.my_driverack_input_left_level").state == "-12.5"
    assert (
        hass.states.get("binary_sensor.my_driverack_input_right_clipping").state
        == STATE_ON
    )
    assert (
        hass.states.get("binary_sensor.my_driverack_input_left_clipping").state
        == STATE_OFF
    )
    low = hass.states.get("binary_sensor.my_driverack_low_limiter")
    assert low.state == STATE_ON
    assert low.attributes["state"] == "Over"
    assert (
        hass.states.get("binary_sensor.my_driverack_mid_limiter").state
        == STATE_UNAVAILABLE
    )


async def test_level_sensor_disabled_by_default(
    hass: HomeAssistant,
    mock_pa2: tuple[MagicMock, MagicMock],
    mock_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
) -> None:
    """Level sensors would flood the recorder, so they start disabled."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    entry = entity_registry.async_get("sensor.my_driverack_input_left_level")
    assert entry is not None
    assert entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION


async def test_feedback_event(hass: HomeAssistant, loaded: MagicMock) -> None:
    """AFS filter changes fire the event entity."""
    callback = loaded.async_monitor_afs_filters.call_args.args[0]
    callback(4, "2.5kHz", True)
    await hass.async_block_till_done()
    state = hass.states.get("event.my_driverack_feedback")
    assert state.attributes["event_type"] == "larsen_detected"
    assert state.attributes["frequency"] == "2.5kHz"
    assert state.attributes["band"] == 4


async def test_diagnostics(
    hass: HomeAssistant, loaded: MagicMock, mock_config_entry: MockConfigEntry
) -> None:
    """The password is redacted."""
    data = await async_get_config_entry_diagnostics(hass, mock_config_entry)
    assert data["entry"]["data"]["password"] == "**REDACTED**"
    assert data["presets"][30] == "M.2WaywST.Sub"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("-12.5dB", -12.5), ("-3 dB", -3.0), (None, None), ("error", None)],
)
def test_parse_db(raw: object, expected: float | None) -> None:
    """Meter strings from the PA2 are parsed into floats."""
    assert _parse_db(raw) == expected


async def test_switch_reverse_actions(hass: HomeAssistant, loaded: MagicMock) -> None:
    """Turning AFS on and unmuting an output."""
    await hass.services.async_call(
        SWITCH_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: "switch.my_driverack_afs"},
        blocking=True,
    )
    loaded.async_set_afs_enabled.assert_awaited_once_with(True)
    await hass.services.async_call(
        SWITCH_DOMAIN,
        SERVICE_TURN_OFF,
        {ATTR_ENTITY_ID: "switch.my_driverack_high_right_mute"},
        blocking=True,
    )
    loaded.async_set_mute.assert_awaited_once_with("High", "Right", False)
