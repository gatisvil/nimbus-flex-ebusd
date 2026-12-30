"""Entity catalogue for the Nimbus Flex integration.

Plain data, no Home Assistant imports, so that tools/gen_strings.py can load it
without Home Assistant installed.

Each entry maps one or more MQTT sources to one Home Assistant entity:

* ``("e", "<circuit>/<message>", "<field>")`` reads ``<ebusd prefix>/<circuit>/<message>``
  as published by ebusd with ``--mqttjson`` and takes ``payload[field]["value"]``.
  Unnamed ebusd fields are published as ``"0"``.
* ``("b", "<subtopic>", "<key>")`` reads ``<decoder prefix>/<subtopic>`` as published by
  ``decoder/bn.py`` and takes ``payload[key]``. Use ``raw`` for enums so the
  integration does not depend on the language overlay of the decoder.

An entity is created only when one of its topics is received, so messages that
a given ebusd setup does not have never show up as unavailable entities.
The newest value from any source wins.
"""

from __future__ import annotations

from dataclasses import dataclass, field

HEAT_PUMP = "heat_pump"
ENERGY_MANAGER = "energy_manager"
GATEWAY = "gateway"

DEVICES: dict[str, dict[str, str]] = {
    HEAT_PUMP: {"name": "Nimbus heat pump", "model": "Nimbus Flex outdoor unit (TDM)"},
    ENERGY_MANAGER: {"name": "Nimbus energy manager", "model": "Nimbus Flex energy manager / Sensys"},
    GATEWAY: {"name": "Nimbus gateway", "model": "Ariston Light Gateway"},
}

# Kinds of value handling (see entity.py)
VALUE = "value"  # plain value, optional scale and enum mapping
HHMM = "hhmm"  # {hour, minute} fields -> "HH:MM"
VERSION = "version"  # {major, minor, build} -> "major.minor.build"
ERROR_HIST = "error_hist"  # ebusd error history entry -> code, timestamp in attributes
HP_STATE = "hp_state"  # decoder hp_state, c94b_dec -> enum
ACTIVE_ERRORS = "active_errors"  # decoder casted_error -> codes of active errors
HOLIDAY = "holiday"  # decoder 2071 raw hex, first byte 0 = home, 3 = away
QUIET_ACTIVE = "quiet_active"  # decoder quiet, lo bit 0x02
SCHEDULE = "schedule"  # decoder sched_xx week bits -> level now (re-evaluated every half hour)

ON_OFF = frozenset({"on", "1", "yes", "true"})

# Sensys 1.16.0 "Energy Manager status" (c94b), official list 0..24
EM_STATES = (
    "standby", "antifreeze", "heating", "heating_temp_reached", "dhw", "thermal_cleanse",
    "air_purge", "chimney", "floor_drying", "no_heat_generation", "manual", "error",
    "initialization", "off", "cooling", "dhw_antifreeze", "pv", "dehumidification",
    "pump_down", "defrost", "buffer_heating_dhw", "buffer_cooling_dhw", "buffer_heating",
    "buffer_cooling", "automatic_calibration",
)

HP_MODES = (
    "off", "stand_by", "cooling", "heating", "heating_boost", "cooling_boost", "heating_rating",
    "cooling_rating", "freeze_protection", "defrost", "overtemp_protection", "timeguard",
    "system_fail", "hard_system_fail", "pump_down", "soft_fail", "rating_only_fan",
    "defrost_17", "cascade_heating", "cascade_cooling",
)

BUFFER_STATES = (
    "absent", "disabled", "off", "charged", "charge_request", "antifreeze", "high_probe_error",
    "overtemperature", "electric_charge_request", "pv_charge_request",
)


@dataclass(frozen=True)
class Item:
    """One Home Assistant entity."""

    key: str
    name: str
    sources: tuple[tuple[str, str, str], ...]
    platform: str = "sensor"
    device: str = ENERGY_MANAGER
    kind: str = VALUE
    device_class: str | None = None
    unit: str | None = None
    state_class: str | None = None
    precision: int | None = None
    diagnostic: bool = False
    enabled: bool = True
    # enum: raw value (as str) -> option; options are translated in strings.json
    enum: dict[str, str] | None = None
    # binary_sensor: values that mean "on" (compared as lower-case strings)
    on_values: frozenset[str] = ON_OFF
    invalid: tuple[float, ...] = ()
    zone: int | None = None
    icon: str | None = None
    # extra payload fields copied to state attributes: (field, attribute name)
    attrs: tuple[tuple[str, str], ...] = field(default_factory=tuple)
    # state to show when the source reports no value (null), instead of unknown
    null_as: str | None = None

    @property
    def options(self) -> list[str] | None:
        """Enum options in a stable order."""
        if self.kind == HP_STATE:
            return list(EM_STATES)
        if not self.enum:
            return None
        seen: list[str] = []
        for opt in self.enum.values():
            if opt not in seen:
                seen.append(opt)
        return seen


def _ident(values: tuple[str, ...]) -> dict[str, str]:
    return {v: v for v in values}


def _idx(values: tuple[str, ...]) -> dict[str, str]:
    return {str(i): v for i, v in enumerate(values)}


T = "temperature"
MEAS = "measurement"
TOTAL_INC = "total_increasing"
C = "°C"
MINMAX = (("min", "min"), ("max", "max"))

