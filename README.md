# nimbus-flex-ebusd

Local, cloud-free monitoring and control of an **Ariston Nimbus Flex 80 S NET R32** heat pump over eBUS (BridgeNet), with ebusd, MQTT and Home Assistant.

Builds on [wrongisthenewright/ebusd-configuration-ariston-bridgenet](https://github.com/wrongisthenewright/ebusd-configuration-ariston-bridgenet) and [claytonn73/ariston-nimbus-ebusd](https://github.com/claytonn73/ariston-nimbus-ebusd). Many thanks to both, and to everyone who posted bus dumps in their issues.

> ⚠️ **Disclaimer.** Everything here is from one installation. Writing to the bus changes the settings of your heat pump. Use it at your own risk.
> - Read the current value before you write.
> - Stay within the limits the unit reports, and keep the old value so you can restore it.
> - Never change compressor, defrost, protection or service parameters.

## What is here

| Folder | Content |
|---|---|
| `docs/registers.md`, `registers/registers.csv` | Register reference: every ID seen on this bus (778), each marked confirmed / hypothesis / unknown / unsupported with the evidence, Sensys menu, scale, value lists, writability and cross-references to other projects |
| `docs/protocol-notes.md` | Decoded protocol details: `2000` bitmask, `2050` look-ahead, `2051` schedules, `2070` clock, `2071` holiday, official `c94b` / `ccf7` / `ca46` / `c54b` enums, known and unknown IDs |
| `docs/error-codes.md` | Indoor and outdoor error codes and the 931 inverter sub-codes (from the R32 installation manual) |
| `ebusd/` | Extra ebusd message definitions on top of `ariston.csv` (read + a few writes) |
| `decoder/` | `bn.py`, a passive BridgeNet decoder. It follows the ebusd raw log, decodes broadcast frames and schedules, and publishes them to Home Assistant over MQTT discovery. It never sends anything on the bus. |
| `homeassistant/` | Lovelace schedule card, scripts and automations (schedule compare/send, holiday, thermal cleanse, non-admin write bridge) |
| `tools/` | Daily raw-log archive script |

## Hardware

- eBUS Shield C6 on the Nimbus **EBUS2 B/T** terminals, in parallel with Sensys and the Wi-Fi gateway. No other wiring changed.
- ebusd in Docker on a small VM, with `--lograwdata` writing the raw log to a file (the decoder reads this file).
- Mosquitto + Home Assistant MQTT integration with discovery.

## How it fits together

```
Nimbus bus ──> ebusd ──> MQTT (ebusd/...)          standard ebusd messages (ariston.csv + ebusd/*.csv)
                  └──> raw log ──> bn.py ──> MQTT (nimbus_bn/...)   broadcasts, schedules, clock, status
Home Assistant <── MQTT discovery
Home Assistant ──> MQTT ebusd/<circuit>/<msg>/set ──> ebusd ──> bus     (writes, only via scripts)
```

## What works locally (tested on site)

Each write below was tested with the Sensys checked on site, and every value was restored afterwards.

| Function | How |
|---|---|
| DHW comfort / reduced temperature, comfort mode, boost | ebusd write messages |
| Zone 1 mode and temperature | ebusd write messages |
| Holiday on / off | `2071` (`ebusd/energymgr/holiday_set/set`) |
| Thermal cleanse start time | `7e2b` via `2020` |
| DHW and buffer weekly schedules | `2051` from a Home Assistant `schedule` helper (compare + send scripts) |
| System pressure, error history, energy counters | ebusd reads |
| Heat pump status (`c94b`), Sensys clock offset, current schedule level | `bn.py` (passive) |

## Home Assistant notes

- `mqtt.publish` is admin-only in Home Assistant. For non-admin users, controls fire an event (`nimbus_ebus_write`), and one automation publishes it after checking a topic whitelist (`homeassistant/automations/nimbus_automations.yaml`).
- `schedule.get_schedule` returns `23:59:59.999999` for an end of 24:00; the compare script handles that.
- The schedule card UI text is in Latvian. The labels are near the top of the file and are easy to translate.

## Open questions

See issue [#57](https://github.com/wrongisthenewright/ebusd-configuration-ariston-bridgenet/issues/57) and the end of `docs/protocol-notes.md`:
- `2050` record numbers;
- `2050` slot codes `10` / `11`;
- the meaning of `4bfd`;
- `c5f8` / `c6f8` / `c3f8`, `d3f9`, `cc9a`.

Contributions and bus dumps from other Nimbus units are welcome.

## License

MIT
