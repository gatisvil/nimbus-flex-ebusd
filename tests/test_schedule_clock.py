"""Weekly programs (2051) and Sensys clock sync (2070)."""

from __future__ import annotations

from datetime import time, timedelta
import json
from unittest.mock import patch

import pytest

from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_mqtt_message,
    async_fire_time_changed,
)

from custom_components.nimbus_flex.clock import clock_payload
from custom_components.nimbus_flex.const import DOMAIN
from custom_components.nimbus_flex.schedule import bits_from_blocks, half_day_payload, plan

from .conftest import fire_snapshot

DHW_BITS = "0" * 26 + "1" * 14 + "0" * 8  # 13:00-20:00, as in the snapshot


def test_bits_and_payload() -> None:
    bits, rounded = bits_from_blocks([{"from": time(13, 0), "to": time(20, 0)}])
    assert bits == DHW_BITS and not rounded
    assert half_day_payload(5, 1, bits, "07") == "15;07;00 55 55 55 55 55 55 55 00 00 00 00"
    assert half_day_payload(5, 0, bits, "07") == "05;07;" + " ".join(["00"] * 12)
    # 24:00 comes back as 23:59:59.999999; 06:10 rounds to 06:00, 06:45 to 07:00
    bits, rounded = bits_from_blocks([{"from": "06:10:00", "to": "06:45:00"}, {"from": "22:00:00", "to": time(23, 59, 59)}])
    assert rounded
    assert bits == "0" * 12 + "11" + "0" * 30 + "1111"
    assert half_day_payload(0, 0, bits, "0f") == "00;0f;00 00 00 00 00 00 55 00 00 00 00 00"
    # odd half hour: low nibble = first half of the hour
    bits, _ = bits_from_blocks([{"from": "06:30:00", "to": "07:30:00"}])
    assert half_day_payload(1, 0, bits, "01") == "01;01;00 00 00 00 00 00 50 05 00 00 00 00"


def test_plan_only_differences() -> None:
    current = {str(d): DHW_BITS for d in range(7)}
    same = {d: [{"from": "13:00:00", "to": "20:00:00"}] for d in
            ("sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday")}
    assert plan("dhw", same, current).payloads == []
    changed = dict(same, monday=[{"from": "12:00:00", "to": "20:00:00"}])
    result = plan("dhw", changed, current)
    assert result.differs == ["Mon pm"]
    assert result.payloads == ["11;07;55 55 55 55 55 55 55 55 00 00 00 00"]
    many = dict(same, tuesday=[{"from": f"{h:02d}:00:00", "to": f"{h:02d}:30:00"} for h in range(1, 11, 2)])
    assert plan("dhw", many, current).too_many_blocks == ["Tue"]


def test_clock_payload() -> None:
    now = dt_util.parse_datetime("2026-12-18T03:00:00+02:00")
    assert clock_payload(now) == "0;3;18;12;5;26;1"
    # Sensys counts Sunday as 0
    assert clock_payload(dt_util.parse_datetime("2026-12-20T09:35:00+02:00")) == "35;9;20;12;0;26;1"


@pytest.fixture
async def entry(hass: HomeAssistant, mqtt_mock, snapshot):
    await hass.config.async_set_time_zone("Europe/Riga")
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
    with (
        patch("custom_components.nimbus_flex.const.WRITE_GAP", 0),
        patch("custom_components.nimbus_flex.const.SCHEDULE_GAP", 0),
    ):
        yield entry
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


def _published(mqtt_mock) -> list[tuple[str, str]]:
    return [(c.args[0], c.args[1]) for c in mqtt_mock.async_publish.call_args_list]


def _fake_schedule(hass: HomeAssistant, blocks: dict) -> None:
    hass.states.async_set("schedule.dhw", "off")

    async def get_schedule(call: ServiceCall):
        return {"schedule.dhw": blocks}

    hass.services.async_register("schedule", "get_schedule", get_schedule, supports_response=SupportsResponse.ONLY)


async def test_sync_schedule(hass: HomeAssistant, entry, mqtt_mock) -> None:
    days = ("sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday")
    blocks = {d: [{"from": time(13), "to": time(20)}] for d in days}
    blocks["saturday"] = [{"from": time(8), "to": time(20)}]
    _fake_schedule(hass, blocks)

    dry = await hass.services.async_call(
        DOMAIN, "sync_schedule", {"program": "dhw", "schedule_entity": "schedule.dhw", "dry_run": True},
        blocking=True, return_response=True,
    )
    assert dry["differs"] == ["Sat am", "Sat pm"] and dry["sent"] is False
    assert _published(mqtt_mock) == []

    res = await hass.services.async_call(
        DOMAIN, "sync_schedule", {"program": "dhw", "schedule_entity": "schedule.dhw"},
        blocking=True, return_response=True,
    )
    assert res["sent"] is True
    assert _published(mqtt_mock) == [
        ("ebusd/energymgr/dhw_schedule_set/set", "06;07;00 00 00 00 00 00 00 00 55 55 55 55"),
        ("ebusd/energymgr/dhw_schedule_set/set", "16;07;55 55 55 55 55 55 55 55 00 00 00 00"),
    ]


