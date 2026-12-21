"""Write controls (enabled in options)."""

from __future__ import annotations

from datetime import timedelta
import json
from unittest.mock import call, patch

import pytest

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_mqtt_message,
    async_fire_time_changed,
)

from custom_components.nimbus_flex.const import DOMAIN

from .conftest import fire_snapshot


@pytest.fixture
async def writes_entry(hass: HomeAssistant, mqtt_mock, snapshot):
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="ebusd",
        data={"ebusd_prefix": "ebusd", "decoder_prefix": "nimbus_bn", "zones": 1, "enable_writes": True},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    fire_snapshot(hass, snapshot)
    await hass.async_block_till_done()
    mqtt_mock.async_publish.reset_mock()
    with patch("custom_components.nimbus_flex.const.WRITE_GAP", 0):
        yield entry
    # cancels pending write confirmations
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


def _eid(hass: HomeAssistant, entry, platform: str, key: str) -> str:
    entity_id = er.async_get(hass).async_get_entity_id(platform, DOMAIN, f"{entry.entry_id}_{key}")
    assert entity_id, f"{platform} {key} not created"
    return entity_id


def _published(mqtt_mock) -> list[tuple[str, str]]:
    return [(c.args[0], c.args[1]) for c in mqtt_mock.async_publish.call_args_list]


async def test_no_controls_without_writes(hass: HomeAssistant, setup_entry, snapshot) -> None:
    fire_snapshot(hass, snapshot)
    await hass.async_block_till_done()
    reg = er.async_get(hass)
    assert reg.async_get_entity_id("number", DOMAIN, f"{setup_entry.entry_id}_set_buffer_comfort") is None


async def test_number_write(hass: HomeAssistant, writes_entry, mqtt_mock) -> None:
    eid = _eid(hass, writes_entry, "number", "set_buffer_eco")
    state = hass.states.get(eid)
    assert state.state == "34.0"
    # device reports max 36, tighter than the catalogue's 38
    assert state.attributes["max"] == 36.0

    # same value: nothing is written
    await hass.services.async_call("number", "set_value", {"entity_id": eid, "value": 34}, blocking=True)
    assert _published(mqtt_mock) == []

    await hass.services.async_call("number", "set_value", {"entity_id": eid, "value": 33}, blocking=True)
    assert _published(mqtt_mock) == [("ebusd/energymgr/buffer_eco_set/set", "33")]
    assert hass.states.get(eid).state == "33"

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call("number", "set_value", {"entity_id": eid, "value": 37}, blocking=True)


async def test_rate_limits(hass: HomeAssistant, writes_entry, mqtt_mock) -> None:
    eid = _eid(hass, writes_entry, "number", "set_dhw_comfort_temp")
    clock = [1000.0]
    with (
        patch("custom_components.nimbus_flex.hub.time.monotonic", side_effect=lambda: clock[0]),
        patch("custom_components.nimbus_flex.const.WRITE_CONFIRM_TIMEOUT", 10**6),
    ):
        await hass.services.async_call("number", "set_value", {"entity_id": eid, "value": 55}, blocking=True)
        with pytest.raises(HomeAssistantError, match="before writing"):
            await hass.services.async_call("number", "set_value", {"entity_id": eid, "value": 56}, blocking=True)
        for i in range(11):
            clock[0] += 60
            await hass.services.async_call(
                "number", "set_value", {"entity_id": eid, "value": 40 + i}, blocking=True
            )
        clock[0] += 60
        with pytest.raises(HomeAssistantError, match="12 times"):
            await hass.services.async_call("number", "set_value", {"entity_id": eid, "value": 60}, blocking=True)
        clock[0] += 3600
        await hass.services.async_call("number", "set_value", {"entity_id": eid, "value": 60}, blocking=True)
    assert len(_published(mqtt_mock)) == 13


async def test_select_switch_time(hass: HomeAssistant, writes_entry, mqtt_mock) -> None:
    sel = _eid(hass, writes_entry, "select", "set_dhw_comfort_function")
    assert hass.states.get(sel).state == "by_program"
    await hass.services.async_call("select", "select_option", {"entity_id": sel, "option": "always"}, blocking=True)

    z1 = _eid(hass, writes_entry, "select", "set_z1_mode")
    assert hass.states.get(z1).state == "heat"
    await hass.services.async_call("select", "select_option", {"entity_id": z1, "option": "auto"}, blocking=True)

    quiet = _eid(hass, writes_entry, "switch", "set_quiet_mode")
    assert hass.states.get(quiet).state == "on"
    await hass.services.async_call("switch", "turn_on", {"entity_id": quiet}, blocking=True)  # no-op
    await hass.services.async_call("switch", "turn_off", {"entity_id": quiet}, blocking=True)

    start = _eid(hass, writes_entry, "time", "set_quiet_start")
    assert hass.states.get(start).state == "22:00:00"
    await hass.services.async_call("time", "set_value", {"entity_id": start, "time": "21:40:00"}, blocking=True)

    cleanse = _eid(hass, writes_entry, "time", "set_thermal_cleanse_start")
    assert hass.states.get(cleanse).state == "14:00:00"

    assert _published(mqtt_mock) == [
        ("ebusd/energymgr/dhw_comfort_mode/set", "always_on"),
        ("ebusd/energymgr/z1_mode_set/set", "auto"),
        ("ebusd/energymgr/quiet_mode_set/set", "off"),
        ("ebusd/energymgr/quiet_start_set/set", "30;21"),
    ]


