"""Fixtures."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_mqtt_message

from custom_components.nimbus_flex.const import DOMAIN

SNAPSHOT = json.loads((Path(__file__).parent / "fixtures" / "mqtt_snapshot.json").read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Load custom_components/ in every test."""
    return


@pytest.fixture
def snapshot() -> dict:
    return SNAPSHOT


def fire_snapshot(hass: HomeAssistant, data: dict) -> None:
    for topic, payload in data.items():
        async_fire_mqtt_message(
            hass, topic, payload if isinstance(payload, str) else json.dumps(payload), retain=True
        )


@pytest.fixture
async def setup_entry(hass: HomeAssistant, mqtt_mock):
    """A loaded config entry with one zone, before any message."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="ebusd",
        data={"ebusd_prefix": "ebusd", "decoder_prefix": "nimbus_bn", "zones": 1},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry
