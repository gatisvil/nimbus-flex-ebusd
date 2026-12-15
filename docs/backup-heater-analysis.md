# Backup heater (Sensys 1.3.x) – reverse-engineered trigger

How the energy manager decides to switch on the internal CH backup heater on this Flex 80 S. Built from the raw bus archive 01.–15.12.2026 with [`tools/heater_analysis.py`](../tools/heater_analysis.py) (read-only; it never sends anything on the bus).

## Settings on this unit

| Sensys | ID | Value | Meaning |
|---|---|---|---|
| 1.3.0 | `1488` | 0 | CH auxiliary heater logic: integration/backup (factory default 1 = only if the HP is unavailable) |
| 1.3.1 | `dd28` | 2 | active heater stages |
| 1.3.2 | `c728` | 0 | profile: 0 = Eco Plus (slowest) … 4 = Comfort Plus, 5 = custom; 1.3.3–1.3.5 apply only with 5 |
| 1.3.3 | `da8d` | 120 | delay timer, min |
| 1.3.4 | `6f8c` | 200 | release integral threshold, °C·min |
| 1.3.5 | `708c` | 30 | reset integral threshold, °C·min |

Values from the `inst_ch_heaters` poll. Unchanged by the service visit on 14.12.

## Signals used

`ccf7` buffer status (4 = charge request), `649f` buffer setpoint in effect, `759e` buffer upper probe, `6047` flow setpoint, `7610` HP flow, `c94b` EM status (4/5 = DHW / thermal cleanse), `ca46` HP mode (4 = heating boost, 9/17 defrost, 15 soft fail), `4bfd` (11 = heater 1 on here), `1403` heater 1 status.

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

**False alarms (rule says heater, none came):** 04.12 02:10, 12.12 03:48, and after the service visit 14.12 08:59, 14.12 16:42, 15.12 02:38. On 14.12 the charge request lasted 16 h with the buffer 31–34 °C against 36 °C, and no heater ran. Something besides 1.3.3–1.3.5 changed with the service, or there is an extra condition not visible on the bus. Keep watching.

## Why it happens here

At onset the HP is typically at 36–53 Hz with its flow at or above the flow setpoint (36 °C), while the buffer top stays at 32–33 °C. The HP sees its own target met and does not modulate up, but the buffer can't reach 36 °C with 36 °C flow while the house draws heat. After 120 min plus the integral, the EM brings in the heater, which charges the buffer in 10–80 min.

## Running it

```
python3 tools/heater_analysis.py --registers registers/registers.csv --out out /opt/ebusd/archive/ebus_raw_2026-12-*.log.gz
```

Outputs: `heater_timeseries.csv` (1-min grid), `heater_events.csv`, `charge_periods.csv`, `heater_analysis.md` (summary and model fit). Options `--delay`, `--release`, `--reset` set the tested 1.3.3–1.3.5 values.
