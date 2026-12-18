"""Config flow."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_CLOCK_SYNC,
    CONF_DECODER_PREFIX,
    CONF_EBUSD_PREFIX,
    CONF_WRITES,
    CONF_ZONES,
    DEFAULT_DECODER_PREFIX,
    DEFAULT_EBUSD_PREFIX,
    DEFAULT_ZONES,
    DOMAIN,
)

_PREFIX_CHARS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-/")


def _schema(defaults: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_EBUSD_PREFIX, default=defaults.get(CONF_EBUSD_PREFIX, DEFAULT_EBUSD_PREFIX)): str,
            vol.Required(
                CONF_DECODER_PREFIX, default=defaults.get(CONF_DECODER_PREFIX, DEFAULT_DECODER_PREFIX)
            ): str,
            vol.Required(CONF_ZONES, default=defaults.get(CONF_ZONES, DEFAULT_ZONES)): selector.NumberSelector(
                selector.NumberSelectorConfig(min=1, max=3, step=1, mode=selector.NumberSelectorMode.BOX)
            ),
            vol.Required(CONF_WRITES, default=defaults.get(CONF_WRITES, False)): bool,
            vol.Required(CONF_CLOCK_SYNC, default=defaults.get(CONF_CLOCK_SYNC, False)): bool,
        }
    )


def _validate(user_input: dict[str, Any]) -> dict[str, str]:
    errors: dict[str, str] = {}
    for key in (CONF_EBUSD_PREFIX, CONF_DECODER_PREFIX):
        value = user_input[key].strip().strip("/")
        if not value or not set(value) <= _PREFIX_CHARS:
            errors[key] = "invalid_prefix"
        user_input[key] = value
    user_input[CONF_ZONES] = int(user_input[CONF_ZONES])
    return errors


class NimbusFlexConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate(user_input)
            if not errors:
                await self.async_set_unique_id(user_input[CONF_EBUSD_PREFIX])
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title="Nimbus Flex", data=user_input)
        return self.async_show_form(step_id="user", data_schema=_schema(user_input or {}), errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return NimbusFlexOptionsFlow()


class NimbusFlexOptionsFlow(OptionsFlow):
    """Change prefixes and zone count."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate(user_input)
            if not errors:
                return self.async_create_entry(data=user_input)
        current = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(step_id="init", data_schema=_schema(user_input or current), errors=errors)