ITEMS: list[Item] = [
    # ---------------------------------------------------------------- heat pump
    Item("flow_temp", "Flow temperature", (("e", "heatpump/hp_water", "flow_temp"),),
         device=HEAT_PUMP, device_class=T, unit=C, state_class=MEAS, precision=1),
    Item("return_temp", "Return temperature", (("e", "heatpump/hp_water", "return_temp"),),
         device=HEAT_PUMP, device_class=T, unit=C, state_class=MEAS, precision=1),
    Item("flow_rate", "Water flow rate", (("e", "heatpump/hp_water", "flow_rate"),),
         device=HEAT_PUMP, device_class="volume_flow_rate", unit="L/min", state_class=MEAS, precision=1),
    Item("electric_power", "Electric power", (("e", "heatpump/hp_power", "power"),),
         device=HEAT_PUMP, device_class="power", unit="W", state_class=MEAS, precision=0),
    Item("compressor_frequency", "Compressor frequency", (("e", "heatpump/hp_compressor", "compressor_freq"),),
         device=HEAT_PUMP, device_class="frequency", unit="Hz", state_class=MEAS, precision=0),
    Item("hp_mode", "Heat pump mode",
         (("e", "heatpump/hp_status_poll", "hp_mode"), ("e", "heatpump/hp_compressor", "hp_mode")),
         device=HEAT_PUMP, device_class="enum", enum=_ident(HP_MODES), icon="mdi:heat-pump-outline"),
    Item("discharge_temp", "Compressor discharge temperature", (("e", "heatpump/hp_compressor", "discharge_temp"),),
         device=HEAT_PUMP, device_class=T, unit=C, state_class=MEAS, precision=1),
    Item("evaporator_temp", "Evaporator temperature", (("e", "heatpump/hp_refrigerant", "evaporator_temp"),),
         device=HEAT_PUMP, device_class=T, unit=C, state_class=MEAS, precision=1),
    Item("condenser_out_temp", "Condenser outlet temperature", (("e", "heatpump/hp_refrigerant", "condenser_out_temp"),),
         device=HEAT_PUMP, device_class=T, unit=C, state_class=MEAS, precision=1),
    Item("suction_temp", "Suction temperature", (("e", "heatpump/hp_refrigerant", "suction_temp"),),
         device=HEAT_PUMP, device_class=T, unit=C, state_class=MEAS, precision=1),
    Item("target_evaporation_temp", "Target evaporation temperature", (("e", "heatpump/hp_teo_error", "teo_temp"),),
         device=HEAT_PUMP, device_class=T, unit=C, state_class=MEAS, precision=1, diagnostic=True),
    Item("evaporator_pressure", "Evaporator pressure", (("e", "heatpump/refrigerant_pressures", "evaporator"),),
         device=HEAT_PUMP, device_class="pressure", unit="bar", state_class=MEAS, precision=1, diagnostic=True),
    Item("condenser_pressure", "Condenser pressure", (("e", "heatpump/refrigerant_pressures", "condenser"),),
         device=HEAT_PUMP, device_class="pressure", unit="bar", state_class=MEAS, precision=1, diagnostic=True),
    Item("expansion_valve", "Expansion valve position", (("e", "heatpump/hp_power", "exp_valve"),),
         device=HEAT_PUMP, unit="steps", state_class=MEAS, diagnostic=True, icon="mdi:valve"),
    Item("fan1_speed", "Fan 1 speed", (("e", "heatpump/fan_speeds", "fan1"),),
         device=HEAT_PUMP, unit="rpm", state_class=MEAS, icon="mdi:fan"),
    Item("fan2_speed", "Fan 2 speed", (("e", "heatpump/fan_speeds", "fan2"),),
         device=HEAT_PUMP, unit="rpm", state_class=MEAS, icon="mdi:fan", enabled=False),
    Item("compressor_starts", "Compressor starts", (("e", "heatpump/hp_starts", "starts"),),
         device=HEAT_PUMP, state_class=TOTAL_INC, icon="mdi:counter", diagnostic=True),
    Item("run_hours", "Operating hours", (("e", "heatpump/hp_run_hours", "hours"),),
         device=HEAT_PUMP, device_class="duration", unit="h", state_class=TOTAL_INC, diagnostic=True),
    Item("defrost_hours", "Defrost hours", (("e", "heatpump/hp_defrost_hours", "hours"),),
         device=HEAT_PUMP, device_class="duration", unit="h", state_class=TOTAL_INC, diagnostic=True),
    Item("hp_last_error", "Last error (history)", (("e", "heatpump/error_hist_0", ""),),
         device=HEAT_PUMP, kind=ERROR_HIST, diagnostic=True, icon="mdi:alert-circle-outline"),
    # Sensys 13.9.1 sub-code of error 931; keeps the last value after the error clears
    Item("inverter_error", "Last inverter error code", (("e", "heatpump/hp_teo_error", "last_error_raw"),),
         device=HEAT_PUMP, diagnostic=True, icon="mdi:alert-circle-outline"),
    Item("hp_firmware", "Firmware version", (("e", "heatpump/sw_version", ""),),
         device=HEAT_PUMP, kind=VERSION, diagnostic=True, icon="mdi:chip"),
    Item("inverter_nominal_power", "Inverter nominal power", (("e", "heatpump/heatpump_inverter_nominal_power", "0"),),
         device=HEAT_PUMP, device_class="power", unit="kW", diagnostic=True, enabled=False),
    Item("hp_main_pump", "Main pump", (("e", "heatpump/heatpump_main_pump", "onoff"),),
         platform="binary_sensor", device=HEAT_PUMP, device_class="running", icon="mdi:pump"),
    Item("hp_ext_pump", "External pump", (("e", "heatpump/heatpump_ext_pump", "onoff"),),
         platform="binary_sensor", device=HEAT_PUMP, device_class="running", icon="mdi:pump"),
    Item("flow_switch", "Flow switch", (("e", "heatpump/heatpump_flow_switch", "0"),),
         platform="binary_sensor", device=HEAT_PUMP, on_values=frozenset({"closed", "on"}),
         diagnostic=True, icon="mdi:water-check"),
    Item("three_way_valve", "3-way valve", (("e", "heatpump/heatpump_3way_valve_dhw_heat", "0"),),
         device=HEAT_PUMP, device_class="enum", enum={"dhw": "dhw", "heat": "heat"}, icon="mdi:valve"),
    Item("shutoff_protection", "Shut-off protection", (("e", "heatpump/heatpump_shutoff_protection", "onoff"),),
         platform="binary_sensor", device=HEAT_PUMP, device_class="problem", diagnostic=True),
    Item("hp_anode", "Anode fault", (("e", "heatpump/heatpump_anode", "onoff"),),
         platform="binary_sensor", device=HEAT_PUMP, device_class="problem", diagnostic=True, enabled=False),

    # ------------------------------------------------------- energy manager: temperatures
    Item("outdoor_temp", "Outdoor temperature", (("e", "energymgr/ext_temp", "0"),),
         device_class=T, unit=C, state_class=MEAS, precision=1),
    Item("system_flow_temp", "System flow temperature", (("e", "energymgr/system_flow_temp", "temp"),),
         device_class=T, unit=C, state_class=MEAS, precision=1),
    Item("flow_setpoint", "Flow setpoint", (("e", "energymgr/hybrid_LWT_setpoint", "0"),),
         device_class=T, unit=C, state_class=MEAS, precision=1),
    Item("dhw_tank_temp", "DHW tank temperature",
         (("e", "energymgr/dhw_tank_temp", "temp"), ("e", "energymgr/dhw_store_temp", "0")),
         device_class=T, unit=C, state_class=MEAS, precision=1),
    Item("buffer_upper_temp", "Buffer upper temperature", (("e", "energymgr/buffer_upper_temp", "temp"),),
         device_class=T, unit=C, state_class=MEAS, precision=1),
    Item("buffer_lower_temp", "Buffer lower temperature", (("e", "energymgr/buffer_lower_temp", "temp"),),
         device_class=T, unit=C, state_class=MEAS, precision=1),
    Item("ch_pressure", "Heating circuit pressure", (("e", "energymgr/ch_pressure", "pressure"),),
         device_class="pressure", unit="bar", state_class=MEAS, precision=1),
    # Relative humidity measured by the Sensys room unit: the energy manager broadcast c9c1 (zone 1), published by
    # the decoder when decoder/catalog.json has c9c1. Reads a few points below other room sensors.
    Item("sensys_humidity", "Sensys relative humidity", (("b", "c9c1", "v"),),
         device_class="humidity", unit="%", state_class=MEAS, precision=0),

    # ------------------------------------------------------- energy manager: energy and hours
    Item("ch_electric_energy", "Heating electric energy", (("e", "energymgr/ch_electric_energy", "energy"),),
         device_class="energy", unit="kWh", state_class=TOTAL_INC, precision=1),
    Item("dhw_electric_energy", "DHW electric energy", (("e", "energymgr/dhw_electric_energy", "energy"),),
         device_class="energy", unit="kWh", state_class=TOTAL_INC, precision=1),
    Item("cooling_electric_energy", "Cooling electric energy", (("e", "energymgr/cooling_electric_energy", "energy"),),
         device_class="energy", unit="kWh", state_class=TOTAL_INC, precision=1, enabled=False),
    # The energy manager's own counters of the electric backup heater (4ada+4bda, 4cda+4dda, kWh = raw / 360).
    # Not part of the electric energy counters above (outdoor unit only). The DHW one also counts boost and
    # thermal cleanse. ebusd gets a new value when Sensys reads them, about every 2 h.
    Item("backup_heater_energy_heating", "Backup heater energy, heating",
         (("e", "energymgr/counter_4ada", "value"),),
         device_class="energy", unit="kWh", state_class=TOTAL_INC, precision=1, icon="mdi:radiator"),
    Item("backup_heater_energy_dhw", "Backup heater energy, DHW",
         (("e", "energymgr/counter_4cda", "value"),),
         device_class="energy", unit="kWh", state_class=TOTAL_INC, precision=1, icon="mdi:water-boiler"),
    Item("heating_hours", "Heating hours", (("e", "energymgr/hp_mode_hours", "heating"),),
         device_class="duration", unit="h", state_class=TOTAL_INC, diagnostic=True),
    Item("dhw_hours", "DHW hours", (("e", "energymgr/hp_mode_hours", "dhw"),),
         device_class="duration", unit="h", state_class=TOTAL_INC, diagnostic=True),
    Item("cooling_hours", "Cooling hours", (("e", "energymgr/hp_mode_hours", "cooling"),),
         device_class="duration", unit="h", state_class=TOTAL_INC, diagnostic=True, enabled=False),
    Item("dhw_buffer_hours", "DHW and buffer hours", (("e", "energymgr/heatpump_dhw_buffer_op_hours", "0"),),
         device_class="duration", unit="h", state_class=TOTAL_INC, diagnostic=True),
    Item("hp_only_hours", "Heat pump only hours", (("e", "energymgr/heatpump_only_op_hours", "0"),),
         device_class="duration", unit="h", state_class=TOTAL_INC, diagnostic=True),
    Item("buffer_charge_hours", "Buffer charge hours", (("e", "energymgr/buffer_charge_hours", "heating"),),
         device_class="duration", unit="h", state_class=TOTAL_INC, diagnostic=True),
    Item("backup_heater1_hours", "Backup heater 1 hours", (("e", "energymgr/heater_hours", "heater1"),),
         device_class="duration", unit="h", state_class=TOTAL_INC, diagnostic=True),
    Item("backup_heater2_hours", "Backup heater 2 hours", (("e", "energymgr/heater_hours", "heater2"),),
         device_class="duration", unit="h", state_class=TOTAL_INC, diagnostic=True),

    # ------------------------------------------------------- energy manager: state
    Item("em_state", "Energy manager state", (("b", "hp_state", "c94b_dec"),),
         kind=HP_STATE, device_class="enum", icon="mdi:state-machine"),
    Item("backup_heater1", "Backup heater 1",
         (("e", "energymgr/heater1_status", "status"), ("e", "energymgr/sensys_outputs", "backup_heater1_onoff")),
         platform="binary_sensor", device_class="heat", icon="mdi:radiator"),
    # 4bfd, read by Sensys every ~10 s together with c94b: bit field of the running backup heater
    # stages, bit 0 = stage 1, bit 2 = stage 2 (10 = off, 11 = stage 1, 15 = both on a Nimbus Flex 80 S)
    Item("backup_heater_stages", "Backup heater stages running", (("b", "hp_state", "v_4bfd"),),
         device_class="enum", enum={"10": "off", "11": "stage_1", "14": "stage_2", "15": "stages_1_2"},
         icon="mdi:radiator", attrs=(("v_4bfd", "raw_value"),)),
    Item("tank_heater", "DHW tank heater", (("e", "energymgr/sensys_outputs", "tank_heater_onoff"),),
         platform="binary_sensor", device_class="heat", icon="mdi:water-boiler"),
    Item("main_pump", "Primary pump", (("e", "energymgr/sensys_hydraulics", "main_pump_onoff"),),
         platform="binary_sensor", device_class="running", icon="mdi:pump"),
    Item("pump2", "Secondary pump", (("e", "energymgr/sensys_hydraulics", "pump2_onoff"),),
         platform="binary_sensor", device_class="running", icon="mdi:pump"),
    Item("dhw_valve", "DHW diverter valve", (("e", "energymgr/sensys_hydraulics", "dhw_valve"),),
         device_class="enum", enum={"dhw": "dhw", "heat": "heat"}, icon="mdi:valve"),
    Item("cool_valve", "Cooling diverter valve", (("e", "energymgr/sensys_hydraulics", "cool_valve"),),
         device_class="enum", enum={"heat": "heat", "cool": "cool"}, icon="mdi:valve", diagnostic=True),
    Item("heating_active", "Heating", (("e", "energymgr/heating_status", "onoff"),),
         platform="binary_sensor", icon="mdi:radiator"),
    Item("dhw_active", "Domestic hot water", (("e", "energymgr/dhw_status", "onoff"),),
         platform="binary_sensor", icon="mdi:water-boiler"),
    Item("cooling_active", "Cooling", (("e", "energymgr/cooling_status", "onoff"),),
         platform="binary_sensor", icon="mdi:snowflake", enabled=False),
    Item("quiet_mode_enabled", "Quiet mode enabled",
         (("e", "energymgr/quiet_mode", "value"), ("e", "energymgr/quiet_mode_notify", "value")),
         platform="binary_sensor", icon="mdi:volume-off"),
    Item("quiet_mode_active", "Quiet mode active", (("b", "quiet", "lo"),),
         platform="binary_sensor", kind=QUIET_ACTIVE, icon="mdi:volume-off"),
    Item("quiet_start", "Quiet mode start", (("e", "energymgr/quiet_start", ""),),
         kind=HHMM, icon="mdi:clock-start"),
    Item("quiet_end", "Quiet mode end", (("e", "energymgr/quiet_end", ""),),
         kind=HHMM, icon="mdi:clock-end"),
    Item("holiday", "Holiday mode", (("b", "2071", "raw"),),
         platform="binary_sensor", kind=HOLIDAY, icon="mdi:airplane", attrs=(("beigas", "until"),)),
    Item("active_error", "Active error", (("b", "casted_error", ""),),
         kind=ACTIVE_ERRORS, icon="mdi:alert-octagon-outline"),
    Item("em_current_error", "Current error", (("e", "energymgr/error", "error_code"),),
         icon="mdi:alert-circle-outline", diagnostic=True, null_as="none"),
    Item("em_last_error", "Last error (history)", (("e", "energymgr/error_hist_0", ""),),
         kind=ERROR_HIST, diagnostic=True, icon="mdi:alert-circle-outline"),
    Item("em_last_error_code", "Last error", (("e", "energymgr/last_error", "error_code"),),
         attrs=(("year", "year"), ("month", "month"), ("day", "day"), ("time", "time")),
         diagnostic=True, icon="mdi:alert-circle-outline"),
    Item("hv_input1_config", "HV input 1 configuration", (("e", "energymgr/hv_input1_config", "value"),),
         diagnostic=True, enabled=False, icon="mdi:cog-outline"),
    Item("em_firmware", "Firmware version", (("e", "energymgr/sw_version", ""),),
         kind=VERSION, diagnostic=True, icon="mdi:chip"),
    Item("bus_reinit_count", "Bus re-initialisations", (("b", "bus_reinit", "v"),),
         state_class=TOTAL_INC, icon="mdi:lan-disconnect",
         attrs=(("start", "last_start"), ("end", "last_end"), ("steps", "steps"), ("complete", "complete"))),
    Item("bus_reinit_active", "Bus re-initialising", (("b", "bus_reinit", "active"),),
         platform="binary_sensor", icon="mdi:lan-pending", diagnostic=True),
    Item("sensys_clock_offset", "Sensys clock offset", (("b", "clock", "v"),),
         device_class="duration", unit="s", state_class=MEAS, diagnostic=True),

    # ------------------------------------------------------- buffer tank
    Item("buffer_status", "Buffer status", (("e", "energymgr/buffer_status", "status"),),
         device_class="enum", enum=_ident(BUFFER_STATES), icon="mdi:storage-tank"),
    Item("buffer_setpoint_in_effect", "Buffer setpoint in effect", (("b", "649f", "v"),),
         device_class=T, unit=C, precision=1),
    Item("buffer_setpoint_level", "Buffer setpoint level", (("b", "d99c", "raw"),),
         device_class="enum", enum={"1": "reduced", "2": "comfort"}, icon="mdi:calendar-clock"),
    Item("buffer_comfort_setpoint", "Buffer comfort setpoint",
         (("e", "energymgr/buffer_heat_setpoint", "value"), ("e", "energymgr/buffer_comfort_confirm", "value")),
         device_class=T, unit=C, precision=1, attrs=MINMAX),
    Item("buffer_eco_setpoint", "Buffer eco setpoint",
         (("e", "energymgr/buffer_eco_setpoint", "value"), ("e", "energymgr/buffer_eco_confirm", "value")),
         device_class=T, unit=C, precision=1, attrs=MINMAX),
    Item("buffer_hysteresis", "Buffer hysteresis", (("e", "energymgr/buffer_hysteresis", "hysteresis"),),
         device_class="temperature_delta", unit=C, precision=1, diagnostic=True),
    Item("buffer_control_mode", "Buffer control mode", (("e", "energymgr/buffer_control_mode", "value"),),
         device_class="enum", enum={"fixed": "fixed", "time_based": "time_based", "other": "other"},
         diagnostic=True),

    # ------------------------------------------------------- domestic hot water
    Item("dhw_comfort_temp", "DHW comfort temperature",
         (("e", "energymgr/dhw_comfort_temp", "0"), ("e", "energymgr/dhw_info_3", "dhw_comfort_temp")),
         device_class=T, unit=C, precision=1),
    Item("dhw_reduced_temp", "DHW reduced temperature",
         (("e", "energymgr/dhw_economy_temp", "0"), ("e", "energymgr/dhw_info_3", "dhw_reduced_temp")),
         device_class=T, unit=C, precision=1),
    Item("dhw_target_now", "DHW current target",
         (("e", "energymgr/dhw_current_target_temp", "0"), ("b", "6147", "v")),
         device_class=T, unit=C, precision=1),
    Item("dhw_program_level", "DHW program level", (("b", "d746", "raw"),),
         device_class="enum", enum={"1": "eco", "2": "comfort"}, icon="mdi:water-boiler-auto"),
    Item("dhw_comfort_function", "DHW comfort function", (("b", "c028", "raw"),),
         device_class="enum", enum={"0": "off", "1": "by_program", "2": "always"}, icon="mdi:water-boiler"),
    Item("dhw_boost", "DHW boost", (("e", "energymgr/dhw_boost_notify", "value"),),
         platform="binary_sensor", icon="mdi:rocket-launch"),
    Item("thermal_cleanse", "Thermal cleanse function", (("e", "energymgr/dhw_thermal_cleansing_mode", "onoff"),),
         platform="binary_sensor", icon="mdi:bacteria-outline", diagnostic=True),
    Item("thermal_cleanse_start", "Thermal cleanse start", (("b", "7e2b", "v"),),
         icon="mdi:clock-outline", diagnostic=True),
    Item("thermal_cleanse_temp", "Thermal cleanse temperature", (("b", "7d26", "v"),),
         device_class=T, unit=C, precision=1, diagnostic=True),
    Item("thermal_cleanse_max_duration", "Thermal cleanse max duration", (("b", "ca2a", "v"),),
         device_class="duration", unit="h", diagnostic=True, icon="mdi:timer-sand"),

    # ------------------------------------------------------- unknown / not fully decoded
    Item("probe_6213", "Probe 6213 (unconfirmed)", (("e", "energymgr/probe_6213", "temp"),),
         device_class=T, unit=C, state_class=MEAS, precision=1, diagnostic=True, enabled=False),

    # ------------------------------------------------------- gateway
    Item("gateway_wifi_state", "Wi-Fi state", (("e", "gateway/gateway_wifi_state", "0"),),
         device=GATEWAY, diagnostic=True, icon="mdi:wifi"),
    Item("gateway_internet_time", "Internet time", (("e", "gateway/gateway_ntp", "onoff"),),
         platform="binary_sensor", device=GATEWAY, diagnostic=True, icon="mdi:clock-check-outline"),
    Item("gateway_weather_temp", "Internet outdoor temperature", (("e", "gateway/online_weather", "temp"),),
         device=GATEWAY, device_class=T, unit=C, state_class=MEAS, precision=1, diagnostic=True,
         enabled=False, invalid=(3276.7, -3276.8)),
]

