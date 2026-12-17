"""Config flow for the dbx DriveRack PA2."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_PASSWORD
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
from pydbxdriverack import PA2AuthError, PA2Connection, PA2ConnectionError, PA2Device

from .const import DEFAULT_PASSWORD, DOMAIN

_LOGGER = logging.getLogger(__name__)

PASSWORD_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


async def _async_validate(host: str, password: str) -> str:
    """
    Log in to the PA2 and return its device name.

    Raises PA2AuthError or PA2ConnectionError.
    """
    connection = PA2Connection(host, password=password)
    try:
        await connection.connect()
        device = PA2Device(connection)
        await device.async_update_info()
    finally:
        await connection.disconnect()
    return device.device_name


class DriveRackConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for the dbx DriveRack PA2."""

    VERSION = 1

    async def _async_try(
        self, host: str, password: str, errors: dict[str, str]
    ) -> str | None:
        try:
            return await _async_validate(host, password)
        except PA2AuthError:
            errors["base"] = "invalid_auth"
        except PA2ConnectionError:
            errors["base"] = "cannot_connect"
        except Exception:
            _LOGGER.exception("Unexpected error while connecting to %s", host)
            errors["base"] = "unknown"
        return None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for host and password."""
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            await self.async_set_unique_id(host)
            self._abort_if_unique_id_configured()
            name = await self._async_try(host, user_input[CONF_PASSWORD], errors)
            if name is not None:
                return self.async_create_entry(
                    title=name or f"DriveRack PA2 ({host})",
                    data={CONF_HOST: host, CONF_PASSWORD: user_input[CONF_PASSWORD]},
                )

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema(
                    {
                        vol.Required(CONF_HOST): str,
                        vol.Required(
                            CONF_PASSWORD, default=DEFAULT_PASSWORD
                        ): PASSWORD_SELECTOR,
                    }
                ),
                user_input,
            ),
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Start reauthentication after the device rejected the stored password."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the new password."""
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            name = await self._async_try(
                entry.data[CONF_HOST], user_input[CONF_PASSWORD], errors
            )
            if name is not None:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_PASSWORD: user_input[CONF_PASSWORD]}
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_PASSWORD): PASSWORD_SELECTOR}),
            description_placeholders={"host": entry.data[CONF_HOST]},
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change host or password of an existing entry."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            if host != entry.unique_id:
                await self.async_set_unique_id(host)
                self._abort_if_unique_id_configured()
            name = await self._async_try(host, user_input[CONF_PASSWORD], errors)
            if name is not None:
                return self.async_update_reload_and_abort(
                    entry,
                    unique_id=host,
                    data_updates={
                        CONF_HOST: host,
                        CONF_PASSWORD: user_input[CONF_PASSWORD],
                    },
                )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema(
                    {
                        vol.Required(CONF_HOST): str,
                        vol.Required(CONF_PASSWORD): PASSWORD_SELECTOR,
                    }
                ),
                user_input or {CONF_HOST: entry.data[CONF_HOST]},
            ),
            errors=errors,
        )