async def test_holiday(hass: HomeAssistant, writes_entry, mqtt_mock) -> None:
    until = _eid(hass, writes_entry, "datetime", "set_holiday_until")
    end = dt_util.now().replace(second=0, microsecond=0) + timedelta(days=3)
    await hass.services.async_call(
        "datetime", "set_value", {"entity_id": until, "datetime": end.isoformat()}, blocking=True
    )
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            "datetime", "set_value", {"entity_id": until, "datetime": dt_util.now().isoformat()}, blocking=True
        )
    button = _eid(hass, writes_entry, "button", "end_holiday")
    with patch("custom_components.nimbus_flex.hub.time.monotonic", return_value=10**6):
        await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)
    assert _published(mqtt_mock) == [
        ("ebusd/energymgr/holiday_set/set", f"away;{end.minute};{end.hour};{end.day};{end.month};{end.year % 100};0"),
        ("ebusd/energymgr/holiday_set/set", "home;0;0;0;0;0;0"),
    ]


async def test_write_confirmed(hass: HomeAssistant, writes_entry, mqtt_mock) -> None:
    """The energy manager reports the new value: no resend."""
    sw = _eid(hass, writes_entry, "switch", "set_dhw_boost")
    assert hass.states.get(sw).state == "off"
    await hass.services.async_call("switch", "turn_on", {"entity_id": sw}, blocking=True)
    # ebusd's echo on the write topic is not a confirmation and changes nothing
    async_fire_mqtt_message(hass, "ebusd/energymgr/dhw_boost_set", json.dumps({"value": {"value": "on"}}))
    # an older report before the energy manager applied it keeps the requested state shown
    async_fire_mqtt_message(hass, "ebusd/energymgr/dhw_boost_notify", json.dumps({"value": {"value": "off"}}))
    await hass.async_block_till_done()
    assert hass.states.get(sw).state == "on"
    async_fire_mqtt_message(hass, "ebusd/energymgr/dhw_boost_notify", json.dumps({"value": {"value": "on"}}))
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=120))
    await hass.async_block_till_done()
    assert _published(mqtt_mock) == [("ebusd/energymgr/dhw_boost_set/set", "on")]
    assert hass.states.get(sw).state == "on"


async def test_write_resent_once_then_reverted(hass: HomeAssistant, writes_entry, mqtt_mock) -> None:
    """ebusd lost arbitration (no report from the energy manager): resend once, then show the real value."""
    sw = _eid(hass, writes_entry, "switch", "set_dhw_boost")
    await hass.services.async_call("switch", "turn_on", {"entity_id": sw}, blocking=True)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=31))
    await hass.async_block_till_done()
    assert hass.states.get(sw).state == "on"
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=62))
    await hass.async_block_till_done()
    assert _published(mqtt_mock) == [("ebusd/energymgr/dhw_boost_set/set", "on")] * 2
    assert mqtt_mock.async_publish.call_args_list[0] == call(
        "ebusd/energymgr/dhw_boost_set/set", "on", 0, False
    )
    assert hass.states.get(sw).state == "off"


async def test_writes_spaced(hass: HomeAssistant, writes_entry, mqtt_mock) -> None:
    """Two writes right after each other are spaced by WRITE_GAP."""
    sleeps: list[float] = []

    async def fake_sleep(delay: float) -> None:
        sleeps.append(delay)

    with (
        patch("custom_components.nimbus_flex.const.WRITE_GAP", 1.5),
        patch("custom_components.nimbus_flex.hub.asyncio.sleep", side_effect=fake_sleep),
    ):
        a = _eid(hass, writes_entry, "number", "set_dhw_comfort_temp")
        b = _eid(hass, writes_entry, "number", "set_dhw_reduced_temp")
        await hass.services.async_call("number", "set_value", {"entity_id": a, "value": 55}, blocking=True)
        await hass.services.async_call("number", "set_value", {"entity_id": b, "value": 45}, blocking=True)
    assert len(sleeps) == 1 and 0 < sleeps[0] <= 1.5
    assert len(_published(mqtt_mock)) == 2


async def test_controls_unavailable_without_ebusd(hass: HomeAssistant, writes_entry) -> None:
    eid = _eid(hass, writes_entry, "number", "set_buffer_comfort")
    async_fire_mqtt_message(hass, "ebusd/global/running", "false")
    await hass.async_block_till_done()
    assert hass.states.get(eid).state == "unavailable"
    async_fire_mqtt_message(hass, "ebusd/global/running", json.dumps(True))
    await hass.async_block_till_done()
    assert hass.states.get(eid).state == "36.0"


async def test_gateway_wifi_read_back(hass: HomeAssistant, writes_entry, mqtt_mock) -> None:
    wifi = _eid(hass, writes_entry, "switch", "set_gateway_wifi")
    assert hass.states.get(wifi).state == "on"
    await hass.services.async_call("switch", "turn_off", {"entity_id": wifi}, blocking=True)
    assert _published(mqtt_mock) == [("ebusd/gateway/gateway_wifi/set", "off")]

    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=4))
    await hass.async_block_till_done()
    assert _published(mqtt_mock)[-1] == ("ebusd/gateway/gateway_wifi/get", "")

    async_fire_mqtt_message(hass, "ebusd/gateway/gateway_wifi", json.dumps({"onoff": {"value": "off"}}))
    await hass.async_block_till_done()
    assert hass.states.get(wifi).state == "off"
