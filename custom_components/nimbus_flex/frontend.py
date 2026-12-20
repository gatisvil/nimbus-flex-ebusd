"""Serve the bundled Lovelace schedule card and load it on every dashboard."""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.core import HomeAssistant

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

CARD_FILE = "nimbus-flex-schedule-card.js"
URL_BASE = f"/{DOMAIN}_static"
_REGISTERED = f"{DOMAIN}_frontend"


async def async_register_card(hass: HomeAssistant, version: str) -> None:
    """Register the card once per Home Assistant run (it survives entry reloads)."""
    if hass.data.get(_REGISTERED) or hass.http is None:
        return
    from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL, add_extra_js_url
    from homeassistant.components.http import StaticPathConfig

    if DATA_EXTRA_MODULE_URL not in hass.data:  # frontend not loaded (tests, headless)
        return
    path = Path(__file__).parent / "www" / CARD_FILE
    await hass.http.async_register_static_paths([StaticPathConfig(URL_BASE, str(path.parent), True)])
    # the version busts the browser cache after an update
    add_extra_js_url(hass, f"{URL_BASE}/{CARD_FILE}?v={version}")
    hass.data[_REGISTERED] = True
    _LOGGER.debug("Schedule card registered at %s/%s", URL_BASE, CARD_FILE)