# ------------------------------------------------------------------ added after the first live comparison
ITEMS += [
    # current schedule level, from the decoder's copy of the weekly programs (2051)
    Item("buffer_schedule_now", "Buffer schedule now", (("b", "sched_0f", "nedela"),), kind=SCHEDULE,
         device_class="enum", enum={"comfort": "comfort", "eco": "eco"}, icon="mdi:calendar-clock",
         attrs=(("sodien_komforts", "today_comfort"), ("nedela", "week"))),
    Item("dhw_schedule_now", "DHW schedule now", (("b", "sched_07", "nedela"),), kind=SCHEDULE,
         device_class="enum", enum={"comfort": "comfort", "eco": "eco"}, icon="mdi:calendar-clock",
         attrs=(("sodien_komforts", "today_comfort"), ("nedela", "week"))),
    Item("z1_schedule_now", "Zone 1 schedule now", (("b", "sched_01", "nedela"),), kind=SCHEDULE, zone=1,
         device_class="enum", enum={"comfort": "comfort", "eco": "eco"}, icon="mdi:calendar-clock",
         attrs=(("sodien_komforts", "today_comfort"), ("nedela", "week"))),
    # energy manager state from ariston.csv and other settings
    Item("heating_mode", "Heating mode", (("e", "energymgr/heating_mode", "0"),), icon="mdi:leaf", diagnostic=True),
    Item("hybrid_status", "Hybrid status", (("e", "energymgr/hybrid_status", "0"),),
         icon="mdi:state-machine", diagnostic=True, enabled=False),
    Item("buffer_activation", "Buffer enabled", (("e", "energymgr/buffer_activation", "value"),),
         platform="binary_sensor", icon="mdi:storage-tank", diagnostic=True),
    Item("buffer_charge_mode", "Buffer charge mode", (("b", "d12c", "raw"),), device_class="enum",
         enum={"0": "not_defined", "1": "partial", "2": "full"}, diagnostic=True),
    Item("buffer_setpoint_mode", "Buffer setpoint mode", (("b", "1f23", "raw"),),
         diagnostic=True, enabled=False, icon="mdi:cog-outline"),
    Item("cooling_function", "Cooling function", (("b", "1023", "raw"),),
         platform="binary_sensor", icon="mdi:snowflake", diagnostic=True),
    Item("thermal_cleanse_interval", "Thermal cleanse interval", (("b", "712b", "v"),),
         device_class="duration", unit="h", diagnostic=True),
    # space-heating flow setpoint boost step (ON/OFF thermoregulation only), not DHW boost
    Item("heating_boost_time", "Heating boost time", (("b", "602b", "raw"),),
         device_class="duration", unit="s", diagnostic=True, enabled=False),
    # Sensys inputs and outputs
    Item("input_ta1", "Room thermostat input TA1", (("e", "energymgr/sensys_inputs", "ta1_onoff"),),
         platform="binary_sensor", diagnostic=True),
    Item("input_ta2", "Room thermostat input TA2", (("e", "energymgr/sensys_inputs", "ta2_onoff"),),
         platform="binary_sensor", diagnostic=True, enabled=False),
    Item("input_aux1", "AUX 1 input", (("e", "energymgr/sensys_inputs", "aux1_in_onoff"),),
         platform="binary_sensor", diagnostic=True, enabled=False),
    Item("input_aux2", "AUX 2 input", (("e", "energymgr/sensys_inputs", "aux2_in_onoff"),),
         platform="binary_sensor", diagnostic=True, enabled=False),
    Item("input_hv1", "HV input 1", (("e", "energymgr/sensys_inputs", "hv1_onoff"),),
         platform="binary_sensor", diagnostic=True, enabled=False),
    Item("input_hv2", "HV input 2", (("e", "energymgr/sensys_inputs", "hv2_onoff"),),
         platform="binary_sensor", diagnostic=True, enabled=False),
    Item("output_aux1", "AUX 1 output", (("e", "energymgr/sensys_outputs", "aux1_out_onoff"),),
         platform="binary_sensor", diagnostic=True, enabled=False),
    Item("output_aux2", "AUX 2 output", (("e", "energymgr/sensys_outputs", "aux2_out_onoff"),),
         platform="binary_sensor", diagnostic=True, enabled=False),
]

