# BridgeNet protocol notes – Ariston Nimbus Flex 80 S NET R32

These are notes from passive logging since 15.11.2026 (updated 30.12.2026) on one installation. The unit has:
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
| 03 | TDM master side (announces `1e` with `203b`) |
| 7f / 84 | Ariston Wi-Fi gateway |
| 31 / 36 | ebusd |
| 00 | `203a` every 10 s, and the bus scans of a re-initialisation; not a device |
| f7 / fc | not on this unit; on the 3-zone Compact (below) a device that broadcasts `1191`–`1391`, maybe a zone module. Our Sensys sometimes asks `fc` and gets no reply |

### Room unit addresses (zones)

Room units (Sensys, Cube) take a fixed address for their zone. lvitya586/NetBridge lists these slots, and a 10-minute log from a Nimbus Compact 120 M NET R32 with Sensys HD, two Cubes and three zones (posted in [NetBridge issue #1](https://github.com/lvitya586/NetBridge/issues/1), 28.12.2026; called "the 3-zone Compact" below) shows them in use:

| Zone | Master / slave | 3-zone Compact | This unit |
|---|---|---|---|
| none (system interface) | `10` / `15` | — | Sensys |
| 1 | `70` / `75` | Sensys | — (the gateway stands in) |
| 2 | `f0` / `f5` | Cube | — |
| 3 | `01` / `06` | Cube | — |
| 4 | `11` / `16` | — (the gateway stands in) | — |
| 5 | `31` / `36` | — | ebusd uses this address |
| 6 | `71` / `76` | — | — |

Every device announces its own slave address with `fe 203b` every 5 minutes (here too: `03` → `1e`, `10` → `15`, `13` → `18`, `7f` → `84`). Every room unit announces its zone with `fe 2073` every 60 s, broadcasts its zone's room temperature (`7118` / `7218` / `7318`, every 2 min) and zone flag (`0990` … `0e90`), and asks the energy manager for its zone's active level (`c294` / `c394`). For a zone without a room unit, the gateway sends `2073`, `0990` … `0e90` and `2038` instead: on the 3-zone Compact for zones 4–6, on this unit for all six, because the Sensys here sits at `10` without a zone. That is also why no room temperature is broadcast here. The Sensys of a Nimbus FS 80 S ([issue #23](https://github.com/gatisvil/nimbus-flex-ebusd/issues/23)) is at `70` as well. NetBridge's object model uses the same instance numbering: zone n sits either in the second byte (groups `71`–`76`, `79`–`7e`, `81`–`86`) or in the first byte (`0990`…, `0191`…, `c194`…, `6996`…, `6197`…), see its [2038 reference](https://github.com/lvitya586/NetBridge/blob/master/docs/protocol/2038.md).

The ebusd default address `31` is the zone 5 room unit slot. Whether that matters is not known: here, reads of `1e` from `31` triggered re-initialisations and other reads from `31` did not (see [Polling safety](#polling-safety-reads-of-1e-that-trigger-a-bus-re-scan)). The ebusd of the 3-zone Compact only listened.

Do not use `7f` or `10` as the ebusd master address. When choosing a different one, avoid the room unit slots above as well.

## How an ID is built

The two bytes of an ID are not arbitrary. The scheme comes from an Italian thesis quoted in [discussion #60](https://github.com/wrongisthenewright/ebusd-configuration-ariston-bridgenet/discussions/60); we checked it against the 711 IDs in [`registers.csv`](../registers/registers.csv) that are not decoder artefacts. For an ID `abcd`:

- first byte `ab` = data type **T** (top 3 bits) + parameter number **O** (low 5 bits);
- second byte `cd` = group **D** (high nibble) / **G** (low nibble).

| T | First byte | Width | Holds | IDs here |
|---|---|---|---|---|
| 0 | `00`–`1f` | 1 byte | flags, on/off states | 134 |
| 1 | `20`–`3f` | 1 byte (assumed) | almost unused | 2 |
| 2 | `40`–`5f` | 2 bytes, unsigned | counters: hours, kWh | 54 |
| 3 | `60`–`7f` | 2 bytes, signed | analog values: °C, bar, rpm, kW | 241 |
| 4, 5, 7 | `80`–`bf`, `e0`–`ff` | – | never answered here | 23 |
| 6 | `c0`–`df` | 1 byte | enums and settings | 257 |

So the type and width of an unknown ID are known before its meaning. For example, `489d` is T2, an unsigned value, and turned out not to be a temperature: its first byte is the Sensys relative humidity. There are exceptions in use: the `[minute][hour]` times `692b`, `6a2b` and `7e2b` are T3.

Known groups (D/G as the second byte):

| Second byte | Group |
|---|---|
| `71`–`76` | zone 1–6 values |
| `79`–`7e` | zone 1–6 settings |
| `81`–`86` | zone 1–6 settings (ranges, on/off) |
| `10` | heat pump temperatures |
| `4f` | heat pump unit sensors |
| `26` | DHW temperatures and thresholds |
| `9e` | buffer temperatures |
| `d1` | hour counters |
| `d9`, `da` | energy counters |

The same parameter has the same O in every zone: `6271` / `6272` / `6273` are the comfort temperatures of zones 1 / 2 / 3, and `6274` … `6276` those of zones 4–6, which this unit does not use. Some families carry the zone in the first byte instead (`0191` … `0691`, `6197` … `6697`, `c194` … `c694`). The [zone families](registers.md#zone-families-energy-manager) table lists every family seen here; the zone 4–6 members were named from it (30.12.2026), checked against the defaults in the installer manual's parameter table and against claytonn73/ariston-nimbus-ebusd `zone1.csv` … `zone6.csv`.

## Finding the ID behind a menu setting without sending anything

Sensys re-reads the open menu page every ~7 s with `2001`, and the reply holds value, minimum and maximum. So the raw log is enough:

1. Open the menu on Sensys and wait about 30 s.
2. Change one value and note the time.
3. Compare the last value of every ID before that moment with the first value after it, and skip IDs that change all the time.

Example, 18.12.2026 06:14, Sensys 1.3.0 changed from 0 to 1: only `1488` (0 → 1) and the revision counter `42f7` (N 08 → 09) fit, and the `2001` reads around it give the whole menu: `1488` = 1.3.0, `dd28` = 1.3.1, `c728` = 1.3.2, `da8d` = 1.3.3, `6f8c` = 1.3.4, `708c` = 1.3.5.

## Commands

| PBSB | Meaning |
|---|---|
| `2000` | read value(s) |
| `2001` | read value with min/max |
| `2002` | info / error history |
| `2004` | error broadcast: error appears / clears (see below) |
| `200e` | broadcast: `[ID][value][min][max]` |
| `200f` | broadcast: status values |
| `2010` | broadcast: notify value change |
| `2020` | write (broadcast from the master that changes the value) |
| `2050` | time-program look-ahead (see below) |
| `2051` | time program (weekly schedule) |
| `2070` | date/time (Sensys accepts it from the gateway `7f`, and from any master when Internet time is off; see below) |
| `2071` | holiday |
| `2073` | zone temperature override (temp, until time/date, zone); see below |
| `2038` | structural and role records (see below) |
| `203a` / `203b` | heartbeat and bus scan from `00` / each device announces its own slave address every 5 min |

### First byte of a `2000` reply is a bitmask

When `2000` asks for several IDs, the reply starts with one bitmask byte, and the values follow in request order:
- `01` = one ID answered;
- `03` = two;
- `0f` = four.

This is the byte that other configs skip with `IGN:1` / `IGN:2`. The repo owner describes it as the number of returned parameters encoded as 2^n − 1 (`01`, `03`, `07`, `0f`; #57). In two days of logs here (09–10.12.2026, ~80 000 replies) every mask was `00`, `01`, `03`, `07` or `0f`: unsupported IDs only ever showed up as a whole reply with mask `00`, never as a gap such as `0b`. So the bitmask and the count readings cannot be told apart on this bus.

```
7f18 2000 02 c94b                 -> 01 | 02
1084 2000 08 cc4b d140 c89c cc9a  -> 0f | 08 01 00 00    cc4b=8 cloud_connected, d140=1, c89c=0, cc9a=0
1018 2000 08 c94b d140 4bfd 4cfd  -> 0f | 02 ff 0a00 0000
```

## `2050` – program look-ahead (Sensys, every ~7 s)

```
10fe2050 0b  [A][B][K][S][M] 00 00 00 00 00 00
```

- **M** = always `00` here. An earlier report (#42) read it as the operating mode, but a Nimbus M70 owner tested all modes and a live switch: it stays `00` (#57). The mode is set and read with the flags `0120` (heating), `0220` (DHW) and `0f23` (cooling).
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

All other K are always `55 55` here: buffer and Z1 programs are comfort 24 h.

On the 3-zone Compact (log 00:08–00:18) K `01`–`03` were `00 00` (not comfort) while all other K were `55 55`, and K `08` changed to `54 55` at 00:17 (DHW comfort ending at about 02:00). So K `01`–`03` are most likely the zone 1–3 heating programs. Its Sensys (`70`) sends the same 16 K values and the same S counter.

**Open:** the meaning of the other K values, and of slot codes `10` / `11`.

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

**How the time is set.** On 24.11.2026 22:29:54 the Light Gateway (master `7f`) sent

```
7ffe2070 07 1d 16 18 0b 02 1a 01      = 22:29, 24.11.(20)26, Tuesday (Mon = 1), flag 01
```

and 0.1 s later Sensys started broadcasting the same time (offset went from +127 s to −54 s). There are no seconds in the frame; Sensys starts the new minute at :00 when it receives it. Sensys adopted the time from the gateway.

**Setting it from ebusd works when Internet time is off (11.12.2026).** Sensys ignores a clock frame from ebusd while Sensys menu 19.0.3 "Internet time" is on, and accepts it once that setting is off. The setting lives in the gateway as ID `1421` (Sensys writes `10 84 2020 03 1421 00` when it is switched off). The gateway's Wi-Fi switch (19.0.0, `0921`) makes no difference.

| Date | Internet time (`1421`) | Wi-Fi (`0921`) | Frame from ebusd `31` | Result |
|---|---|---|---|---|
| 09.12. 17:10:00 | on | on | `31fe2070 07 0a 11 09 0c 03 1a 01` (broadcast) | Sensys echoed it, 0.5 s later back to its own time |
| 09.12. 19:42:00 | on | on | `31 15 2070 07 …` (directly to Sensys) | ACK, time ignored |
| 11.12. 16:22:00 | **off** | off | `31fe2070 07 1b 10 0b 0c 04 1a 01` (16:27, deliberately +5 min, weekday wrong) | **accepted**: Sensys broadcast 16:27 with weekday corrected to `05`, kept it |
| 11.12. 16:23:00 | off | off | `31fe2070 07 17 10 0b 0c 05 1a 01` (16:23) | accepted |
| 11.12. 16:27:00 / 16:28:00 | off | **on** | +5 min, then the correct time | both accepted |

**Open (since about 15.12.2026): Sensys no longer keeps the time from ebusd.** The gateway still answers Sensys with `1421 = 00` (Internet time off; before 11.12. it was `01`), but:

- A frame with the same minute as Sensys shows is ignored. The nightly sync at 03:00:00 never had an effect, because Sensys, running a few seconds fast, already showed 03:00 (12.12., 13.12., 17.12., 18.12.).
- A frame with a different minute is echoed by Sensys and dropped about 0.7 s later, as with Internet time on (15.12. 03:00, 18.12. 15:26, 20.12. 09:35 with weekday `00`). A frame with weekday `07` for Sunday (20.12. 09:32) was not even echoed.

- Switching 19.0.3 on and off again (20.12., bus showed `1421` = 00 → 01 → 00) did not help. In the retest at 16:45:00 Sensys echoed the frame at .300 s and was back on its own time at .788 s; the only frames in between were a `31 → 18` query and `7f 2010`, so no other master sends `2070`: Sensys itself reverts.
- 21.12.: the integration's clock button sent the time at 21:51:00, 21:53:00 and 21:55:00 (offset +71 s). Each time the decoder offset went to 0 for about a second and then back.

The Ariston service visit on 14.12. is the first suspect. With the time not taken, Sensys drifts about +11 s/day, so for now the clock is corrected by hand in the Sensys menu.

ebusd definition: `clock_set` in [`ebusd/nimbus_local.csv`](../ebusd/nimbus_local.csv) (`minute;hour;day;month;weekday;yy;flag`, weekday Mon = 1 … Sat = 6, Sun = 0 as Sensys broadcasts it). Send it exactly at `hh:mm:00`: there is no seconds field and Sensys starts the minute at :00 when it receives the frame. At :00 the bus is often busy and the first try can fail with `arbitration lost`; retrying within a second or two is fine. The `nimbus_flex` integration does this (button and optional nightly sync, see [`home-assistant-integration.md`](home-assistant-integration.md#sensys-clock)); the older automation `nimbus_sensys_clock_sync` is in [`homeassistant/automations/nimbus_automations.yaml`](../homeassistant/automations/nimbus_automations.yaml).

Background: with Internet time on, the clock was corrected only rarely even while the gateway was online (once in the first 10 days), and not at all after the gateway lost internet access, so it drifted about +11 s/day.

**Setting the time by hand** (Sensys menu Date & Time): Sensys broadcasts the new time immediately, outside its 20 s cycle, then continues every 20 s. While the Date & Time screen is open, Sensys sends three broadcast reads `10 fe 2001 02 0520` (no answer; `0520` on the energy manager is 1.0.6 Thermoregulation, so the meaning here is unclear). The seconds restart at 0 when the minute is confirmed, so press OK exactly when the minute changes.

Last byte: `01` here (winter), also from the gateway. koszoaron's capture (October, summer time) shows a constant `0x11`, so bit 4 is probably DST. To be confirmed at the end of March. The integration's clock button and the older automation always send `01`.

## `2004` – error broadcast

Sent to `fe` by the device that has the error. Here only the heat pump (`03`) has sent it so far: 931 on 18.11. and 08.12.2026 (archive from 15.11.2026). Format with a 2-byte code:

```
03 fe 2004 06 ff 00 [02 = active / 00 = cleared] [code, 2 bytes LE] 1e
```

The last byte is the sender's slave address as announced with `203b` (`03` → `1e`). It is not the master address + 5: `08` is not used on this bus. The cleared frame has the same length.

| Code bytes | Error |
|---|---|
| `0808` | 931 |
| `0807` | 910 |
| `07eb` | 9E4 |
| `0801` | 926 |
| `081c` | 2P3 |

1-byte codes (`a5` = 924, `9e` = 923, `74` = 970, `8e` = 2P7, `8f` = 938) are known from the energy manager's `2002` history; no 1-byte broadcast has been seen here yet. lvitya586/NetBridge describes that form from a Chaffoteaux boiler in its [2002/2004 reference](https://github.com/lvitya586/NetBridge/blob/master/docs/protocol/2002-2004.md): `[code] [flags] 00 …`, with `02` in the flag byte while the error is active. In the 2-byte form above, the flag is the third byte and the second byte stays `00`.

Timing: the active frame repeats every 10 s while the error lasts. The cleared frame repeats every 10 s for 2 minutes, then every 2 minutes until about an hour after clearing (40–41 frames). Example, 08.12.2026: 931 active 05:55:06, cleared 05:57:07 (121 s), last cleared frame 06:55:59. The standard `ariston.csv` 2004 line decodes only the 1-byte form; `decoder/bn.py` handles both and publishes `nimbus_bn/casted_error`.


## `2002` – error history

Read with `2002 03 04 [slot] 00` (slots 0–9) from the heat pump `1e` or the energy manager `18`. Sensys sends the same requests when its error history menu is open (all ten slots in a row). Slot 0 is the newest entry: each new error moves every entry down one slot, and slot 9 drops out.

Reply, 11 bytes: `[code8] 00 [code16, 2 bytes LE] [YY MM DD hh mm] 00 [x]`. `ff` in the first byte means the 16-bit code is used; with a 1-byte code, code16 is `0000`. `ff ff ff ff ff` = no date stored. The last byte is constant per device (`15` from `1e`, `0e` from `18`); its meaning is unknown.

```
311e2002 03 04 01 00 -> 0b ff 00 0808 1a 0b 12 02 39 00 15     931, 26-11-18 02:57
311e2002 03 04 02 00 -> 0b ff 00 eb07 ff ff ff ff ff 00 15     9E4, no date
31182002 03 04 01 00 -> 0b 9e 00 0000 19 0c 0f 0e 11 00 0e     923, 25-12-15 14:17
```

The 16-bit codes are the same bytes as in the `2004` broadcast. The stored time of both 931 events (02:57, 05:56) falls inside the active period seen on the bus.

*Observed:* the 9E4 entries never carry a date, like slot 0 on the Compact M 70M. Other first bytes: `2002 03 00 00 00` returns a 16-byte record with the board version (read by Sensys, and by the gateway every ~25 min); `2002 03 0a 00 00` has been polled by the gateway every ~11 min since 14.12.2026 and has always had an empty reply; `2002 03 08 01 00` (read by Sensys) returns a 14-byte record, not decoded. Polled by `ebusd/nimbus_local.csv` (`error_hist_*`).

## `2020` writes: broadcast (`fe`) or direct to the energy manager (`18`)

Most setpoints are written as a broadcast `fe 2020 [ID] [value]`, like Sensys does, and the energy manager confirms with `13 fe 2010 [ID] [value]` (e.g. thermal cleanse start `7e2b`, DHW setpoints).

Some IDs are **ignored** when broadcast and must be sent **master-slave to the energy manager (`18`)**. Tested on 09.12.2026 with the quiet mode start time `692b` (Sensys 1.12.3, `[minute][hour]`):

| Frame | Result |
|---|---|
| `31 fe 2020 04 692b 0f 16` (22:15, broadcast) | no confirmation, Sensys still showed 22:00 |
| `31 18 2020 04 692b 0f 16` (22:15, to `18`) | ACK + empty reply; 4 s later `13 18 2010 04 692b 0f 16`; Sensys 1.12.3 and HA showed 22:15 |
| `31 18 2020 04 692b 00 16` (22:00, to `18`) | same confirmation; restored, Sensys 22:00 |

The Light Gateway also reads these IDs directly from `18` (`7f 18 2001 02 692b`). Rule of thumb: if a `fe 2020` write gets no `2010` confirmation, try `18 2020`. `6a2b` (quiet mode end, Sensys 1.12.4) behaves the same: tested the same evening, `31 18 2020 04 6a2b 0f 06` (06:15) was confirmed with `13 18 2010 04 6a2b 0f 06` and shown on Sensys, then restored to 06:00 the same way. (The setting on this unit is 06:15 since 18.12.2026 at the latest.)

A write can fail with `ERR: arbitration lost` when another master starts at the same moment; nothing reaches the device, so it is safe to resend once after a few seconds.

The heat pump (TDM) main software version (Sensys menu 13.12.0 "SW Version main", under 13 Heat Pump TDM) on this unit is 21.01.192.

## `2073` – zone temperature override

Explained by the repo owner in #57: when the Sensys knob is turned during heating, Sensys asks for a temperature and an end time, and the override is broadcast as

```
fe 2073 09 [temp ×10 UCH] [time 3 B] [date 3 B] [zone 2 B]     e.g. d7 = 21.5 °C
```

When no override is active the frame is broadcast with zeros. On this unit it comes from the gateway (`7f fe 2073 09 00 000000 000000 00 0N`), and the last byte rotates 01 → 06 (~67 frames each per day), i.e. "no override" for zones 1–6 in turn. A real override frame has not been captured here yet.

On the 3-zone Compact each room unit sends the frame for its own zone every 60 s (Sensys `70` → zone 1, Cubes `f0` / `01` → zones 2 / 3), and the gateway only for zones 4–6. Here the Sensys (`10`) has no zone, so the gateway sends all six.

## `2038` – structural and role records

lvitya586/NetBridge describes this frame in detail in its [2038 reference](https://github.com/lvitya586/NetBridge/blob/master/docs/protocol/2038.md):

```
QQ fe 2038 05 [D0 record class] [D1 family] [D2 index] [D3 D4 context]
```

- The role family of slot Zn is 100 + 10n in decimal: Z0 `64`, Z1 `6e`, Z2 `78`, Z3 `82`, Z4 `8c`, Z5 `96`, Z6 `a0`.
- Class `03` carries a role index (zone n) in D2; class `02` has the sender's own master address in D1.

What we see:

| Sender | Frames | Reading |
|---|---|---|
| Sensys `10` (here) | `01 64 n 00 00` (n = `01`–`10` in turn), `02 10 00 00 00` | family `64` = Z0, no zone |
| Gateway `7f` (here) | `03 c8 n 00 00`, n = `01`–`06` | stands in for zones 1–6 |
| Sensys `70` (3-zone Compact) | `01 6e n 07 08` | family `6e` = Z1 |
| Cubes `f0` / `01` (3-zone Compact) | `03 0f 02 07 08` / `03 0f 03 07 08` | role index = own zone; family `0f` is not in NetBridge's table |
| Gateway `7f` (3-zone Compact) | `03 c8 05 07 08`, `03 c8 06 07 08` | stands in for zones 4–6 |

The context bytes are `00 00` here and `07 08` on the 3-zone Compact; what they mean is not known. NetBridge's own system sends the 16 indexed records with class `04`, both Nimbus Sensys with class `01`.

## `2071` – holiday

```
[mode][min][hour][day][month][yy][x]
```

ebusd write payload: `away;<min>;<hour>;<day>;<month>;<yy>;0`.

## `c94b` – energy manager status (Sensys 1.16.0, read by Sensys from 18)

Raw byte; the value is **decimal**. The official list is in the Nimbus Plus S NET R32 installation manual (parameter 1.16.0 "Energy Manager status"):

| dec | hex | status | seen here |
|---|---|---|---|
| 0 | 00 | Standby | ✓ |
| 1 | 01 | Antifreeze | |
| 2 | 02 | Heating cycle | ✓ |
| 3 | 03 | Heating temperature reached | |
| 4 | 04 | DHW cycle | ✓ |
| 5 | 05 | Thermal cleanse | ✓ |
| 6 | 06 | Air purge | |
| 7 | 07 | Chimney | |
| 8 | 08 | Floor drying | |
| 9 | 09 | No heat generation | |
| 10 | 0a | Manual | |
| 11 | 0b | Error | |
| 12 | 0c | Initialization | |
| 13 | 0d | OFF | |
| 14 | 0e | Cooling | |
| 15 | 0f | DHW antifreeze | |
| 16 | 10 | PV | |
| 17 | 11 | Dehumidification | |
| 18 | 12 | Pump down | |
| 19 | 13 | Defrost | |
| 20 | 14 | Buffer heating + DHW | ✓ (at DHW schedule start) |
| 21 | 15 | Buffer cooling + DHW | |
| 22 | 16 | Buffer heating (zones fed from the buffer, compressor may be off) | ✓ |
| 23 | 17 | Buffer cooling | |
| 24 | 18 | Automatic calibration | |

It is a plain enum, not a bit field (confirmed on a Nimbus M70 in #57). Upstream `ariston.csv` is shifted by one from 3 on, because 3 = heating temperature reached is missing.

**R32 vs R410A:** the upstream list is correct for R410A units (the repo owner's Nimbus 70M, Italian manual: 0 stand-by, 1 antifreeze, 2 heating, 3 DHW, 4 thermal cleanse … 19 buffer heating + DHW, 20 buffer cooling + DHW). R32 firmware inserted "3 Heating temperature reached" and added 22–24, so R32 units need their own value list (discussed in #57).

## `ccf7` – buffer status (Sensys 20.1.4)

0 Absent · 1 Disabled · 2 OFF · 3 Charged · 4 Charge request · 5 Antifreeze cycle · 6 Antifrost · 7 Buffer high probe error · 8 Buffer overtemperature · 9 Electric charge request · 10 Photovoltaic charge request.

## `649f` / `d99c` – buffer setpoint in effect

The energy manager broadcasts both, about every 15 min and at each change, together with `ccf7` or the lower buffer probe `769e`:

```
13fe2010 0d d99c 02 00 ccf7 04 00 649f 6801 00     d99c = 2, 649f = 36.0 °C
13fe2010 0d d99c 01 00 ccf7 03 00 649f 4a01 00     d99c = 1, 649f = 33.0 °C
13fe2010 0e d99c 02 00 649f 6801 00 769e 2c01 00
```

- `649f`: buffer setpoint in effect, SIN ×0.1 °C.
- `d99c`: setpoint level, **1 byte**: 1 = reduced, 2 = comfort.

## `c194`…`c694` – active temperature level per zone

Broadcast by the energy manager (`2010`, 1 byte each): 0 = off / frost protection, 1 = reduced, 2 = comfort. On a Nimbus FS 80 S, `c194` matched the zone 1 room setpoint `6996` in 79 of 79 samples (5 / 10 / 27 °C there), while `c294`…`c694` stayed 2 ([issue #23](https://github.com/gatisvil/nimbus-flex-ebusd/issues/23)). The zone mode itself is `c679` (2 = heat, 3 = auto).

*Observed (15.11.–09.12.2026):* `c194` is always 2 here, with `6996` at the comfort setpoint 17.0 °C. All six went to 0 together a few times on 18.–20.11., when the DHW and buffer targets also dropped to frost protection (whole system off).

*3-zone Compact ([NetBridge issue #1](https://github.com/lvitya586/NetBridge/issues/1) log):* each Cube asks the energy manager for its own zone's level with a broadcast `2000` read every ~64 s (`f0` → `c294`, `01` → `c394`). All levels were 0 there and all room setpoints 5.0 °C, because that system was in holiday mode (`2071` away until 19.03.2027).

*Observed (13.–15.12.2026):* `d99c` goes 2 → 1 at 22:01 and 1 → 2 at 06:01 every day, matching the buffer time program here (reduced 22:00–06:00). `649f` switches with it between the comfort and reduced buffer temperatures set in Sensys (36 / 33 °C). Same IDs and meaning on a Compact M 70M (BernardoTorio, #57).

`d99c` has no fixed length in the frame, and the 2-byte guess splits these frames wrongly (`649f` was lost). The decoder now takes the width from the catalog (`"len": 1`).

## `42f7` – energy manager configuration revision

Broadcast by the energy manager in `13fe2010 0a 6447 0000 00 42f7 [18][N] 00`. The first byte is always `0x18` (also `18` on the Compact M 70M). The second byte N grows with each write of an energy manager parameter and stays the same otherwise:

- 09.12.: four quiet-window writes gave N = 04, 05, 06, 07; 11.12. 18:05: buffer reduced setpoint → 08.
- 18.12. 06:14: Sensys 1.3.0 changed by hand → 09, as predicted.
- 18.12. 14:51–14:58: 20 more steps while the integration's controls were tested (some writes count twice). No change since then (checked to 23.12.).
- Schedule (`2051`), clock (`2070`) and gateway (`84`) writes do not count.
- 28.12.: the same on a Nimbus FS 80 S ([issue #23](https://github.com/gatisvil/nimbus-flex-ebusd/issues/23)): N stepped with each change of the heating water setpoint, and automatic schedule transitions did not count.

It wrapped once, `0x41` → `0x03` on 02.12., for an unknown reason. Because of this counter, it is easy to see whether something writes to the energy manager more often than intended.

## `ca46` – heat pump mode (Sensys 13.9.0, TDM 1e)

0 OFF · 1 Standby · 2 Cooling · 3 Heating · 4 Booster heating · 5 Booster cooling · 6 Rating heating · 7 Rating cooling · 8 Freeze protection · 9 Defrost · 10 High temperature protection · 11 Timeguard · 12 System fail · 13 Hard system fail · 14 Pump down · 15 Soft fail · 16 Rating only fan · 17 Defrost · 18 Cascade heating · 19 Cascade cooling. Upstream `ariston.csv` names 13–15 differently: on R410A units 13 = system error (service reset), 14 = refrigerant recovery, 15 = soft fail, and 16–19 do not exist. Same R32 vs R410A split as `c94b`.

## `c54b` – last inverter error (Sensys 13.9.1, TDM 1e)

Sub-code of error 931 "Inverter error". It keeps the last value after the error clears, so it is not an "error active" flag. Codes for the single-phase 35/50/80 S outdoor units (manual p. 99): 1 output current sensor · 2 DC bus pre-charge · 3 input voltage sensor · 4 heat sink temperature sensor · 5 DSP & MCU communication · 6 input AC overcurrent · **17 misalignment between real and calculated compressor speed** · 27 absence of configuration. Full table for all sizes: [error-codes.md](error-codes.md).

Observed here: 931 with sub-code 17 on a cold morning; the unit went `soft_fail` → `timeguard` and restarted on its own after about 3 minutes.

## `4bfd` – backup heater stages, and `4ada` / `4cda` – backup heater energy

`4bfd` is read together with `c94b`: 2 bytes, unsigned little-endian. On this unit it is a bit field of the backup heater stages:

| Value | Meaning | Power |
|---|---|---|
| 10 | heater off | 0 |
| 11 | stage 1 on (bit 0, matches `1403`) | 2 kW |
| 15 | stages 1 and 2 on (bits 0 and 2) | 4 kW |

The constant 10 (bits 1 and 3) is not explained.

**The energy manager counts the backup heater energy separately**, in two 32-bit counters, kWh = raw / 360, like `52d9` / `54d9`:

| IDs (low, high word) | Counts | 23.12.2026 |
|---|---|---|
| `4ada`, `4bda` | backup heater during space heating | 2965.2 kWh |
| `4cda`, `4dda` | backup heater during DHW, boost and thermal cleanse | 1684.9 kWh |

How this was checked (raw log 15.11.–23.12.2026):
- While `4bfd` = 11 the counters grow at 2.0 kW, while it is 15 at 4.0 kW, and at 10 they stand still. Example: 01.12., 13 375 s at 11 → 7.39 kWh; 21.11., 6 877 s at 15 → 7.60 kWh.
- Both counters together are 4650 kWh. The heater hours in Sensys 1.14.3 / 1.14.4 (`51d1` = 1467 h, `52d1` = 857 h) times 2 kW give 4648 kWh.
- The values look frozen for weeks in mild weather because the heater is simply not running. Sensys reads them every 2 h.

The heat pump counters `52d9` / `54d9` do not include this energy, so the total electricity is the sum of all four.

`4bfd` on other units: 0 on Elco Aerotop, Nimbus Pocket M and a unit without a buffer (claytonn73), 2 on Nimbus Compact M70 (with buffer), 42 on Nimbus Plus 150 S. On the Compact M 70M it is not a heater mask: it is 1 during DHW with both heaters off, and there `4bfd = 3 − high byte of 4dfd` (BernardoTorio, #57). That rule cannot hold here, because the `4dfd` high byte is always `00` on this unit.

## `4dfd` – quiet mode and DHW boost flags (read by Sensys from 18)

Sensys reads it every ~10 s, usually as `10 18 2000 04 4dfd 7547` (with the system pressure) and also inside `2000 08 d140 4bfd 4cfd 4dfd`. 2 bytes `[lo][hi]`. First reported by BernardoTorio in #57 (Compact M 70M); checked here against three weeks of raw logs.

`lo` is a bit field:

| bit | meaning | evidence here |
|---|---|---|
| `0x01` | normal operation (not quiet) | `01` outside the quiet window |
| `0x02` | **quiet mode active** | `02` from 22:00 to 06:00 every night, the 692b/6a2b window (Sensys 1.12.3/1.12.4); switches at the Sensys clock minute |
| `0x04` | seen for 1–5 min just before a DHW boost | `05` at 17:53 → `09` at 17:54 on 27.11 |
| `0x08` | **DHW boost running** | `09` during both boosts on 27.11 (17:54–18:59, 19:08–20:16) and on 19.11 / 21.11 |

`hi` is always `00` here. On the Compact M 70M it is `01` heating/standby and `02` DHW.

The decoder publishes it as the binary sensor "Quiet mode active" (`nimbus_bn/quiet`, attributes `lo`, `hi`, `boost`). Unlike the sensors for 692b/6a2b, it follows the actual state within ~10 s, without waiting for someone to read the window registers.

## Polling safety: reads of `1e` that trigger a bus re-scan

On 14.12.2026 we added one ebusd poll to the heat pump (`1e 2000 c446 704f 1c45 0316 0c45 1045`, every few minutes). Every one of 45 reads was followed about 8 s later by a full bus re-scan (`00 fe 203a 01 xx` for all addresses, then `2031`/`2034`/`2036` identification and a full Sensys re-read). During it the energy manager dropped the heat pump request for about 2 minutes (heat pump standby, then timeguard), and the backup heater delay timer restarted each time. With the poll stopped there were no re-scans (checked 15.–16.12.). Which of the six IDs causes it is unknown; koszoaron reads `1045` and similar IDs three at a time on request without reporting this.

Rules we follow now:
- never poll `203a` / `203b`; run ebusd with `--scanconfig=off`;
- a new poll first goes in as `r` (read on request only), is read a few times, and the raw archive is checked for `00fe203a0102` scans and `ca46` = 11 (timeguard) before it becomes periodic.

`c446` (Sensys 13.10.2) is the compressor frequency cap. On a Nimbus Plus it drops 100 → 75 in quiet mode; on this Flex it stayed 100 in all reads, also inside the quiet window (`4dfd` = 2). The effect of quiet mode is visible here in `cb46` (compressor Hz) instead.

## Known IDs (this unit)

| ID | Meaning | Value here |
|---|---|---|
| `712b` | thermal cleanse frequency (Sensys 1.9.8, range 24–481 h), in minutes: 28860 = 481 h (the factory default, shown as "30 d") | 28860 |
| `602b` | Boost Time (Sensys 1.7.1): **space heating** flow-setpoint boost, +4 °C every N seconds up to +12 °C, only with ON/OFF thermoregulation. Not DHW boost | 960 s |
| `7d26` | thermal cleanse temperature (1.23.0) | 60.0 °C |
| `7e2b` | thermal cleanse start time (1.9.7) | `[min][hour]` |
| `ca2a` | thermal cleanse max duration (1.23.2), h; error 2P2 if not reached in time | 6 |
| `c028` | DHW comfort function | 1 = timed |
| `7547` | system pressure ×0.1 bar | 12 |
| `d140` | configuration change counter (each device) | 255 on 18 |
| `0591` / `0691` | Z5 / Z6 heat request | 0 |
| `2073` | zone override, broadcast by each zone's room unit; here by the gateway `7f` for all six zones | all zero, last byte = zone 1–6 in rotation |
| `cc4b` (gateway 84) | connectivity status (Sensys 19.1.0; value list from the owner's manual): 0 off, 1 initialization, 2 idle, 3 access point initializing, 4 access point on, 5 station connecting, 6 station connected (Wi-Fi, no cloud), 7 station provisioning, 8 server connected (cloud), 9 Wi-Fi error | 8 with cloud, 6 with the cloud blocked |
| `c89c` (gateway 84) | software upgrade status (Sensys 19.1.4) | 0 |
| `4eda–51da`, `c74b` | not present on this unit: the energy manager answers with mask `00` | — |
| `c5f8`/`c6f8`/`c3f8`, `d3f9`, `cc9a` | unknown, constant here | — |

## Comparison with other units

- [wrongisthenewright/ebusd-configuration-ariston-bridgenet](https://github.com/wrongisthenewright/ebusd-configuration-ariston-bridgenet): the base config. Issues #39 (Elco Aerotop Mono), #42 (Nimbus Plus 150 S, Nimbus M70), #57 (this unit).
- [claytonn73/ariston-nimbus-ebusd](https://github.com/claytonn73/ariston-nimbus-ebusd): Nimbus Pocket M, many named IDs.
- [ysard/ebusd_configuration_chaffoteaux_bridgenet](https://github.com/ysard/ebusd_configuration_chaffoteaux_bridgenet): timer program protocol.
- [lvitya586/NetBridge](https://github.com/lvitya586/NetBridge): BridgeNet research on a CARES S boiler with Sensys HD (record width rule, room unit address slots). Its [issue #1](https://github.com/lvitya586/NetBridge/issues/1) has the 3-zone Compact log used above.
