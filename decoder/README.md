# bn.py – passive BridgeNet decoder

Follows the ebusd raw log (`--lograwdata`) and decodes what ebusd does not:
- rolling broadcast frames (`2010`, `200f`, `2020`, `200e`) split into `[ID][value]` pairs;
- weekly schedules (`2051`), including ebusd's own `2051` writes;
- holiday (`2071`) and Sensys clock offset (`2070`);
- heat pump status `c94b` and `4bfd` from Sensys's `2000` read;
- live errors from the `fe 2004` broadcast (appear / clear, with duration), published as "Active error (live)".

Results are published to MQTT under `nimbus_bn/...`, with Home Assistant discovery (device "Nimbus BridgeNet decoder"). **It never sends anything on the bus.**

## Files
- `catalog.json` – which IDs become HA sensors: name, description, scale, unit, enum, Sensys menu number, writability.
- `labels_local.json` (optional, not in the repo) – your own language for everything shown in Home Assistant. Same keys as `catalog.json` under `"catalog"`, UI strings under `"text"` (keys: `device`, `holiday`, `buffer_schedule`, `z1_schedule`, `dhw_schedule`, `clock_offset`, `hp_state`, `4bfd`, `unknown`, `hp_state_desc`, `home`, `away`, `main_screen`, `holiday_desc`, `w_user_app`, `none`, `comfort`, `eco`, `time_programs`, `sched_desc`, `clock_menu`, `clock_desc`, `casted_error`, `casted_error_src`, `casted_error_desc`, `quiet_active`, `quiet_desc`), error names under `"errors"` (code → text) and the 25 energy-manager states under `"ems"`. Path can be changed with `BN_LABELS`.
- `lens.json`, `state.json`, `schedules.json` – created at run time.

## Setup
```
pip install paho-mqtt
export BN_MQTT_HOST=<mqtt host> BN_MQTT_USER=ebusd BN_MQTT_PASS=<password>
export BN_RAWLOG=/opt/ebusd/log/ebus_raw.log
python3 bn.py
```
`nimbus-bridgenet.service` is a systemd example (add `Environment=` lines). Without `BN_MQTT_PASS`, the password is read from `EBUSD_MQTTPASS=` in `/opt/ebusd/mqtt.env`.

Set `BN_HA_DISCOVERY=0` to stop publishing Home Assistant MQTT discovery configs when you use the `nimbus_flex` integration instead (see `docs/home-assistant-integration.md`). The `nimbus_bn/...` values are published either way.

## MQTT attribute keys

The JSON attribute keys are short identifiers kept stable so existing dashboards keep working:

| Key | Meaning |
|---|---|
| `v` | value (sensor state) |
| `raw` | raw integer from the bus |
| `ts`, `src`, `pb` | time, source master, PBSB of the frame |
| `sensys` | Sensys menu number |
| `nozime` | description of what the value means |
| `rakstams` | whether / by whom it may be changed |
| `min`, `max` | limits from `200e` / `2001` frames |
| `beigas` | holiday end time |
| `sodien_komforts` | today's comfort periods |
| `diena` | day index (0 = Sunday, assumption) |
| `nedela`, `nedela_teksts` | week as 48-char half-hour bit strings / as text periods |
| `avots` | which frame the value came from |
| `aktivas` | active errors (live error sensor) |
| `pedeja` | last cleared error: `kods` code, `nosaukums` name, `sakums` start, `beigas` end, `ilgums_s` duration in s, `avots` source |
| `sensys_laiks`, `precizitate_s` | Sensys clock reading / measurement accuracy in seconds |
| `lo`, `hi`, `boost` | `4dfd` bytes for the binary sensor "Quiet mode active" (`nimbus_bn/quiet`): `lo` bit 0x02 = quiet mode on, bit 0x08 = DHW boost running (`boost`) |