# error history entries 1..9 (entry 0 is "Last error (history)")
for _circuit, _dev, _label in (("energymgr", ENERGY_MANAGER, "em"), ("heatpump", HEAT_PUMP, "hp")):
    for _n in range(1, 10):
        ITEMS.append(Item(f"{_label}_error_history_{_n}", f"Error history {_n}",
                          (("e", f"{_circuit}/error_hist_{_n}", ""),), device=_dev, kind=ERROR_HIST,
                          diagnostic=True, enabled=False, icon="mdi:history"))

# installer settings (Sensys installer menu), read rarely; all diagnostic and disabled by default
_INST = [
    ("energymgr/inst_ch_heaters", "logic", "Heating backup heater logic", {}),
    ("energymgr/inst_ch_heaters", "stages", "Heating backup heater stages", {}),
    ("energymgr/inst_ch_heaters", "p6f8c", "Heating backup heater release integral", {}),
    ("energymgr/inst_ch_heaters", "p708c", "Heating backup heater reset integral", {}),
    ("energymgr/inst_ch_heaters", "pda8d", "Heating backup heater delay", {"unit": "min"}),
    ("energymgr/inst_dhw_heaters", "logic", "DHW backup heater logic", {}),
    ("energymgr/inst_dhw_heaters", "stages", "DHW backup heater stages", {}),
    ("energymgr/inst_dhw_heaters", "delay", "DHW backup heater delay", {}),
    ("energymgr/inst_dhw_heaters", "release_integral", "DHW backup heater release integral", {}),
    ("energymgr/inst_dhw_heaters", "tank_heater", "DHW tank heater type", {}),
    ("energymgr/inst_dhw_heaters", "dhw_mode", "DHW operation mode", {}),
    ("energymgr/inst_dhw_heaters", "max_charge_time", "DHW maximum charge time", {}),
    ("energymgr/inst_ext_limits", "boiler_off_temp", "Boiler off outdoor temperature",
     {"device_class": T, "unit": C}),
    ("energymgr/inst_ext_limits", "hp_off_ch_temp", "Heat pump off for heating below",
     {"device_class": T, "unit": C}),
    ("energymgr/inst_ext_limits", "hp_off_dhw_temp", "Heat pump off for DHW below",
     {"device_class": T, "unit": C}),
    ("energymgr/inst_misc1", "heating_mode", "Installer heating mode", {}),
    ("energymgr/inst_misc1", "antiblock", "Pump anti-block", {}),
    ("energymgr/inst_misc1", "pcc8f", "Humidity alarm threshold", {}),
    ("energymgr/inst_misc1", "pcd8f", "Humidity alarm hysteresis", {}),
    ("energymgr/inst_misc2", "floor_dry", "Floor drying program", {}),
    ("energymgr/inst_misc2", "pc846", "Floor drying remaining days", {}),
    ("energymgr/inst_misc2", "p7c2b", "Floor drying flow setpoint", {"device_class": T, "unit": C}),
    ("energymgr/inst_misc2", "opentherm", "OpenTherm gateway", {}),
    ("energymgr/inst_misc2", "dhw_rating", "DHW rating", {}),
    ("energymgr/inst_misc2", "solar_integration", "Solar integration", {}),
    ("energymgr/inst_offsets", "heat_lwt_offset", "Heating flow offset", {"device_class": "temperature_delta", "unit": C}),
    ("energymgr/inst_offsets", "cool_lwt_offset", "Cooling flow offset", {"device_class": "temperature_delta", "unit": C}),
    ("energymgr/inst_offsets", "pv_dhw_offset", "PV DHW offset", {"device_class": "temperature_delta", "unit": C}),
    ("energymgr/inst_pressure", "min", "Minimum system pressure", {"device_class": "pressure", "unit": "bar"}),
    ("energymgr/inst_pressure", "warning", "Pressure warning level", {"device_class": "pressure", "unit": "bar"}),
    ("energymgr/inst_pressure", "fill", "Fill pressure", {"device_class": "pressure", "unit": "bar"}),
    ("energymgr/inst_pump", "operation", "Primary pump operation", {}),
    ("energymgr/inst_pump", "aux_p2", "Secondary pump function", {}),
    ("energymgr/inst_pump", "pd527", "Heating pump pre-run time", {}),
    ("energymgr/inst_pump", "pd627", "Pre-run retry time", {}),
    ("energymgr/inst_pump", "pd727", "Heating pump overrun", {}),
    ("energymgr/inst_pump", "pc58f", "Antifreeze heat pump circulator control", {}),
    ("energymgr/inst_unit", "indoor_unit_type", "Indoor unit type", {}),
    ("energymgr/inst_unit", "outdoor_unit_type", "Outdoor unit type", {}),
    ("energymgr/inst_unit", "tank_control", "Tank control", {}),
    ("energymgr/inst_unit", "flow_sensor_select", "Flow sensor selection", {}),
    ("energymgr/inst_unit", "humidity_zone", "Humidity input zone", {}),
    ("energymgr/inst_unit", "heater_block_type", "Heater block type", {}),
    ("energymgr/inst_unit", "aux1_in_function", "AUX 1 input function", {}),
    ("energymgr/inst_unit", "aux2_in_function", "AUX 2 input function", {}),
    ("heatpump/inst_tdm", "hp_heater_config", "Heat pump heater configuration", {"device": HEAT_PUMP}),
    ("heatpump/inst_tdm", "flow_sensor_type", "TDM flow sensor type", {"device": HEAT_PUMP}),
    ("heatpump/inst_tdm", "pump_min_pwm", "Pump minimum PWM", {"device": HEAT_PUMP, "unit": "%"}),
    ("heatpump/inst_tdm", "pump_max_pwm", "Pump maximum PWM", {"device": HEAT_PUMP, "unit": "%"}),
]
for _topic, _field, _name, _kw in _INST:
    _key = "inst_" + _topic.split("/")[1].removeprefix("inst_") + "_" + _field
    ITEMS.append(Item(_key, _name, (("e", _topic, _field),), diagnostic=True, enabled=False,
                      icon=_kw.pop("icon", "mdi:cog-outline"), **_kw))

