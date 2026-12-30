"""Entities created from a real MQTT snapshot (VM 105, 18.12.2026)."""

from __future__ import annotations

import json

from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import async_fire_mqtt_message, async_fire_time_changed

from custom_components.nimbus_flex.const import DOMAIN

from .conftest import fire_snapshot


def _state(hass: HomeAssistant, entry, key: str, platform: str = "sensor"):
    reg = er.async_get(hass)
    entity_id = reg.async_get_entity_id(platform, DOMAIN, f"{entry.entry_id}_{key}")
    assert entity_id, f"{platform} {key} not created"
    return hass.states.get(entity_id)


async def test_no_entities_before_messages(hass: HomeAssistant, setup_entry) -> None:
    assert not er.async_entries_for_config_entry(er.async_get(hass), setup_entry.entry_id)


async def test_snapshot_values(hass: HomeAssistant, setup_entry, snapshot) -> None:
    fire_snapshot(hass, snapshot)
    await hass.async_block_till_done()
    s = lambda key, p="sensor": _state(hass, setup_entry, key, p)  # noqa: E731

    flow = s("flow_temp")
    assert flow.state == "46.7"
    assert flow.attributes["unit_of_measurement"] == "°C"
    assert flow.attributes["device_class"] == "temperature"
    assert s("flow_rate").state == "30.6"
    assert s("electric_power").state == "1917"
    assert s("hp_mode").state == "heating"
    assert s("em_state").state == "buffer_heating_dhw"
    assert s("ch_electric_energy").state == "14754.214"
    assert s("ch_electric_energy").attributes["state_class"] == "total_increasing"
    heater = s("backup_heater_energy_heating")
    assert heater.state == "2965.203"
    assert heater.attributes["device_class"] == "energy"
    assert heater.attributes["unit_of_measurement"] == "kWh"
    assert heater.attributes["state_class"] == "total_increasing"
    assert s("backup_heater_energy_dhw").state == "1684.85"
    assert s("outdoor_temp").state == "4.8"
    assert s("buffer_status").state == "charged"
    assert s("buffer_setpoint_level").state == "comfort"
    assert s("buffer_comfort_setpoint").attributes["max"] == 70.0
    assert s("dhw_program_level").state == "eco"
    assert s("dhw_comfort_function").state == "by_program"
    assert s("quiet_start").state == "22:00"
    assert s("quiet_end").state == "06:15"
    assert s("em_last_error").state == "924"
    assert s("hp_last_error").state == "931"
    assert s("hp_last_error").attributes["time"] == "2026-12-08 05:56"
    assert s("em_firmware").state == "22.7.14"
    assert s("active_error").state == "none"
    assert s("active_error").attributes["last_code"] == "931"
    assert s("thermal_cleanse_start").state == "14:00"
    assert s("z1_mode").state == "heat"
    assert s("z1_comfort_temp").state == "17.0"
    assert s("z1_curve_slope").state == "0.6"
    assert s("z1_heat_request", "binary_sensor").state == "on"
    assert s("backup_heater1", "binary_sensor").state == "off"
    assert s("hp_main_pump", "binary_sensor").state == "on"
    assert s("flow_switch", "binary_sensor").state == "on"
    assert s("holiday", "binary_sensor").state == "off"
    assert s("quiet_mode_enabled", "binary_sensor").state == "on"
    assert s("quiet_mode_active", "binary_sensor").state == "off"

    reg = er.async_get(hass)
    # zones above the configured count are never created
    assert reg.async_get_entity_id("sensor", DOMAIN, f"{setup_entry.entry_id}_z2_mode") is None
    # unconfirmed values are created disabled
    probe = reg.async_get_entity_id("sensor", DOMAIN, f"{setup_entry.entry_id}_probe_6213")
    assert reg.async_get(probe).disabled_by is er.RegistryEntryDisabler.INTEGRATION


