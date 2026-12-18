"""Ariston Nimbus Flex heat pump over ebusd MQTT (read-only)."""

from __future__ import annotations

import logging

from homeassistant.components import mqtt
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .const import (
    CONF_DECODER_PREFIX,
    CONF_EBUSD_PREFIX,
    CONF_ZONES,
    DEFAULT_DECODER_PREFIX,
    DEFAULT_EBUSD_PREFIX,
    DEFAULT_ZONES,
    DOMAIN,
    PLATFORMS,
)
from .hub import NimbusHub

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up from a config entry."""
    if not await mqtt.async_wait_for_mqtt_client(hass):
        raise ConfigEntryNotReady("MQTT is not available")

    conf = {**entry.data, **entry.options}
    hub = NimbusHub(
        hass,
        entry.entry_id,
        conf.get(CONF_EBUSD_PREFIX, DEFAULT_EBUSD_PREFIX),
        conf.get(CONF_DECODER_PREFIX, DEFAULT_DECODER_PREFIX),
        int(conf.get(CONF_ZONES, DEFAULT_ZONES)),
    )
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = hub
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await hub.async_start()
    entry.async_on_unload(hub.async_stop)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def _async_reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return ok