# ------------------------------------------------------------------ zones 1..3
_ZONE = [
    # (key suffix, English name, decoder ID per zone, extra kwargs)
    ("comfort_temp", "comfort temperature", ("6271", "6272", "6273"), {"device_class": T, "unit": C, "precision": 1}),
    ("reduced_temp", "reduced temperature", ("6371", "6372", "6373"), {"device_class": T, "unit": C, "precision": 1}),
    ("room_target", "current room target", ("6996", "6a96", "6b96"), {"device_class": T, "unit": C, "precision": 1}),
    ("flow_target", "flow target", ("6197", "6297", "6397"),
     {"device_class": T, "unit": C, "precision": 1, "state_class": MEAS}),
    ("heat_request", "heat request", ("0191", "0291", "0391"), {"platform": "binary_sensor", "icon": "mdi:fire-circle"}),
    ("mode", "mode", ("c679", "c67a", "c67b"),
     {"device_class": "enum", "enum": {"0": "off", "2": "heat", "3": "auto"}, "icon": "mdi:calendar-clock"}),
    ("curve_offset", "heating curve offset", ("6471", "6472", "6473"),
     {"device_class": "temperature_delta", "unit": C, "precision": 1}),
    ("curve_slope", "heating curve slope", ("6a71", "6a72", "6a73"), {"precision": 2, "icon": "mdi:chart-line"}),
    ("fixed_flow", "fixed flow temperature", ("6571", "6572", "6573"),
     {"device_class": T, "unit": C, "precision": 1, "diagnostic": True}),
    ("flow_max", "maximum flow temperature", ("6071", "6072", "6073"),
     {"device_class": T, "unit": C, "precision": 1, "diagnostic": True}),
    ("flow_min", "minimum flow temperature", ("6171", "6172", "6173"),
     {"device_class": T, "unit": C, "precision": 1, "diagnostic": True}),
    ("temp_range", "temperature range", ("0081", "0082", "0083"),
     {"device_class": "enum", "enum": {"0": "low", "1": "high"}, "diagnostic": True}),
    ("thermoregulation", "thermoregulation type", ("c079", "c07a", "c07b"), {"diagnostic": True, "enabled": False}),
    ("room_influence", "room influence", ("c279", "c27a", "c27b"), {"diagnostic": True, "enabled": False}),
    ("heat_request_mode", "heat request mode", ("ce79", "ce7a", "ce7b"), {"diagnostic": True, "enabled": False}),
    ("auto_winter", "automatic winter mode", ("0781", "0782", "0783"),
     {"platform": "binary_sensor", "diagnostic": True, "enabled": False}),
    ("auto_winter_threshold", "winter mode threshold", ("7971", "7972", "7973"),
     {"device_class": T, "unit": C, "precision": 1, "diagnostic": True, "enabled": False}),
    ("auto_winter_delay", "winter mode delay", ("7a71", "7a72", "7a73"),
     {"device_class": "duration", "unit": "min", "diagnostic": True, "enabled": False}),
    ("quick_setback", "quick night setback", ("0881", "0882", "0883"),
     {"platform": "binary_sensor", "diagnostic": True, "enabled": False}),
    ("controller", "heating controller", ("d579", "d57a", "d57b"), {"diagnostic": True, "enabled": False}),
]

