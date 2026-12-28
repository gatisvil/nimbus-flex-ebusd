# nimbus-flex-ebusd

Local, cloud-free monitoring and control of an **Ariston Nimbus Flex 80 S NET R32** heat pump over eBUS (BridgeNet), with ebusd, MQTT and Home Assistant.

Builds on the public BridgeNet work listed under [Sources and credits](#sources-and-credits), above all [wrongisthenewright/ebusd-configuration-ariston-bridgenet](https://github.com/wrongisthenewright/ebusd-configuration-ariston-bridgenet). Many thanks to all of them, and to everyone who posted bus dumps in their issues.

> ⚠️ **Disclaimer.** Everything here is from one installation. Writing to the bus changes the settings of your heat pump. Use it at your own risk.
> - Read the current value before you write.
> - Stay within the limits the unit reports, and keep the old value so you can restore it.
> - Never change compressor, defrost, protection or service parameters.

## What is here

| Folder | Content |
|---|---|
| `docs/registers.md`, `registers/registers.csv` | Register reference: every ID seen on this bus (778), each marked confirmed / hypothesis / unknown / unsupported / artefact with the evidence, Sensys menu, scale, value lists, writability and cross-references to other projects |
| `docs/protocol-notes.md` | Decoded protocol details: `2000` bitmask, `2050` look-ahead, `2051` schedules, `2070` clock, `2071` holiday, how an ID is built, official `c94b` / `ccf7` / `ca46` / `c54b` enums, backup heater stages and energy, known and unknown IDs |
| `docs/error-codes.md` | Indoor and outdoor error codes and the 931 inverter sub-codes (from the R32 installation manual) |
| `docs/backup-heater-analysis.md` | When and why the backup heater switches on (Sensys 1.3.x), from the raw log |
| `docs/home-assistant-integration.md` | Setup, entities, controls and migration for the integration |
| `ebusd/` | Extra ebusd message definitions on top of `ariston.csv` (read + a few writes) |
| `decoder/` | `bn.py`, a passive BridgeNet decoder. It follows the ebusd raw log, decodes broadcast frames and schedules, and publishes them under `nimbus_bn/...` on MQTT (with Home Assistant MQTT discovery unless `BN_HA_DISCOVERY=0`). It never sends anything on the bus. |
| `custom_components/nimbus_flex/` | Home Assistant integration (Marketplace / HACS): about 250 ready-made entities from the ebusd and decoder MQTT topics, optional controls for the tested writes, weekly schedule sync with a bundled schedule card, Sensys clock sync, English and Latvian names. See `docs/home-assistant-integration.md` |
| `homeassistant/` | Legacy, kept for reference: the YAML scripts, automations and schedule card used before the integration (schedule compare/send, holiday, thermal cleanse, Sensys clock sync, non-admin write bridge). The integration replaces all of them. |
| `tools/` | Daily raw-log archive script; `registers_to_mqtt.py` (register reference → MQTT for a searchable Home Assistant card); `heater_analysis.py` (backup heater analysis); generators for the integration's texts |

## Hardware

- eBUS Shield C6 on the Nimbus **EBUS2 B/T** terminals, in parallel with Sensys and the Wi-Fi gateway. No other wiring changed.
- ebusd in Docker on a small VM, with `--lograwdata` writing the raw log to a file (the decoder reads this file).
- Mosquitto + the Home Assistant MQTT integration. With the `nimbus_flex` integration, MQTT discovery from ebusd and the decoder is not needed.

## How it fits together

```
Nimbus bus ──> ebusd ──> MQTT (ebusd/...)          standard ebusd messages (ariston.csv + ebusd/*.csv)
                  └──> raw log ──> bn.py ──> MQTT (nimbus_bn/...)   broadcasts, schedules, clock, status
Home Assistant (nimbus_flex) <── MQTT ebusd/... + nimbus_bn/...       entities
Home Assistant (nimbus_flex) ──> MQTT ebusd/<circuit>/<msg>/set ──> ebusd ──> bus   (writes, only if enabled)
```

## What works locally (tested on site)

Each write below was tested with the Sensys checked on site, and every value was restored afterwards.

| Function | How |
|---|---|
| DHW comfort / reduced temperature, comfort mode, boost | ebusd write messages |
| Zone 1 mode and temperature | ebusd write messages |
| Holiday on / off | `2071` (`ebusd/energymgr/holiday_set/set`) |
| Quiet mode on / off and its time window | ebusd write messages |
| Gateway Wi-Fi on / off | `0921` via `2020` to the gateway (left off on purpose on this unit) |
| Thermal cleanse start time | `7e2b` via `2020` |
| DHW and buffer weekly schedules | `2051` from a Home Assistant `schedule` helper (`nimbus_flex.sync_schedule` action and the bundled card) |
| Sensys clock | `2070` (`ebusd/energymgr/clock_set/set`); worked with Sensys 19.0.3 Internet time **off** (11.12.2026). Since mid-December this unit's Sensys takes the time and reverts within a second, cause still open; see `docs/protocol-notes.md` |
| System pressure, error history, energy counters | ebusd reads |
| Heat pump status (`c94b`), Sensys clock offset, current schedule level | `bn.py` (passive) |

## Home Assistant notes

- **Install:** on Home Assistant 2026.11 or later, Settings → Marketplace → *Add from link* → `https://github.com/gatisvil/nimbus-flex-ebusd`. On older versions, HACS → *Custom repositories* → the same URL, type *Integration*. Setup, entity list and migration from MQTT discovery entities: `docs/home-assistant-integration.md`.
- The integration only reads until **Enable writes** is turned on in its options. Writes are rate-limited, stay within the limits the unit reports and are checked against the energy manager's confirmation.
- Entity names follow the Home Assistant language (English or Latvian). The decoder's MQTT texts are English; `decoder/README.md` describes an optional `labels_local.json` overlay for your own language.
- Moving from MQTT discovery entities: give the new entity the old entity ID (entity settings → *Entity ID*) where long-term history matters, such as the energy counters in the Energy dashboard. The recorder statistics stay under the entity ID, so the series continues.

## Open questions

See issue [#57](https://github.com/wrongisthenewright/ebusd-configuration-ariston-bridgenet/issues/57) and the end of `docs/protocol-notes.md`:
- `2050` record numbers;
- `2050` slot codes `10` / `11`;
- `c5f8` / `c6f8` / `c3f8`, `d3f9`, `cc9a`;
- the `2070` flag byte in summer time (does Sensys switch DST by itself with Internet time off?);
- why Sensys has reverted `2070` clock writes since mid-December 2026, even with Internet time off.

Contributions and bus dumps from other Nimbus units are welcome.

## Sources and credits

Nothing here is copied from the projects below; they were used as references and cross-checks. The register reference lists, per ID, which of them name it (`cross_refs` column in `registers/registers.csv`).

**Software**

| Source | Used for |
|---|---|
| [john30/ebusd](https://github.com/john30/ebusd) | The eBUS daemon itself: bus access, raw log, MQTT |
| [john30/ebusd-configuration](https://github.com/john30/ebusd-configuration) | CSV message format |

**BridgeNet / Ariston configurations and research**

| Source | Used for |
|---|---|
| [wrongisthenewright/ebusd-configuration-ariston-bridgenet](https://github.com/wrongisthenewright/ebusd-configuration-ariston-bridgenet) | Base `ariston.csv`, register names, and the issues with real bus data: [#31](https://github.com/wrongisthenewright/ebusd-configuration-ariston-bridgenet/issues/31), [#35](https://github.com/wrongisthenewright/ebusd-configuration-ariston-bridgenet/issues/35), [#37](https://github.com/wrongisthenewright/ebusd-configuration-ariston-bridgenet/issues/37), [#46](https://github.com/wrongisthenewright/ebusd-configuration-ariston-bridgenet/issues/46), [#57](https://github.com/wrongisthenewright/ebusd-configuration-ariston-bridgenet/issues/57) |
| [claytonn73/ariston-nimbus-ebusd](https://github.com/claytonn73/ariston-nimbus-ebusd) | Nimbus register list and field types |
| [koszoaron/ebusd-ariston-nimbus](https://github.com/koszoaron/ebusd-ariston-nimbus) | Another Nimbus: register catalogue with status and Sensys menus, observed values, protocol notes |
| [neske/ariston-nimbus-ebusd](https://github.com/neske/ariston-nimbus-ebusd) | Nimbus register documentation, energy counters |
| [tweetgeek/ebusd-configuration-ariston-nimbus](https://github.com/tweetgeek/ebusd-configuration-ariston-nimbus) | Nimbus ebusd configuration |
| [ysard/ebusd_configuration_chaffoteaux_bridgenet](https://github.com/ysard/ebusd_configuration_chaffoteaux_bridgenet) | Chaffoteaux (same BridgeNet family): register names, value lists, issues [#3](https://github.com/ysard/ebusd_configuration_chaffoteaux_bridgenet/issues/3) and [#4](https://github.com/ysard/ebusd_configuration_chaffoteaux_bridgenet/issues/4) |
| [hesselonline/atag-ebusd](https://github.com/hesselonline/atag-ebusd) | Register names (via koszoaron's cross-references) |

**Related projects** (not used directly, useful for others): [komw/ariston-bus-bridgenet-ebusd](https://github.com/komw/ariston-bus-bridgenet-ebusd), [Syax89/Ariston-Cares-S-Ebusd](https://github.com/Syax89/Ariston-Cares-S-Ebusd), [phateks/EBusD-ClasONE-card](https://github.com/phateks/EBusD-ClasONE-card).

**Manufacturer documentation**

- Ariston Nimbus Plus S NET R32 installation and technical manual: parameter table (menus 1–20), error codes, inverter sub-codes, terminal descriptions.
- Nimbus Flex addendum (ref. 3319671): Flex-specific parameters and DHW tank errors.

**Own observations on this installation**

- Continuous ebusd raw log since 15.11.2026, archived daily; all register statistics come from it.
- Photos of every Sensys menu, matched value by value against the bus.
- Write tests at the unit, with every value restored afterwards.
- Hourly comparison of the energy counters with the house electricity meter.

## License

MIT
