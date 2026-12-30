# Home Assistant integration (Marketplace / HACS)

`custom_components/nimbus_flex` is a Home Assistant integration that turns the MQTT
messages of ebusd and of the BridgeNet decoder (`decoder/bn.py`) into ready-made
entities with units, device classes, state classes and English or Latvian names (from
the Home Assistant language setting).

**By default it only reads.** It subscribes to MQTT topics and publishes nothing, so it
cannot change the heat pump and adds no traffic on the eBUS. Controls that write
settings are added only when you turn on **Enable writes** in the options (see
[Writes](#writes)).

## What you need

- ebusd connected to the Nimbus bus, with the message definitions from `ebusd/` and
  MQTT JSON output: `--mqttjson` (see `ebusd/docker_run_ebusd.sh`).
- The Home Assistant MQTT integration, connected to the same broker.
- Optional but recommended: `decoder/bn.py`. It runs next to ebusd because it reads
  ebusd's raw log file, and it publishes zone settings, the energy manager state,
  live errors, holiday and quiet mode under `nimbus_bn/...`. Without it the
  integration still works, with fewer entities.

The decoder stays a separate service on purpose: it needs the raw log file
(`--lograwdata`), which is on the ebusd host and is not reachable from a Home
Assistant OS installation.

## Install

1. Home Assistant 2026.11 or later: Settings → **Marketplace** → *Add from link* →
   `https://github.com/gatisvil/nimbus-flex-ebusd`. Older versions: HACS → three
   dots → **Custom repositories** → the same URL, type **Integration**.
2. Install **Ariston Nimbus Flex (ebusd)** and restart Home Assistant.
3. Settings → Devices & services → **Add integration** → *Ariston Nimbus Flex (ebusd)*.
4. Enter the ebusd topic prefix (`ebusd`), the decoder prefix (`nimbus_bn`), the
   number of heating zones you use (1–3) and whether writes are enabled. These can be
   changed later under **Configure**.

Manual install: copy `custom_components/nimbus_flex` to `<config>/custom_components/`
and restart.

## Entities

The integration creates up to three devices: **Nimbus heat pump**, **Nimbus energy
manager** and **Nimbus gateway**. An entity appears only after its MQTT topic has been
received at least once (ebusd and the decoder publish retained values, so this is
usually immediate). Messages that your ebusd configuration does not have never show
up as unavailable entities.

| Group | Examples |
|---|---|
| Heat pump | flow / return temperature, flow rate, electric power, compressor frequency, heat pump mode, refrigerant temperatures and pressures, fan speed, pumps, 3-way valve, starts and hours, last error, last inverter error code |
| Energy manager | outdoor temperature, system flow temperature and setpoint, DHW tank temperature, heating circuit pressure, Sensys relative humidity, energy manager state, backup heater 1 and running backup heater stages, quiet mode (enabled / active / window), holiday, active error, last error, hours by mode (heating, DHW, DHW and buffer, heat pump only, cooling), eBUS signal and ebusd uptime (diagnostic) |
| Gateway | Wi-Fi on/off and state, Internet time, Internet outdoor temperature |
| Energy | heating, DHW and cooling electric energy, backup heater energy for heating and DHW (kWh, `total_increasing`, usable in the Energy dashboard) |
| Buffer | upper / lower temperature, status, setpoint in effect, comfort / eco setpoints, setpoint level |
| DHW | comfort / reduced temperature, current target, program level, comfort function, boost, thermal cleanse |
| Zones 1–3 | comfort / reduced temperature, current room target, flow target, heat request, mode, heating curve offset and slope, flow limits, automatic winter mode (threshold, delay), quick night setback, heating controller |
| Schedules | buffer, DHW and zone 1 *schedule now* (comfort / eco from the weekly program, today's comfort hours in an attribute) |
| Inputs and settings | Sensys inputs TA1/TA2, AUX 1/2, HV 1/2 and AUX outputs, heating mode, hybrid status, buffer enabled, buffer charge mode, buffer setpoint mode, cooling function, diverter valves, HV input 1 configuration, thermal cleanse interval and maximum duration, error history 1–9, installer settings (`inst_*`) |

The full list, with the MQTT topic and field of every entity, is in
`custom_components/nimbus_flex/catalog.py`. Values marked *unconfirmed* in the
register reference are created **disabled** (enable them under the entity settings if
you want them). Diagnostic values are in the *Diagnostic* section of each device.

Things to know:

- Values that ebusd reads passively from the Ariston gateway's own polls (lines with
  source `7f` in `ebusd/nimbus_local.csv`, for example system flow temperature, DHW
  tank temperature, compressor frequency and electric power) stop updating when the
  gateway is offline or its cloud connection is blocked.
- Entities using ebusd become unavailable when `ebusd/global/running` is `false`;
  entities using the decoder become unavailable when `nimbus_bn/status` is `offline`.
- Enum values that are not in the known list are shown as *unknown*; the decoder raw
  value is kept in the `raw` attribute where there is one.
- *Backup heater energy, heating* and *Backup heater energy, DHW* are the energy
  manager's own counters of the electric backup heater (`4ada`/`4bda` and `4cda`/`4dda`,
  see [protocol notes](protocol-notes.md#4bfd--backup-heater-stages-and-4ada--4cda--backup-heater-energy));
  the DHW one also counts boost and thermal cleanse. The electric energy counters count
  the outdoor unit only, so add the heater as a separate device in the Energy dashboard.
  ebusd gets a new value when Sensys reads the counters, about every two hours, so the
  heater energy shows up in the hour of that read. Version 0.5.5 replaces the disabled
  entities *Counter 4ada (unconfirmed)* and *Counter 4cda (unconfirmed)*; Home Assistant
  then lists those as no longer provided, and you can delete them.
- *Backup heater stages running* is the energy manager's `4bfd` bit field (bit 0 =
  stage 1, bit 2 = stage 2), which Sensys reads every ~10 s: *off*, *stage 1*, *stage 2*
  or *stages 1 + 2*. It was checked against the heater energy counters on a Nimbus Flex
  80 S, where stage 1 is 2 kW and both stages 4 kW; both stages run during DHW boost and
  thermal cleanse. Other units use `4bfd` differently: there the state is *unknown* and
  the `raw_value` attribute shows the number. Version 0.5.6 replaces the disabled entity
  *4bfd heat sources (unconfirmed)*, which you can then delete.
- *Sensys relative humidity* is the humidity measured by the Sensys room unit (energy
  manager broadcast `c9c1`). It comes from the decoder, which publishes it only if your
  `decoder/catalog.json` has `c9c1` with `"ha": true` (the repository's catalogue has it
  from 0.5.6). It reads a few points below other room humidity sensors.
- Up to 0.5.5 the repository's `decoder/catalog.json` had `"ha": false` for 16 IDs that
  the integration reads (automatic winter mode, its threshold and delay, quick night
  setback and heating controller of zones 1–3, and the thermal cleanse interval), so
  with that catalogue those entities never appeared. From 0.5.6 every entry has
  `"ha": true`. Likewise, `ebusd/nimbus_local.csv` now has the polls for the Sensys
  inputs and outputs, pumps and valves, buffer charge hours and installer settings
  (`sensys_*`, `buffer_charge_hours`, `inst_*`) that those entities use.
- *Schedule now* is worked out from the decoder's copy of the weekly program (day `0`
  is Sunday, 48 half-hour slots) and the Home Assistant clock, and is re-checked on
  every full and half hour. If the Sensys clock is far off, the energy manager may
  switch at a different moment.
- Error history 1–9, the less used inputs and the installer settings are created
  disabled.

## Writes

With **Enable writes** on, these controls are added. Each one sends the same ebusd
write as the scripts and helpers in `homeassistant/`, and all of them were tested on
site with the Sensys display checked, and all of them were tested again through the
integration on 18.12.2026 (one step each way, confirmed by the energy manager):

| Control | Type | ebusd write (`<prefix>/.../set`) | Limits |
|---|---|---|---|
| DHW comfort / reduced temperature | number | `energymgr/dhw_comfort_temp`, `energymgr/dhw_economy_temp` | 35–65 / 35–58 °C, 1 °C |
| DHW comfort function | select | `energymgr/dhw_comfort_mode` | off / by time program / always on |
| DHW boost | switch | `energymgr/dhw_boost_set` | |
| Buffer comfort / eco setpoint | number | `energymgr/buffer_comfort_set`, `energymgr/buffer_eco_set` | 20–70 / 20–38 °C, narrowed to the min/max the energy manager reports |
| Zone 1 mode | select | `energymgr/z1_mode_set` | heat (constant) / auto (time program) |
| Zone 1 heating curve offset | number | `energymgr/z1_heat_offset` | −7…+7 °C, narrowed to the reported limits |
| Quiet mode | switch | `energymgr/quiet_mode_set` | |
| Quiet mode start / end | time | `energymgr/quiet_start_set`, `energymgr/quiet_end_set` | minutes rounded down to 15 |
| Thermal cleanse start | time | `energymgr/cleanse_start_set` | minutes rounded down to 15 |
| Holiday until | datetime | `energymgr/holiday_set` (`away;...`) | at least 10 min ahead |
| End holiday | button | `energymgr/holiday_set` (`home;0;0;0;0;0;0`) | |
| Gateway Wi-Fi | switch | `gateway/gateway_wifi` (Sensys 19.0.0) | read back with `gateway/gateway_wifi/get` 3 s later |

Protection, because the energy manager keeps settings in EEPROM:

- nothing is sent when the new value equals the current one;
- the same setting can be written at most once every 5 s and 12 times per rolling
  hour; further writes are refused with an error;
- writes are sent one at a time, at least 1.5 s apart, so they do not compete with
  each other for the bus;
- controls are unavailable while `ebusd/global/running` is `false`.

ebusd gives no usable answer to an MQTT write: when the write fails on the bus (for
example *arbitration lost*, seen on site when three writes went out at once) it still
publishes the requested value on the topic without `/set`. So the integration counts
a write as done only when the energy manager itself reports the new value. The control
shows the requested value at once; if the energy manager has not reported it within
30 s, the write is sent once more, and if it is still not reported after another 30 s
the control goes back to the reported value and a warning is logged.

The energy manager reports most settings within a few seconds. Buffer comfort
setpoint, quiet mode start / end and holiday are reported only with the next slow poll
or broadcast, so for those the control keeps the requested value and nothing is
resent.

With the automations in `homeassistant/` still active, DHW boost also triggers the
existing automation that raises the DHW comfort temperature to 65 °C and sets it back
to 58 °C when the boost ends.

The writes need the `w` lines of `ebusd/nimbus_local.csv` (and `dhw_comfort_temp`,
`dhw_economy_temp`, `dhw_comfort_mode`, `z1_heat_offset` from `ariston.csv`). Never
change compressor, defrost, protection or service parameters; the integration has no
controls for them.

Because the controls are ordinary entities, users without admin rights can use them;
the `nimbus_ebus_write` event bridge is not needed for them.

### Weekly programs

The action **`nimbus_flex.sync_schedule`** sends the comfort periods of a Home
Assistant [schedule helper](https://www.home-assistant.io/integrations/schedule/) to a
Nimbus weekly program (`2051`): `buffer`, `dhw` or `zone_1`. It compares the helper
with the program the decoder last read from Sensys and writes only the half-days that
differ, 3 s apart. It refuses to send when the current program is not known yet, or
when a day has more than 4 comfort blocks (the Sensys limit). Times are rounded to
30 minutes. With `dry_run: true` it only returns what it would send.

```yaml
action: nimbus_flex.sync_schedule
data:
  program: dhw
  schedule_entity: schedule.nimbus_ku_grafiks
  dry_run: true
response_variable: result   # differs, payloads, rounded, too_many_blocks, week, sent
```

The *schedule now* sensors show the program as Sensys has it (attribute `week`: day
`0` = Sunday, 48 half-hours, `1` = comfort), so a changed program shows up there once
the decoder has seen it. The half-day writes share one rate limit of 42 per hour
(three full weeks). This replaces the `nimbus_*_grafiks_salidzinat` / `_sutit` scripts
in `homeassistant/scripts/`.

#### Schedule card

The integration brings a Lovelace card and loads it on every dashboard itself (no
dashboard resource to add). It shows a weekly program as Sensys has it next to a
schedule helper, marks the half-hours that differ, and sends the differences with
`nimbus_flex.sync_schedule`: **Send to heat pump** first does a dry run and shows
which half-days would be written; nothing is written until you confirm. **Edit
schedule** opens the helper's weekly editor. The texts follow the user's language
(English or Latvian).

```yaml
type: custom:nimbus-flex-schedule-card
programs:
  - program: dhw                 # dhw | buffer | zone_1
    schedule_entity: schedule.nimbus_ku_grafiks
  - program: buffer
    schedule_entity: schedule.nimbus_bufera_grafiks
```

The card finds the integration's *schedule now* sensor and the comfort/eco setpoints
for the legend by itself. Optional per program: `name`, `comfort_label`, `eco_label`,
`nimbus_entity`, `comfort_entity`, `eco_entity`; for the card: `title`,
`config_entry_id`, `show_now_line`, `show_legend`. It replaces
`homeassistant/cards/nimbus-schedule-card.js` with its `input_text` status helpers and
compare/send scripts; the two cards have different names, so both can stay installed
while you switch.

### Sensys clock

The **Sync Sensys clock** button sends the Home Assistant time to Sensys (`2070`) at
the next full minute; the frame has no seconds. With the option **Sync the Sensys
clock every night** it also happens at 03:00, but only on nights when the last
*Sensys clock offset* is two minutes or more (either way), so Sensys is not written every
night for a few seconds of drift; with the usual drift of about +11 s a day that is
about once every eleven days. Sensys accepts the time only while its menu 19.0.3
*Internet time* is off.

The result is checked with the decoder's clock offset (*Sensys clock offset* sensor):
if it is not within 20 s about 75 s after sending, the time is sent again at the next
full minute, up to three times, and then a warning is logged. The last byte of the
frame is sent as `1` (the winter value); the summer value is not confirmed yet.

Turn off the old `nimbus_sensys_clock_sync` automation before enabling the nightly
sync, so the time is not sent twice.

## Duplicate entities

ebusd (`--mqttint=/config/mqtt-hassio.cfg`) and `bn.py` also publish Home Assistant
MQTT discovery. Once the integration works you can:

- start `bn.py` with `BN_HA_DISCOVERY=0`, then delete the *Nimbus BridgeNet decoder*
  MQTT device in Home Assistant;
- start ebusd without `--mqttint=/config/mqtt-hassio.cfg` (keep `--mqttjson` and the
  other MQTT options; the integration reads the same `ebusd/...` topics), clear the
  retained `homeassistant/.../ebusd_*` discovery topics, then delete the MQTT devices
  that ebusd created. The integration covers ebusd's own signal and uptime as well.

Dashboards and automations that use the old MQTT entity IDs have to be pointed at the
new entities first. Long-term statistics (and the Energy dashboard) are kept per
entity ID, so for entities whose history you want to keep, such as the electric energy
counters or the outdoor temperature, you can instead rename the new entity to the old
entity ID once the old entity is gone; the statistics then continue in the same series. With writes enabled, the template helpers that wrote through
`nimbus_ebus_write` or `mqtt.publish` can be retired the same way.

## Development

- `python3 tools/gen_strings.py` regenerates `strings.json`, `translations/en.json`
  and `translations/lv.json` from the catalogue. Run it after changing `catalog.py`; a
  test fails if they differ. Latvian texts are in `tools/translations_lv.py`; the
  script stops and lists any English text that has no Latvian one yet.
- The schedule card is `www/nimbus-flex-schedule-card.js` (plain JavaScript, no build
  step). Its `CARD_VERSION` must match the manifest version (a test checks it).
- Tests: `pip install -r requirements_test.txt && python -m pytest`. They load a real
  MQTT snapshot from this installation (`tests/fixtures/mqtt_snapshot.json`).
- GitHub Actions run hassfest, the HACS validation and the tests on every pull request.

To add another language, add a table like `tools/translations_lv.py` and write it out
in `tools/gen_strings.py`, and add the card texts to `STRINGS` in the card.
