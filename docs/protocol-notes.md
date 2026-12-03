# BridgeNet protocol notes – Ariston Nimbus Flex 80 S NET R32

These are notes from about three weeks of passive logging (from 15.11.2026) on one installation. The unit has:
- Sensys HD built in, Ariston Wi-Fi gateway (FW 104.115.28B);
- 561 l buffer, separate 200 l DHW tank, underfloor heating through Wavin Sentio (TA input);
- zone 1 only.

Values marked *observed* come from this unit only. Other firmware can differ; see the comparison with other units at the end.

## Bus addresses

| Master / slave | Device |
|---|---|
| 10 / 15 | Sensys HD (system interface) |
| 13 / 18 | Energy manager (indoor module PCB) |
| — / 1e | Outdoor unit (TDM) |
| 03 | TDM master side (bus scan answers with 1e) |
| 7f / 84 | Ariston Wi-Fi gateway |
| 31 / 36 | ebusd |
| 00 | Bus scan (`203a`/`203b`), not a device |

Do not use 7f or 10 as the ebusd master address.

## Commands

| PBSB | Meaning |
|---|---|
| `2000` | read value(s) |
| `2001` | read value with min/max |
| `2002` | info / error history |
| `200e` | broadcast: `[ID][value][min][max]` |
| `200f` | broadcast: status values |
| `2010` | broadcast: notify value change |
| `2020` | write (broadcast from the master that changes the value) |
| `2050` | time-program look-ahead (see below) |
| `2051` | time program (weekly schedule) |
| `2070` | date/time from Sensys |
| `2071` | holiday |
| `2073` | gateway counter (ignore) |
| `203a`/`203b` | bus scan / reply |

### First byte of a `2000` reply is a bitmask

When `2000` asks for several IDs, the reply starts with one bitmask byte, and the values follow in request order:
- `01` = one ID answered;
- `03` = two;
- `0f` = four.

This is the byte that other configs skip with `IGN:1` / `IGN:2`.

```
7f18 2000 02 c94b                 -> 01 | 02
1084 2000 08 cc4b d140 c89c cc9a  -> 0f | 08 01 00 00    cc4b=8 cloud_connected, d140=1, c89c=0, cc9a=0
1018 2000 08 c94b d140 4bfd 4cfd  -> 0f | 02 ff 0a00 0000
```

## `2050` – program look-ahead (Sensys, every ~7 s)

```
10fe2050 0b  [A][B][K][S][M] 00 00 00 00 00 00
```

- **M** = operating mode:
  - `00` winter (heating + DHW);
  - `04` summer;
  - `06` cooling only;
  - `08` off;
  - `0c` heating only.
- **K** = record number, 16 values: `01–06, 08, 09–0f, 11, 12` (`07` and `10` never seen).
- **S** = rotating counter `00–0e`; it does not change the content.
- **A B** = 2-hour look-ahead of a time program: 8 slots of 15 min, 2 bits each.
  - `01` = comfort, `00` = not comfort.
  - Slot order: B from MSB to LSB (now … +45 min), then A from MSB to LSB (+1 h … +1 h 45 min).
  - **K = 08 is the DHW program.** With DHW comfort 13:00–20:00:

| time | A B | comfort slots |
|---|---|---|
| 11:15 | 01 00 | 1 |
| 11:45 | 15 00 | 3 |
| 12:15 | 55 01 | 5 |
| 12:45 | 55 15 | 7 |
| 13:15 | 55 55 | 8 |
| 18:15 | 54 55 | 7 |
| 19:15 | 00 54 | 3 |
| 20:15 | 00 00 | 0 |

All other K are always `55 55` here: buffer and Z1 programs are comfort 24 h. **Open:** the meaning of the other K values, and of slot codes `10` / `11`.

## `2051` – weekly time program

```
QQ fe 2051 0e [slot][prog][12 bytes]
slot = (half << 4) | day      day: 0 = Sunday … 6 = Saturday, half: 0 = 00:00–11:59, 1 = 12:00–23:59
```

- Each byte holds two half-hours, low nibble first.
- Nibble `5` = comfort, `0` = reduced/off.
- Programs: `01` Z1, `07` DHW, `0f` buffer.
- Sensys accepts a `2051` broadcast from ebusd and shows the new schedule.

## `2070` – date and time (Sensys)

```
10fe2070 07 [min][hour][day][month][weekday][yy][01]
```

*Observed:* the Sensys clock drifts about +11 s/day. With "Internet time" on, it was corrected only rarely (once in the first 10 days, a jump of about −190 s).

## `2071` – holiday

```
[mode][min][hour][day][month][yy][x]
```

ebusd write payload: `away;<min>;<hour>;<day>;<month>;<yy>;0`.

## `c94b` – energy manager status (read by Sensys from 18)

Raw byte, **hex**. Compared with ebusd heat-pump mode:

| c94b | observed meaning | enum in claytonn73 config |
|---|---|---|
| `00` | stand-by, no demand | 0 standby |
| `02` | space heating, compressor running | 2 heating_cycle |
| `04` | DHW heating (schedule start, boost) | 4 dhw_cycle |
| `14` | DHW requested at DHW schedule start, before DHW heating starts | 20 buffer_heating_and_dhw |
| `16` | heating demand present, compressor stopped (most stand-by time) | 22 buffer_heating |

Defrost does not change `c94b`. Different firmware uses different numbers. On wrongisthenewright's unit, heating is `02`; on a Nimbus M70, heating is 22.

## `4bfd` (read together with `c94b`)

2 bytes, unsigned little-endian. claytonn73 types it as minutes; the meaning is unknown.

*Observed:*
- 10 most of the time;
- 11 a few hours a day, mostly during night heating;
- 15 during every DHW boost, and once for 35 min of cold-night heating.

Other units: 0 on Elco Aerotop, 42 on Nimbus Plus 150 S.

## Known IDs (this unit)

| ID | Meaning | Value here |
|---|---|---|
| `712b` | thermal cleanse frequency (Sensys 1.9.8) | 28860 (range 1440–28860; Sensys shows 30 d) |
| `7e2b` | thermal cleanse start time (1.9.7) | `[min][hour]` |
| `ca2a` | thermal cleanse max duration, h | 6 |
| `c028` | DHW comfort function | 1 = timed |
| `7547` | system pressure ×0.1 bar | 12 |
| `d140` | configuration change counter (each device) | 255 on 18 |
| `0591` / `0691` | Z5 / Z6 heat request | 0 |
| `2073` | gateway counter | rotating |
| `c5f8`/`c6f8`/`c3f8`, `d3f9`, `4eda–51da`, `cc9a` | unknown, constant here | — |

## Comparison with other units

- [wrongisthenewright/ebusd-configuration-ariston-bridgenet](https://github.com/wrongisthenewright/ebusd-configuration-ariston-bridgenet): the base config. Issues #39 (Elco Aerotop Mono), #42 (Nimbus Plus 150 S, Nimbus M70), #57 (this unit).
- [claytonn73/ariston-nimbus-ebusd](https://github.com/claytonn73/ariston-nimbus-ebusd): Nimbus Pocket M, many named IDs.
- [ysard/ebusd_configuration_chaffoteaux_bridgenet](https://github.com/ysard/ebusd_configuration_chaffoteaux_bridgenet): timer program protocol.