for _z in (1, 2, 3):
    for _suffix, _name, _ids, _kw in _ZONE:
        _src = (("b", _ids[_z - 1], "raw" if ("enum" in _kw or _kw.get("platform") == "binary_sensor") else "v"),)
        ITEMS.append(Item(f"z{_z}_{_suffix}", f"Zone {_z} {_name}", _src, zone=_z, **_kw))

ITEMS.append(Item("frost_protection_temp", "Zone frost protection temperature", (("b", "6426", "v"),),
                  device_class=T, unit=C, precision=1, diagnostic=True))

# ------------------------------------------------------------------ ebusd status and the last old MQTT gaps
# ebusd publishes <prefix>/global/* as plain values, not JSON objects; the hub wraps them
# as {"value": <value>}.
ITEMS += [
    Item("ebus_signal", "eBUS signal", (("e", "global/signal", "value"),),
         platform="binary_sensor", device_class="connectivity", diagnostic=True),
    Item("ebusd_uptime", "ebusd uptime", (("e", "global/uptime", "value"),),
         device_class="duration", unit="s", state_class=MEAS, diagnostic=True, icon="mdi:timer-outline"),
    Item("cooling_op_hours", "Heat pump cooling hours", (("e", "energymgr/heatpump_cooling_op_hours", "0"),),
         device_class="duration", unit="h", state_class=TOTAL_INC, diagnostic=True),
    Item("gateway_wifi", "Wi-Fi", (("e", "gateway/gateway_wifi", "onoff"),),
         platform="binary_sensor", device=GATEWAY, diagnostic=True, icon="mdi:wifi"),
]