async def test_updates_and_unknown_values(hass: HomeAssistant, setup_entry, snapshot) -> None:
    fire_snapshot(hass, snapshot)
    await hass.async_block_till_done()

    async_fire_mqtt_message(hass, "ebusd/heatpump/hp_water", json.dumps({"flow_temp": {"value": 50.1}}))
    async_fire_mqtt_message(hass, "nimbus_bn/hp_state", json.dumps({"c94b_dec": 99}))
    async_fire_mqtt_message(hass, "nimbus_bn/quiet", json.dumps({"lo": 3}))
    async_fire_mqtt_message(hass, "nimbus_bn/2071", json.dumps({"raw": "03001e0c1a1a00", "beigas": "x"}))
    await hass.async_block_till_done()

    assert _state(hass, setup_entry, "flow_temp").state == "50.1"
    # a value outside the known list becomes unknown instead of an error
    assert _state(hass, setup_entry, "em_state").state == STATE_UNKNOWN
    assert _state(hass, setup_entry, "quiet_mode_active", "binary_sensor").state == "on"
    holiday = _state(hass, setup_entry, "holiday", "binary_sensor")
    assert holiday.state == "on"
    assert holiday.attributes["until"] == "x"


async def test_sensys_humidity(hass: HomeAssistant, setup_entry) -> None:
    async_fire_mqtt_message(hass, "nimbus_bn/c9c1", json.dumps({"v": 40, "raw": 40, "src": "13", "pb": "2010"}))
    await hass.async_block_till_done()
    humidity = _state(hass, setup_entry, "sensys_humidity")
    assert humidity.state == "40"
    assert humidity.attributes["device_class"] == "humidity"
    assert humidity.attributes["unit_of_measurement"] == "%"
    assert humidity.attributes["state_class"] == "measurement"


async def test_backup_heater_stages(hass: HomeAssistant, setup_entry) -> None:
    for raw, expected in ((15, "stages_1_2"), (11, "stage_1"), (10, "off"), (42, "unknown")):
        async_fire_mqtt_message(hass, "nimbus_bn/hp_state", json.dumps({"c94b_dec": 4, "v_4bfd": raw}))
        await hass.async_block_till_done()
        stages = _state(hass, setup_entry, "backup_heater_stages")
        assert stages.state == expected, raw
        assert stages.attributes["raw_value"] == raw
    assert stages.attributes["device_class"] == "enum"


async def test_thermal_cleanse_max_duration(hass: HomeAssistant, setup_entry) -> None:
    async_fire_mqtt_message(hass, "nimbus_bn/ca2a", json.dumps({"v": 6, "raw": 6, "src": "13", "pb": "2020"}))
    await hass.async_block_till_done()
    duration = _state(hass, setup_entry, "thermal_cleanse_max_duration")
    assert duration.state == "6"
    assert duration.attributes["unit_of_measurement"] == "h"


async def test_second_source_does_not_blank(hass: HomeAssistant, setup_entry) -> None:
    async_fire_mqtt_message(hass, "ebusd/energymgr/dhw_tank_temp", json.dumps({"temp": {"value": 44.7}}))
    async_fire_mqtt_message(hass, "ebusd/energymgr/dhw_store_temp", json.dumps({"0": {"name": "", "value": None}}))
    await hass.async_block_till_done()
    assert _state(hass, setup_entry, "dhw_tank_temp").state == "44.7"


async def test_availability(hass: HomeAssistant, setup_entry, snapshot) -> None:
    fire_snapshot(hass, snapshot)
    await hass.async_block_till_done()

    async_fire_mqtt_message(hass, "nimbus_bn/status", "offline")
    await hass.async_block_till_done()
    assert _state(hass, setup_entry, "em_state").state == STATE_UNAVAILABLE
    assert _state(hass, setup_entry, "flow_temp").state == "46.7"

    async_fire_mqtt_message(hass, "ebusd/global/running", "false")
    await hass.async_block_till_done()
    assert _state(hass, setup_entry, "flow_temp").state == STATE_UNAVAILABLE

    async_fire_mqtt_message(hass, "nimbus_bn/status", "online")
    async_fire_mqtt_message(hass, "ebusd/global/running", "true")
    await hass.async_block_till_done()
    assert _state(hass, setup_entry, "em_state").state == "buffer_heating_dhw"


