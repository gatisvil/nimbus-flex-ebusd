"""Diagnostics: last payload per topic and the entities created."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    hub = hass.data[DOMAIN][entry.entry_id]
    return {
        "config": {**entry.data, **entry.options},
        "available": hub.available,
        "entities": sorted(hub.entities),
        "payloads": hub.last_payloads,
    }