BY_KEY: dict[str, Item] = {i.key: i for i in ITEMS}
if len(BY_KEY) != len(ITEMS):  # pragma: no cover - guarded by tests too
    raise ValueError("duplicate catalogue key")


# ------------------------------------------------------------------ controls (writes)
# Created only when writes are enabled in the integration options. Every write goes to
# <ebusd prefix>/<write>/set, the same topics the Home Assistant scripts and helpers in
# homeassistant/ use. Only writes that were tested on site are listed.


@dataclass(frozen=True)
class Control:
    """One writable Home Assistant entity."""

    key: str
    name: str
    platform: str  # number | select | switch | time | datetime | button
    write: str  # "<circuit>/<message>" of the ebusd write definition
    state: Item | None = None  # how the current value is read (not an entity of its own)
    min: float | None = None
    max: float | None = None
    step: float = 1
    unit: str | None = None
    # select: option -> ebusd payload; options are translated in strings.json
    payloads: dict[str, str] | None = None
    # time: minutes are rounded down to this step before writing
    minute_step: int = 1
    # number: take tighter limits from the min/max attributes of the read value
    reported_limits: bool = False
    zone: int | None = None
    icon: str | None = None
    device: str = ENERGY_MANAGER
    # the energy manager reports the new value within seconds (see WRITE_CONFIRM_TIMEOUT);
    # False where it only shows up with the next slow poll or broadcast
    confirm: bool = True
    # writes of this message per rolling hour; None = WRITE_MAX_PER_HOUR
    max_per_hour: int | None = None
    # seconds after a write to ask ebusd to read the value back (<write>/get), for
    # messages that nothing else reads soon; None = no read-back
    read_back: float | None = None

    @property
    def options(self) -> list[str] | None:
        return list(self.payloads) if self.payloads else None