async def test_unload(hass: HomeAssistant, setup_entry, snapshot) -> None:
    fire_snapshot(hass, snapshot)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_unload(setup_entry.entry_id)
    await hass.async_block_till_done()
    assert DOMAIN not in hass.data or setup_entry.entry_id not in hass.data[DOMAIN]


async def test_added_reads(hass: HomeAssistant, setup_entry, snapshot, freezer) -> None:
    """Values added after the first live comparison (schedules, inputs, settings)."""
    # Friday 15:10 local time
    freezer.move_to("2026-12-18 13:10:00+00:00")
    await hass.config.async_set_time_zone("Europe/Riga")
    fire_snapshot(hass, snapshot)
    await hass.async_block_till_done()
    s = lambda key, p="sensor": _state(hass, setup_entry, key, p)  # noqa: E731

    assert s("buffer_schedule_now").state == "comfort"
    assert s("buffer_schedule_now").attributes["today_comfort"] == "06:00-22:00"
    assert s("dhw_schedule_now").state == "comfort"
    assert s("z1_schedule_now").state == "comfort"
    assert s("em_current_error").state == "none"
    assert s("heating_mode").state == "eco"
    assert s("buffer_charge_mode").state == "partial"
    assert s("thermal_cleanse_interval").state == "481.0"
    assert s("buffer_activation", "binary_sensor").state == "on"
    assert s("cooling_function", "binary_sensor").state == "off"
    assert s("input_ta1", "binary_sensor").state == "on"

    # the schedule level follows the clock without a new message (DHW comfort ends 20:00)
    freezer.move_to("2026-12-18 18:00:01+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert s("dhw_schedule_now").state == "eco"
    assert s("buffer_schedule_now").state == "comfort"

    reg = er.async_get(hass)
    for key, platform in (("inst_unit_indoor_unit_type", "sensor"), ("em_error_history_1", "sensor"),
                          ("input_aux2", "binary_sensor")):
        entry = reg.async_get(reg.async_get_entity_id(platform, DOMAIN, f"{setup_entry.entry_id}_{key}"))
        assert entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION


async def test_ebusd_status_values(hass: HomeAssistant, setup_entry, snapshot) -> None:
    fire_snapshot(hass, snapshot)
    await hass.async_block_till_done()
    assert _state(hass, setup_entry, "ebus_signal", "binary_sensor").state == "on"
    assert _state(hass, setup_entry, "ebusd_uptime").state == "1691709"
    assert _state(hass, setup_entry, "cooling_op_hours").state == "0"

    async_fire_mqtt_message(hass, "ebusd/global/signal", "false")
    async_fire_mqtt_message(hass, "ebusd/global/uptime", "1691769")
    await hass.async_block_till_done()
    assert _state(hass, setup_entry, "ebus_signal", "binary_sensor").state == "off"
    assert _state(hass, setup_entry, "ebusd_uptime").state == "1691769"


async def test_bus_reinit(hass: HomeAssistant, setup_entry) -> None:
    """Decoder bus_reinit topic: counter with last event attributes, and an 'in progress' flag."""
    msg = {"v": 3, "active": True, "start": "2026-12-27 22:50:29", "end": None, "steps": 12, "complete": False}
    async_fire_mqtt_message(hass, "nimbus_bn/bus_reinit", json.dumps(msg))
    await hass.async_block_till_done()
    count = _state(hass, setup_entry, "bus_reinit_count")
    assert count.state == "3"
    assert count.attributes["state_class"] == "total_increasing"
    assert count.attributes["last_start"] == "2026-12-27 22:50:29"
    assert _state(hass, setup_entry, "bus_reinit_active", "binary_sensor").state == "on"

    msg.update({"active": False, "end": "2026-12-27 22:50:57", "steps": 160, "complete": True})
    async_fire_mqtt_message(hass, "nimbus_bn/bus_reinit", json.dumps(msg))
    await hass.async_block_till_done()
    assert _state(hass, setup_entry, "bus_reinit_active", "binary_sensor").state == "off"
    assert _state(hass, setup_entry, "bus_reinit_count").attributes["steps"] == 160
