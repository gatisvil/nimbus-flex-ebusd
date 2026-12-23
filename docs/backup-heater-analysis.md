# Backup heater (Sensys 1.3.x) – reverse-engineered trigger

How the energy manager decides to switch on the internal CH backup heater on this Flex 80 S. Built from the raw bus archive 01.–15.12.2026 (follow-up to 23.12.2026) with [`tools/heater_analysis.py`](../tools/heater_analysis.py) (read-only; it never sends anything on the bus).

## Settings on this unit

| Sensys | ID | Value | Meaning |
|---|---|---|---|
| 1.3.0 | `1488` | 0 until 18.12.2026 06:14, then **1** | CH auxiliary heater logic: 0 = integration and backup, 1 = only if the HP is unavailable (factory default) |
| 1.3.1 | `dd28` | 2 | active heater stages |
| 1.3.2 | `c728` | 0 | profile: 0 = Eco Plus (slowest) … 4 = Comfort Plus, 5 = custom; 1.3.3–1.3.5 apply only with 5 |
| 1.3.3 | `da8d` | 120 | delay timer, min |
| 1.3.4 | `6f8c` | 200 | release integral threshold, °C·min |
| 1.3.5 | `708c` | 30 | reset integral threshold, °C·min |

Values from the `inst_ch_heaters` poll; the service visit on 14.12. did not change them. The model below was fitted with 1.3.0 = 0.

## Signals used

`ccf7` buffer status (4 = charge request), `649f` buffer setpoint in effect, `759e` buffer upper probe, `6047` flow setpoint, `7610` HP flow, `c94b` EM status (4/5 = DHW / thermal cleanse), `ca46` HP mode (4 = heating boost, 9/17 defrost, 15 soft fail), `4bfd` (11 = stage 1 on, 15 = both stages), `1403` heater 1 status.

## Result

**The heater onset matches this rule:**

1. A buffer charge request starts (`ccf7` 3 → 4). A timer starts.
2. After **120 min** (= 1.3.3), the EM starts integrating **buffer setpoint in effect − buffer upper probe** (`649f − 759e`, positive part, per minute).
3. When the integral reaches the release threshold, the heater switches on and `ca46` shows *heating boost*.
4. A DHW run or thermal cleanse during the request restarts the timer and the integral.
5. The heater stays on until the buffer is charged (`ccf7` → 3). In 24 of 26 events it went off exactly at that moment, not at a reset threshold.

Fit over 01.–15.12 (26 heater onsets):

| threshold, °C·min | onsets predicted within 30 min | false alarms | typical error |
|---|---|---|---|
| 200 (= 1.3.4) | 14 | 17 | predicted 12–27 min too early |
| **300** | **20** | **4** | **−13 … +10 min, median +3** |

The timing fits 120 min and the threshold fits ~300. According to the manual, 1.3.3–1.3.5 are used only when 1.3.2 = 5 (custom). Here 1.3.2 = 0 (Eco Plus, the slowest preset; Sensys photo 16.11.2026 shows `0`), so the EM most likely uses the built-in Eco Plus values, not the 120 / 200 / 30 shown in 1.3.3–1.3.5. The fit suggests that Eco Plus is about **120 min delay and ~300 °C·min release**.

Other error signals fit worse: flow setpoint − HP flow (B) or buffer setpoint − HP flow (C) give 13–18 hits with many false alarms. Freezing or resetting the integral during defrosts does not help.

**Events the rule does not explain:**
- 02.12 14:05 and 08.12 05:56: HP mode was 15 (*soft fail*). The heater ran because the heat pump was unavailable, which is the other path of 1.3.0.
- 12.12 07:12: right after the buffer switched from reduced (33 °C) to comfort (36 °C) at 06:00.
- 01.12 01:25: start of the data, no history.

**False alarms (rule says heater, none came):** 04.12 02:10, 12.12 03:48, 14.12 08:59, 14.12 16:42, 15.12 02:38.

The last three were caused by our own ebusd poll, not by the service visit on 14.12.: from 14.12. 07:51 to 15.12. 10:22 a periodic read of `1e` triggered a bus re-scan each time, the energy manager dropped the heat pump request for about 2 minutes, and the 120 min timer started again (see [Polling safety](protocol-notes.md#polling-safety-reads-of-1e-that-trigger-a-bus-re-scan)). After the poll was stopped the heater came back.

## Follow-up: baseline and experiment 1

**Baseline, 1.3.0 = 0 (15.12. 10:44 – 18.12. 06:14, no disturbing poll).** Three heater runs, all stage 1, all at the end of a long buffer charge: 15.12. 18:24 (30 min), 16.12. 03:46 (44 min), 16.12. 17:46 (28 min). Together about 3.4 kWh, outdoor temperature −1.9 to +5.9 °C.

**Experiment 1, 1.3.0 = 1 (since 18.12. 06:14).** No heater run for space heating up to 23.12.; every buffer charge was finished by the heat pump alone, the longest in about 5.5 h. The only heater use was 20 s of both stages on 18.12. 14:58 during a DHW boost test. The outdoor temperature was +2.7 to +8 °C, so this does not yet prove the effect: it needs nights at or below 0 °C.

## Why it happens here

At onset the HP is typically at 36–53 Hz with its flow at or above the flow setpoint (36 °C), while the buffer top stays at 32–33 °C. The HP sees its own target met and does not modulate up, but the buffer can't reach 36 °C with 36 °C flow while the house draws heat. After 120 min plus the integral, the EM brings in the heater, which charges the buffer in 10–80 min.

## Heater energy

The energy manager counts the heater energy itself: `4ada`/`4bda` for space heating, `4cda`/`4dda` for DHW, kWh = raw / 360 (see [protocol-notes](protocol-notes.md#4bfd--backup-heater-stages-and-4ada--4cda--backup-heater-energy)). Total 15.11.–23.12.2026: 67.2 kWh for space heating and 21.7 kWh for DHW.

## Running it

```
python3 tools/heater_analysis.py --registers registers/registers.csv --out out /opt/ebusd/archive/ebus_raw_2026-12-*.log.gz
```

Outputs: `heater_timeseries.csv` (1-min grid), `heater_events.csv`, `charge_periods.csv`, `heater_analysis.md` (summary and model fit). Options `--delay`, `--release`, `--reset` set the tested 1.3.3–1.3.5 values.