async def test_sync_schedule_refusals(hass: HomeAssistant, entry, mqtt_mock) -> None:
    days = ("sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday")
    blocks = {d: [{"from": f"{h:02d}:00:00", "to": f"{h:02d}:30:00"} for h in range(1, 11, 2)] for d in days}
    _fake_schedule(hass, blocks)
    with pytest.raises(ServiceValidationError, match="4 comfort blocks"):
        await hass.services.async_call(
            DOMAIN, "sync_schedule", {"program": "dhw", "schedule_entity": "schedule.dhw"},
            blocking=True, return_response=True,
        )
    # program not read from Sensys yet
    async_fire_mqtt_message(hass, "nimbus_bn/sched_0f", json.dumps({"nedela": {}}))
    await hass.async_block_till_done()
    with pytest.raises(HomeAssistantError, match="not known yet"):
        await hass.services.async_call(
            DOMAIN, "sync_schedule", {"program": "buffer", "schedule_entity": "schedule.dhw"},
            blocking=True, return_response=True,
        )
    assert _published(mqtt_mock) == []


def _clock(hass: HomeAssistant, offset: int, ts) -> None:
    async_fire_mqtt_message(
        hass, "nimbus_bn/clock",
        json.dumps({"v": offset, "ts": dt_util.as_local(ts).strftime("%Y-%m-%d %H:%M:%S")}),
    )


async def test_clock_sync_button(hass: HomeAssistant, entry, mqtt_mock, freezer) -> None:
    freezer.move_to("2026-12-18 13:20:40+00:00")
    button = er.async_get(hass).async_get_entity_id("button", DOMAIN, f"{entry.entry_id}_sync_clock")
    await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)
    assert _published(mqtt_mock) == []

    freezer.move_to("2026-12-18 13:21:00+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert _published(mqtt_mock) == [("ebusd/energymgr/clock_set/set", "21;15;18;12;5;26;1")]

    freezer.tick(timedelta(seconds=60))
    _clock(hass, 3, dt_util.utcnow())
    freezer.tick(timedelta(seconds=20))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    freezer.tick(timedelta(seconds=60))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert len(_published(mqtt_mock)) == 1
    hub = hass.data[DOMAIN][entry.entry_id]
    assert hub.clock.last_result == "ok"


async def test_clock_sync_retries(hass: HomeAssistant, entry, mqtt_mock, freezer) -> None:
    freezer.move_to("2026-12-18 00:59:20+00:00")  # 02:59:20 local; the daily sync is off
    hub = hass.data[DOMAIN][entry.entry_id]
    await hub.clock.async_request()
    for _ in range(20):
        freezer.tick(timedelta(seconds=20))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        # Sensys keeps its own time (Internet time on): offset stays large
        _clock(hass, 95, dt_util.utcnow())
        await hass.async_block_till_done()
    payloads = [p for t, p in _published(mqtt_mock)]
    assert payloads == ["0;3;18;12;5;26;1", "2;3;18;12;5;26;1", "4;3;18;12;5;26;1"]
    assert hub.clock.last_result == "not_confirmed"


async def test_daily_clock_sync(hass: HomeAssistant, mqtt_mock, snapshot, freezer) -> None:
    await hass.config.async_set_time_zone("Europe/Riga")
    freezer.move_to("2026-12-18 00:59:00+00:00")
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="ebusd",
        data={"ebusd_prefix": "ebusd", "decoder_prefix": "nimbus_bn", "zones": 1,
              "enable_writes": True, "clock_sync": True},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    mqtt_mock.async_publish.reset_mock()
    # no offset known yet: nothing is sent
    for _ in range(4):
        freezer.tick(timedelta(seconds=20))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    assert _published(mqtt_mock) == []

    # offset under two minutes: left alone
    freezer.move_to("2026-12-19 00:40:00+00:00")
    _clock(hass, 110, dt_util.utcnow())
    await hass.async_block_till_done()
    freezer.move_to("2026-12-19 00:59:00+00:00")
    for _ in range(4):
        freezer.tick(timedelta(seconds=20))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    assert _published(mqtt_mock) == []

    # two minutes or more: synced at 03:00
    freezer.move_to("2026-12-20 00:40:00+00:00")
    _clock(hass, -121, dt_util.utcnow())
    await hass.async_block_till_done()
    freezer.move_to("2026-12-20 00:59:00+00:00")
    for _ in range(4):
        freezer.tick(timedelta(seconds=20))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    assert _published(mqtt_mock) == [("ebusd/energymgr/clock_set/set", "0;3;20;12;0;26;1")]
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
