"""Config and options flow."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.nimbus_flex.const import DOMAIN


async def test_user_flow(hass: HomeAssistant, mqtt_mock) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"ebusd_prefix": "/ebusd/", "decoder_prefix": "nimbus_bn", "zones": 2}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {
        "ebusd_prefix": "ebusd",
        "decoder_prefix": "nimbus_bn",
        "zones": 2,
        "enable_writes": False,
        "clock_sync": False,
    }
    assert result["result"].unique_id == "ebusd"


async def test_invalid_prefix(hass: HomeAssistant, mqtt_mock) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"ebusd_prefix": "ebusd/#", "decoder_prefix": "nimbus_bn", "zones": 1}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"ebusd_prefix": "invalid_prefix"}


async def test_duplicate_aborts(hass: HomeAssistant, mqtt_mock) -> None:
    MockConfigEntry(domain=DOMAIN, unique_id="ebusd", data={}).add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"ebusd_prefix": "ebusd", "decoder_prefix": "nimbus_bn", "zones": 1}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_options_flow(hass: HomeAssistant, setup_entry) -> None:
    result = await hass.config_entries.options.async_init(setup_entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"ebusd_prefix": "ebusd", "decoder_prefix": "bn", "zones": 3}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert setup_entry.options["zones"] == 3
    assert setup_entry.options["decoder_prefix"] == "bn"