def _state(key: str, sources: tuple[tuple[str, str, str], ...], **kw) -> Item:
    return Item(f"{key}_state", key, sources, **kw)


DHW_MODE_ENUM = {
    "0": "off", "1": "by_program", "2": "always",
    "off": "off", "timed": "by_program", "always_on": "always",
}
ZONE_MODE_ENUM = {"2": "heat", "3": "auto", "heat": "heat", "auto": "auto"}

CONTROLS: list[Control] = [
    Control("set_dhw_comfort_temp", "DHW comfort temperature setting", "number", "energymgr/dhw_comfort_temp",
            _state("set_dhw_comfort_temp", BY_KEY["dhw_comfort_temp"].sources, unit=C),
            min=35, max=65, unit=C, icon="mdi:water-thermometer"),
    Control("set_dhw_reduced_temp", "DHW reduced temperature setting", "number", "energymgr/dhw_economy_temp",
            _state("set_dhw_reduced_temp", BY_KEY["dhw_reduced_temp"].sources, unit=C),
            min=35, max=58, unit=C, icon="mdi:water-thermometer-outline"),
    Control("set_dhw_comfort_function", "DHW comfort function setting", "select", "energymgr/dhw_comfort_mode",
            _state("set_dhw_comfort_function",
                   (("e", "energymgr/dhw_comfort_mode", "0"), ("b", "c028", "raw")), enum=DHW_MODE_ENUM),
            payloads={"off": "off", "by_program": "timed", "always": "always_on"}, icon="mdi:water-boiler"),
    Control("set_dhw_boost", "DHW boost setting", "switch", "energymgr/dhw_boost_set",
            _state("set_dhw_boost", BY_KEY["dhw_boost"].sources, platform="binary_sensor"),
            icon="mdi:rocket-launch"),
    Control("set_buffer_comfort", "Buffer comfort setpoint setting", "number", "energymgr/buffer_comfort_set",
            _state("set_buffer_comfort", BY_KEY["buffer_comfort_setpoint"].sources, unit=C, attrs=MINMAX),
            min=20, max=70, unit=C, reported_limits=True, icon="mdi:storage-tank", confirm=False),
    Control("set_buffer_eco", "Buffer eco setpoint setting", "number", "energymgr/buffer_eco_set",
            _state("set_buffer_eco", BY_KEY["buffer_eco_setpoint"].sources, unit=C, attrs=MINMAX),
            min=20, max=38, unit=C, reported_limits=True, icon="mdi:storage-tank-outline"),
    Control("set_quiet_mode", "Quiet mode setting", "switch", "energymgr/quiet_mode_set",
            _state("set_quiet_mode", BY_KEY["quiet_mode_enabled"].sources, platform="binary_sensor"),
            icon="mdi:volume-off"),
    Control("set_quiet_start", "Quiet mode start setting", "time", "energymgr/quiet_start_set",
            _state("set_quiet_start", BY_KEY["quiet_start"].sources, kind=HHMM), minute_step=15,
            icon="mdi:clock-start", confirm=False),
    Control("set_quiet_end", "Quiet mode end setting", "time", "energymgr/quiet_end_set",
            _state("set_quiet_end", BY_KEY["quiet_end"].sources, kind=HHMM), minute_step=15,
            icon="mdi:clock-end", confirm=False),
    Control("set_thermal_cleanse_start", "Thermal cleanse start setting", "time", "energymgr/cleanse_start_set",
            _state("set_thermal_cleanse_start", BY_KEY["thermal_cleanse_start"].sources), minute_step=15,
            icon="mdi:bacteria-outline"),
    Control("set_holiday_until", "Holiday until", "datetime", "energymgr/holiday_set",
            _state("set_holiday_until", (("b", "2071", "beigas"),)), icon="mdi:airplane-takeoff",
            confirm=False),
    Control("end_holiday", "End holiday", "button", "energymgr/holiday_set", icon="mdi:home-import-outline"),
    Control("set_z1_mode", "Zone 1 mode setting", "select", "energymgr/z1_mode_set",
            _state("set_z1_mode", (("b", "c679", "raw"),), enum=ZONE_MODE_ENUM),
            payloads={"heat": "heat", "auto": "auto"}, zone=1, icon="mdi:calendar-clock"),
    Control("set_z1_curve_offset", "Zone 1 heating curve offset setting", "number", "energymgr/z1_heat_offset",
            _state("set_z1_curve_offset",
                   (("e", "energymgr/z1_heat_offset_200e", "value"), ("e", "energymgr/z1_offset_confirm", "value"),
                    ("b", "6471", "v")), unit=C, attrs=MINMAX),
            min=-7, max=7, unit=C, reported_limits=True, zone=1, icon="mdi:chart-bell-curve"),
    # gateway 0921 (Sensys 19.0.0); the old Home Assistant helper read it back after 3 s
    Control("set_gateway_wifi", "Wi-Fi setting", "switch", "gateway/gateway_wifi",
            _state("set_gateway_wifi", (("e", "gateway/gateway_wifi", "onoff"),), platform="binary_sensor"),
            device=GATEWAY, icon="mdi:wifi", read_back=3),
]

CONTROLS.append(
    # sends the Home Assistant time at the next full minute (clock.py); needs Sensys Internet time off
    Control("sync_clock", "Sync Sensys clock", "button", "energymgr/clock_set", icon="mdi:clock-check-outline")
)

# Not an entity: the 2051 half-day write used by the sync_schedule action. A full week is
# 14 half-days, so one full rewrite of all three programs per hour is allowed.
SCHEDULE_CONTROL = Control("schedule", "Schedule", "none", "energymgr/dhw_schedule_set", max_per_hour=42)

CONTROL_KEYS = {c.key for c in CONTROLS}
if CONTROL_KEYS & set(BY_KEY) or len(CONTROL_KEYS) != len(CONTROLS):  # pragma: no cover
    raise ValueError("duplicate control key")
