# Register reference – Ariston Nimbus Flex 80 S NET R32

Every register ID seen on this installation's eBUS (BridgeNet), with what is known about it and how sure we are. The list and the bus statistics cover 2026-11-15 to 2026-12-09; the meanings and evidence are updated to 2026-12-29.
The full data, including bus statistics and cross-references, is in [`registers/registers.csv`](../registers/registers.csv); this page is a readable view of it.

Equipment: Nimbus Flex 80 S NET R32 (single-phase outdoor unit), Sensys HD, Light Gateway. Other Nimbus models share most IDs but not all values or ranges.

## How to read it

**Status**

| Status | Meaning |
|---|---|
| `confirmed` | Checked on this unit: the bus value matches the Sensys display, a manual table, a write test or measured behaviour. |
| `hypothesis` | A name or meaning exists (from our own decoding not yet cross-checked, or from another project), but it has not been verified here. |
| `unknown` | Seen on the bus, nothing known beyond the raw values. |
| `unsupported` | Requested on the bus, but the device answers with mask `00` (not present on this configuration). |
| `artefact` | Not a register on this bus: produced by our first decoder, which split some broadcast records with the wrong width, so the ID was read one or more bytes off. Kept in the CSV so that nobody adds them again; listed under [Decoder artefacts](#decoder-artefacts-not-registers). |

| Status | Count |
|---|---|
| confirmed | 245 |
| hypothesis | 182 |
| unknown | 277 |
| unsupported | 7 |
| artefact | 67 |
| **total** | **778** |

**Columns in the CSV**

- `width`: value size from the first byte of the ID: `00`–`3f` and `c0`–`df` → 1 byte, `40`–`7f` → 2 bytes little-endian. Empty = rule does not apply (`80`–`bf`, `e0`–`ff`; no such ID has answered here). Why this works: [How an ID is built](protocol-notes.md#how-an-id-is-built).
- `label_source`: `ours` = written from our own observation, Sensys photos or decoding; `manual` = menu name from the installer manual; `upstream` = only another project's identifier is known.
- `divider`: raw value / divider = shown value (10 for most temperatures).
- `contexts`: how the ID appeared. `2000` multi-read answered, `2000-nomask` answered with mask 00, `2000-noreply` request without reply, `2001` single read (value, min, max), `bc10`/`bc0f`/`bc0e`/`bc20` broadcasts with PBSB 2010/200f/200e/2020, `fe2000`/`fe2001` broadcast reads.
- `top_raw_values`: most frequent raw values as on the wire; `top_decoded`: the same as unsigned byte or signed 16-bit (and /10).
- `cross_refs`: where else the ID is named. Labels from other projects are listed only as references; they were not copied into our descriptions.
- `writable`: our own classification: `user`, `installer`, `installer - do not change`, `read-only`, `unknown effect - do not write`. Empty = not assessed. Never write an ID that is not `user` or `installer` unless you know what it does.

**Sources cross-referenced**

- [koszoaron/ebusd-ariston-nimbus](https://github.com/koszoaron/ebusd-ariston-nimbus) (another Nimbus; includes labels from claytonn73 and hesselonline)
- [wrongisthenewright/ebusd-configuration-ariston-bridgenet](https://github.com/wrongisthenewright/ebusd-configuration-ariston-bridgenet) (`ariston.csv`)
- [tweetgeek/ebusd-configuration-ariston-nimbus](https://github.com/tweetgeek/ebusd-configuration-ariston-nimbus)
- [ysard/ebusd_configuration_chaffoteaux_bridgenet](https://github.com/ysard/ebusd_configuration_chaffoteaux_bridgenet)
- [neske/ariston-nimbus-ebusd](https://github.com/neske/ariston-nimbus-ebusd)
- Ariston installer manual (parameter table, error tables) and photos of every Sensys menu on this unit.

## Frames that are not registers

| Frame | Meaning | Status |
|---|---|---|
| `fe 2004` | Error broadcast. `ff 00 [02 active / 00 resolved] [code] [sender's slave address]`, seen here only from the heat pump (`03`, last byte `1e`); 2-byte codes LE (e.g. `0808` = 931, `0807` = 910, `07eb` = 9E4, `0801` = 926, `081c` = 2P3). 1-byte codes (`a5` = 924, `9e` = 923, `74` = 970, `8e` = 2P7, `8f` = 938) are known from the `2002` history. Active errors repeat every 10 s; the "resolved" frame every 10 s for 2 min, then every 2 min for about an hour. See [protocol notes](protocol-notes.md#2004--error-broadcast) and [error-codes.md](error-codes.md). | confirmed |
| `fe 2070` | Clock. `07 [min] [hour] [day] [month] [weekday, Mon=1 … Sat=6, Sun=0] [yy] [flag]`, no seconds. Sensys adopts it from the gateway (`7f`). From ebusd (`31`) it was accepted on 11.12.2026 with Internet time (19.0.3, gateway `1421`) off, but since about 15.12 Sensys drops it again within a second, cause unknown; see [protocol-notes](protocol-notes.md#2070--date-and-time-sensys). Last byte: `01` here in winter, `11` seen elsewhere in October → bit 4 is probably DST. | confirmed (flag byte: hypothesis) |
| `2002` | Error history and software version (`03 04 nn 00` = history entry nn, 0 = newest; `03 00 00 00` = version; `03 0a 00 00` from the gateway, always empty). See [protocol notes](protocol-notes.md#2002--error-history). | partly decoded |
| `2050` / `2051` | Time programs heating / DHW. | partly decoded |
| `fe 2073` | Zone override `[temp][until][zone]`, all zero when none. Sent by the room unit of each zone, or by the gateway for zones without one (here all six). See [protocol notes](protocol-notes.md#2073--zone-temperature-override). | partly decoded |
| `fe 2038` | Structural and role records; the role family follows the zone slot. See [protocol notes](protocol-notes.md#2038--structural-and-role-records). | partly decoded |
| `fe 203b` | Every device announces its own slave address every 5 minutes. | decoded |

## Heat pump / outdoor unit TDM (slave 1e)

55 IDs: 38 confirmed, 12 hypothesis, 5 unknown.

### Confirmed

| ID | Label | Menu | Unit / ÷ | Values / notes | Writable |
|---|---|---|---|---|---|
| `7610` | HP water flow temp | 13.8.1 | °C ÷10 |  | read-only |
| `7710` | HP water return temp | 13.8.2 | °C ÷10 |  | read-only |
| `7810` | Outside air temperature | 13.8.0 | °C ÷10 |  | read-only |
| `7910` | HP evaporator temp | 13.8.3 | °C ÷10 |  | read-only |
| `6e13` | Flowmeter | 13.9.3 | l/min ÷10 |  | read-only |
| `0316` | Safety thermostat | 13.9.2 / 13.9.4 / 13.9.5 |  |  | read-only |
| `7117` | HP condenser outlet temp | 13.8.6 | °C ÷10 |  | read-only |
| `7217` | HP suction temp | 13.8.4 | °C ÷10 |  | read-only |
| `7317` | HP discharge temp | 13.8.5 | °C ÷10 |  | read-only |
| `7417` | TEO | 13.8.7 | °C ÷10 |  | read-only |
| `1c23` | HP electric heater configuration (Sensys 13.2.1) | 13.1.0 / 13.2.1 |  |  | installer - do not change |
| `6029` | Manual mode: compressor frequency setting (Sensys 13.5.1) | 13.5.1–13.5.3 | Hz |  | installer - do not change |
| `6129` | Manual mode: fan 1 rpm setting (Sensys 13.5.2) | 13.5.1–13.5.3 | rpm |  | installer - do not change |
| `7b29` | Manual mode: fan 2 rpm setting (Sensys 13.5.3) | 13.5.1–13.5.3 | rpm |  | installer - do not change |
| `df2a` | TDM flow sensor type (Sensys 13.1.0) | 13.1.0 / 13.2.1 |  |  | installer - do not change |
| `7b2b` | Delta T pump setpoint (Sensys 13.4.4) | 13.4.4–13.4.6 | K ÷10 |  | installer - do not change |
| `d22c` | Min PWM pump (Sensys 13.4.6) | 13.4.4–13.4.6 | % |  | installer - do not change |
| `d32c` | Max PWM pump (Sensys 13.4.5) | 13.4.4–13.4.6 | % |  | installer - do not change |
| `0c45` | Flow switch | 13.9.2 / 13.9.4 / 13.9.5 |  | 0=open;1=closed | read-only |
| `1045` | Inverter shut off protection | 13.9.2 / 13.9.4 / 13.9.5 |  |  | read-only |
| `1c45` | Electric heater 1 | 13.10.3 |  |  |  |
| `c446` | HP set compressor modulation (frequency cap); 100 here, also in quiet mode; do not poll (see protocol-notes) | 13.10.2 | % |  | read-only |
| `ca46` | Heat pump mode (Sensys 13.9.0) | 13.9.0 |  | 0=OFF;1=Standby;2=Cooling;3=Heating;4=Booster heating;5=Booster cooling;6=Rating heating;7=Rating cooling;8=F… | read-only |
| `cb46` | HP actual compressor frequency | 13.10.1 | Hz |  | read-only |
| `6947` | Inverter capacity | 13.10.0 | kW |  | read-only |
| `c54b` | Last inverter error sub-code (Sensys 13.9.1) | 13.9.1 |  | 1=Output current sensor;2=DC bus pre-charge;3=Input voltage sensor;4=Heat sink temperature sensor;5=DSP & MCU… | read-only |
| `6c4f` | **Evaporator pressure** | 13.9.6 | bar ÷10 |  | read-only |
| `6d4f` | **Condenser pressure** | 13.9.7 | bar ÷10 |  | read-only |
| `6e4f` | Measured rpm fan 1 / 2 | 13.10.5 / 13.10.6 | rpm |  | read-only |
| `6f4f` | Measured rpm fan 1 / 2 | 13.10.5 / 13.10.6 | rpm |  | read-only |
| `704f` | Expansion valve | 13.10.7 | steps |  | read-only |
| `7c4f` | Outdoor unit electrical power |  | W | Electrical input of the outdoor unit (compressor + fan + electronics). The backup heater in the indoor unit i… | read-only |
| `759e` | Buffer high sensor | 20.1.2 / 20.1.0 | °C ÷10 |  | read-only |
| `769e` | Buffer low sensor | 20.1.2 / 20.1.0 | °C ÷10 |  | read-only |
| `40d1` | HP running hours | 13.7.0 | h |  | read-only |
| `47d1` | HP defrost hours | 13.7.2 | h |  | read-only |
| `40d8` | HP on cycles | 13.7.1 |  |  | read-only |
| `41d8` | HP on cycles | 13.7.1 |  |  | read-only |

### Hypotheses

| ID | Label | Basis | Seen here |
|---|---|---|---|
| `d140` | Configuration change counter | same value on this device over the whole capture; read first in most multi-reads (all upstream configs treat it as a co… | `01 03 09` |
| `1145` | Compressor on/off, preheating, fan1, fan2, 4-way valve, base panel heater | our register catalogue lists it in a group ("1145…1645"); group confirmed, this member not individually \| Sensys menu 1… | `00` |
| `1245` | Compressor on/off, preheating, fan1, fan2, 4-way valve, base panel heater | our register catalogue lists it in a group ("1145…1645"); group confirmed, this member not individually \| Sensys menu 1… | `00` |
| `1345` | Compressor on/off, preheating, fan1, fan2, 4-way valve, base panel heater | our register catalogue lists it in a group ("1145…1645"); group confirmed, this member not individually \| Sensys menu 1… | `00` |
| `1445` | Compressor on/off, preheating, fan1, fan2, 4-way valve, base panel heater | our register catalogue lists it in a group ("1145…1645"); group confirmed, this member not individually \| Sensys menu 1… | `00` |
| `1545` | Compressor on/off, preheating, fan1, fan2, 4-way valve, base panel heater | our register catalogue lists it in a group ("1145…1645"); group confirmed, this member not individually \| Sensys menu 1… | `00` |
| `1645` | Compressor on/off, preheating, fan1, fan2, 4-way valve, base panel heater | our register catalogue lists it in a group ("1145…1645"); group confirmed, this member not individually \| Sensys menu 1… | `00` |
| `cb9c` | unknown cb9c panel | named in: claytonn73, koszoaron | `35` |
| `d1ca` | – | our register catalogue: candidate, not verified | – |
| `46d9` | energy | decoded in our local ebusd file, not yet cross-checked | – |
| `cad9` | – | our register catalogue: candidate, not verified | – |
| `c0f2` | unknown s2l c0f2 | named in: claytonn73, koszoaron | `01` |

### Unknown and unsupported

| ID | Status | Bus behaviour | Typical value |
|---|---|---|---|
| `0a83` | unknown | Broadcast (2020); frames sent by heat pump (03); constant raw value 00. | 0 |
| `0a84` | unknown | Broadcast (2020); frames sent by heat pump (03); constant raw value 00. | 0 |
| `0a85` | unknown | Broadcast (2020); frames sent by heat pump (03); constant raw value 00. | 0 |
| `0a86` | unknown | Broadcast (2020); frames sent by heat pump (03); constant raw value 00. | 0 |
| `40ca` | unknown | Requested, never answered; frames sent by Sensys (10). | – |

## Energy manager / indoor unit (slave 18)

619 IDs: 186 confirmed, 147 hypothesis, 224 unknown, 7 unsupported, 55 artefact.

### Confirmed

| ID | Label | Menu | Unit / ÷ | Values / notes | Writable |
|---|---|---|---|---|---|
| `c200` | Main circulator status | 1.18.0 |  | 0=off;1=on |  |
| `c700` | HC pump 2 | 1.18.2 |  |  |  |
| `0601` | Diverter valve CH/DHW | 1.18.3 |  | 0=dhw;1=heat |  |
| `0701` | Diverter valve 2 CH/cooling | 1.18.4 |  | 0=heat;1=cool |  |
| `1403` | CH backup resistance 1 | 1.18.5 |  | 0=off;1=on |  |
| `1503` | CH backup resistance 2 | 1.18.6 |  | 0=off;1=on | read-only |
| `1603` | CH backup resistance 3 | 1.18.7 |  | 0=off;1=on | read-only |
| `1803` | energymgr aux1 out | 1.18.6+ |  |  |  |
| `1a03` | aux output 2 status | 1.18.6+ |  |  |  |
| `6310` | CH flow temperature | 1.16.3 |  |  | read-only |
| `1c11` | HV input 2 status | 1.17.5 |  |  |  |
| `1d11` | HV input 1 status | 1.17.4 |  |  |  |
| `1e11` | AUX input 1 | 1.17.2 |  |  |  |
| `1f11` | AUX input 2 | 1.17.3 |  |  |  |
| `6f17` | Outdoor temperature, second copy |  | °C ÷10 | Same value as 7647; possibly a filtered version. | read-only |
| `7017` | DHW storage temperature | 1.16.5 | °C ÷10 |  | read-only |
| `011f` | Room thermostat 1 | 1.17.0 |  |  |  |
| `021f` | Room thermostat 2 | 1.17.1 |  |  |  |
| `0320` | Quiet mode | 1.12.2 |  | 0=off;1=on | user |
| `0520` | Thermoregulation | 1.0.6 |  |  | installer - do not change |
| `0b20` | Thermal cleanse function | 1.9.6 |  |  | installer |
| `1e22` | DHW boost on/off notify from EM (1e22) | — (lietotne) |  | 0=off;1=on | user |
| `0d23` | protech anode | 1.2.6 |  |  | installer - do not change |
| `1023` | Cooling mode activation | 1.8.0–1.8.4 |  |  | installer - do not change |
| `1823` | pump antiblock | 1.12.1 |  |  | installer - do not change |
| `1b23` | Buffer activation | 20.0.0 |  | 0=off;1=on | installer - do not change |
| `1f23` | Buffer charge mode | 20.0.7 |  | 0=Fixed;1=Variable | installer |
| `6126` | DHW comfort setpoint | 1.9.0 | °C ÷10 |  | user |
| `6226` | DHW reduced setpoint | 1.9.1 | °C ÷10 |  | user |
| `6426` | Zone frost protection temperature | 4.0.3 / 5.0.3 / 6.0.3 | °C ÷10 |  | installer |
| `7126` | T for boiler disabling | 1.5.2–1.5.4 | °C ÷10 |  | installer - do not change |
| `7226` | T for HP disabling | 1.5.2–1.5.4 | °C ÷10 |  | installer - do not change |
| `7426` | External temperature correction | 1.5.5 / 19.0.5 | °C ÷10 |  | installer - do not change |
| `7d26` | Thermal cleanse temperature (Sensys 1.23.0) |  | °C ÷10 |  | user |
| `7f26` | Delay timer | 1.4.0–1.4.6 |  |  | installer - do not change |
| `d327` | Max HP charging time | 1.9.5 |  |  | installer |
| `d527` | CH pump prerun time | 1.6.0–1.6.4 |  |  | installer - do not change |
| `d627` | Time for prerun new attempt | 1.6.0–1.6.4 |  |  | installer - do not change |
| `d727` | CH pump overrun | 1.6.0–1.6.4 |  |  | installer - do not change |
| `c028` | DHW comfort function | 1.9.2 |  | 0=off;1=by program;2=always | user |
| `c328` | CH pressure detection device | 1.1.7 |  | 0=temp_probe;1=pressure_switch;2=pressure_sensor | installer - do not change |
| `c728` | ECO / COMFORT | 1.3.2 |  | How soon the backup heater joins in: 0 = longest delay, 4 = shortest, 5 = use 1.3.3–1.3.5. Factory default 2, … | installer - do not change |
| `dd28` | CH active resistance stages | 1.3.1 |  | Number of backup heater stages allowed for space heating. 2 here. | installer - do not change |
| `de28` | Floor drying cycle | 1.12.5–1.12.7 |  |  | installer - do not change |
| `c02a` | md | 1.5.0 / 1.5.1 / 1.5.9 |  |  | installer - do not change |
| `c32a` | Pump speed control | 1.6.0–1.6.4 |  | 0=low_speed;1=high_speed;2=modulating | installer - do not change |
| `c42a` | Min pressure | 1.5.0 / 1.5.1 / 1.5.9 |  |  | installer - do not change |
| `c52a` | Warning pressure | 1.5.0 / 1.5.1 / 1.5.9 |  |  | installer - do not change |
| `c92a` | HV input 1 config (SG Ready = 3) | 1.1.0 / 1.1.1 |  | 0=not_defined;1=absent;2=edf;3=sg_ready;4=external_off | installer - do not change |
| `ca2a` | Thermal cleanse max duration (Sensys 1.23.2) |  | h | Error 2P2 if the cleanse temperature is not reached in time. |  |
| `cb2a` | HV input 2 config | 1.1.0 / 1.1.1 |  | 0=not_defined;1=absent;2=dlsg | installer - do not change |
| `d42a` | AUX input 1 function (Sensys 1.1.3) | 1.1.3 / 1.1.4 |  | 0=None;1=Humidistat;2=Heat/cool by external control;3=Room thermostat HC3;4=Safety thermostat;5=Photovoltaic… | installer - do not change |
| `602b` | Boost time (Sensys 1.7.1) | 1.7.1 | s | Space-heating flow setpoint boost step: +4 °C every N seconds up to +12 °C, only with ON/OFF thermoregulation… | installer |
| `692b` | Quiet mode start time (Sensys 1.12.3) | 1.12.3 / 1.12.4 | min | 2 bytes [minute][hour], 00:00-23:45. Writable only master-slave to 18 (18 2020); a fe 2020 broadcast is ignor… | user |
| `6a2b` | Quiet mode end time (Sensys 1.12.4) | 1.12.3 / 1.12.4 | min | 2 bytes [minute][hour]. Writable only master-slave to 18 (18 2020), same as 692b. | user |
| `712b` | Thermal cleanse frequency (Sensys 1.9.8) | 1.9.8 | min | Interval in minutes; 28860 = 481 h, the factory default shown as "30 d". | user |
| `7c2b` | Floor drying flow setpoint | 1.12.5–1.12.7 | ÷10 |  | installer - do not change |
| `7d2b` | FlowT HP offset | 1.7.2 | °C ÷10 |  | installer - do not change |
| `7e2b` | Thermal cleanse start time (Sensys 1.9.7) | 1.9.7 |  | 2 bytes [minute][hour]. | user |
| `7f2b` | Cooling FlowT HP offset | 1.8.0–1.8.4 | °C ÷10 |  | installer - do not change |
| `cf2c` | aux 2 pump | 1.2.5 |  | 0=Auxiliary circulator;1=Cooling circulator;2=Buffer circulator | installer - do not change |
| `d12c` | Buffer charge mode | 20.0.1 |  | 0=Not Defined;1=Partial Charge (1 sensor);2=Full Charge (2 sensor) | installer |
| `d62c` | Buffer control mode | 20.3.0 |  | 0=fixed;1=time_based;2=other | user |
| `762d` | PV offset DHW setpoint | 1.20.0 | °C ÷10 |  | installer |
| `672e` | **Buffer hysteresis** | 20.0.2 | °C ÷10 |  | installer |
| `692e` | Buffer comfort setpoint heating | 20.0.3 | °C ÷10 |  | user |
| `772e` | Release integral threshold | 1.4.0–1.4.6 |  |  | installer - do not change |
| `cd2f` | Humidity input zone | 1.1.9 |  |  | installer - do not change |
| `d12f` | Tank electric heater | 1.4.0–1.4.6 |  |  | installer - do not change |
| `c846` | Floor drying remaining days | 1.12.5–1.12.7 |  |  | installer - do not change |
| `d746` | DHW schedule level (comfort/reduced) | — |  | 1=eco;2=comfort | read-only |
| `6047` | CH flow set T | 1.16.2 | °C ÷10 |  | read-only |
| `6147` | DHW current target temperature | — | °C ÷10 |  | read-only |
| `7547` | System water pressure | 1.16.7 | bar ÷10 | Value x0.1 bar. | read-only |
| `7647` | Outdoor temperature (energy manager) |  | °C ÷10 |  | read-only |
| `7747` | DHW storage temperature | 1.16.5 | °C ÷10 |  | read-only |
| `c94b` | Energy Manager status (Sensys 1.16.0) | 1.16.0 |  | 0=Standby;1=Antifreeze;2=Heating cycle;3=Heating temperature reached;4=DHW cycle;5=Thermal cleanse;6=Air purg… | read-only |
| `6071` | Zone 1 maximum flow temperature | 4.2.5 | °C ÷10 |  | installer - do not change |
| `6171` | Zone 1 minimum flow temperature | 4.2.6 | °C ÷10 |  | installer |
| `6271` | Zone 1 comfort (day) room temperature | 4.0.0 | °C ÷10 |  | user |
| `6371` | Zone 1 reduced (night) room temperature | 4.0.1 | °C ÷10 |  | user |
| `6471` | Zone 1 heating curve offset | 4.2.3 | °C ÷10 |  | user |
| `6571` | Zone 1 fixed flow temperature | 4.0.2 | °C ÷10 |  | installer |
| `6a71` | Zone 1 heating curve slope | 4.2.2 | ÷100 |  | installer |
| `7971` | Zone 1 automatic winter mode outdoor threshold | 4.1.1 | °C ÷10 |  | user |
| `7a71` | Zone 1 automatic winter mode delay | 4.1.2 | min |  | user |
| `6072` | Zone 2 maximum flow temperature | 5.2.5 | °C ÷10 |  | installer - do not change |
| `6172` | Zone 2 minimum flow temperature | 5.2.6 | °C ÷10 |  | installer |
| `6272` | Zone 2 comfort (day) room temperature | 5.0.0 | °C ÷10 |  | user |
| `6372` | Zone 2 reduced (night) room temperature | 5.0.1 | °C ÷10 |  | user |
| `6472` | Zone 2 heating curve offset | 5.2.3 | °C ÷10 |  | user |
| `6572` | Zone 2 fixed flow temperature | 5.0.2 | °C ÷10 |  | installer |
| `6a72` | Zone 2 heating curve slope | 5.2.2 | ÷100 |  | installer |
| `7972` | Zone 2 automatic winter mode outdoor threshold | 5.1.1 | °C ÷10 |  | user |
| `7a72` | Zone 2 automatic winter mode delay | 5.1.2 | min |  | user |
| `6073` | Zone 3 maximum flow temperature | 6.2.5 | °C ÷10 |  | installer - do not change |
| `6173` | Zone 3 minimum flow temperature | 6.2.6 | °C ÷10 |  | installer |
| `6273` | Zone 3 comfort (day) room temperature | 6.0.0 | °C ÷10 |  | user |
| `6373` | Zone 3 reduced (night) room temperature | 6.0.1 | °C ÷10 |  | user |
| `6473` | Zone 3 heating curve offset | 6.2.3 | °C ÷10 |  | user |
| `6573` | Zone 3 fixed flow temperature | 6.0.2 | °C ÷10 |  | installer |
| `6a73` | Zone 3 heating curve slope | 6.2.2 | ÷100 |  | installer |
| `7973` | Zone 3 automatic winter mode outdoor threshold | 6.1.1 | °C ÷10 |  | user |
| `7a73` | Zone 3 automatic winter mode delay | 6.1.2 | min |  | user |
| `c079` | Zone 1 thermoregulation type | 4.2.1 |  | 0=Fix Flow T;1=Basic Thermoreg;2=Room T Only;3=Outdoor T Only;4=Room+Outdoor T | installer |
| `c279` | Zone 1 room influence | 4.2.4 |  |  | installer |
| `c679` | Zone 1 mode (as confirmed by the energy manager) | main screen / app |  | 2=heat;3=auto | user |
| `ce79` | Zone 1 heat request mode | 4.2.9 |  | 0=Standard;1=RT Time Programs Exclusion;2=Forcing Heat Demand | installer |
| `d579` | Zone 1 heating controller | 4.8.3 |  |  | installer - do not change |
| `c07a` | Zone 2 thermoregulation type | 5.2.1 |  | 0=fixed_temp;1=basic_on_off;2=outdoor_temp_only;3=room_temp_only;4=outdoor_and_room | installer |
| `c27a` | Zone 2 room influence | 5.2.4 |  |  | installer |
| `c67a` | Zone 2 mode (as confirmed by the energy manager) | main screen / app |  | 2=heat;3=auto | user |
| `ce7a` | Zone 2 heat request mode | 5.2.9 |  | 0=standard;1=no_time_program;2=forced | installer |
| `d57a` | Zone 2 heating controller | 5.8.3 |  |  | installer - do not change |
| `c07b` | Zone 3 thermoregulation type | 6.2.1 |  | 0=fixed_temp;1=basic_on_off;2=outdoor_temp_only;3=room_temp_only;4=outdoor_and_room | installer |
| `c27b` | Zone 3 room influence | 6.2.4 |  |  | installer |
| `c67b` | Zone 3 mode (as confirmed by the energy manager) | main screen / app |  | 2=heat;3=auto | user |
| `ce7b` | Zone 3 heat request mode | 6.2.9 |  | 0=standard;1=no_time_program;2=forced | installer |
| `d57b` | Zone 3 heating controller | 6.8.3 |  |  | installer - do not change |
| `0081` | Zone 1 temperature range (low/high) | 4.2.0 |  | 0=low;1=high | installer |
| `0781` | Zone 1 automatic winter mode on/off | 4.1.0 |  | 0=off;1=on | user |
| `0881` | Zone 1 quick night setback | 4.2.8 |  | 0=off;1=on | user |
| `0082` | Zone 2 temperature range (low/high) | 5.2.0 |  | 0=low;1=high | installer |
| `0782` | Zone 2 automatic winter mode on/off | 5.1.0 |  | 0=off;1=on | user |
| `0882` | Zone 2 quick night setback | 5.2.8 |  | 0=off;1=on | user |
| `0083` | Zone 3 temperature range (low/high) | 6.2.0 |  | 0=low;1=high | installer |
| `0783` | Zone 3 automatic winter mode on/off | 6.1.0 |  | 0=off;1=on | user |
| `0883` | Zone 3 quick night setback | 6.2.8 |  | 0=off;1=on | user |
| `1188` | Tank solar integration | 1.20.2 / 1.20.3 |  |  | installer - do not change |
| `1488` | CH aux heat source activation logic | 1.3.0 |  | When the backup heater may help with space heating. DHW has its own setting (1.4.0). 1 here since 18.12.2026, … | installer - do not change |
| `1588` | DHW aux heat source activation logic | 1.4.0–1.4.6 |  |  | installer - do not change |
| `1688` | System flow T selection | 1.1.8 |  |  | installer - do not change |
| `678c` | DHW high priority temp threshold | 1.4.0–1.4.6 |  |  | installer - do not change |
| `6f8c` | Release integral threshold | 1.3.4 | °C·min | Release integral: heater on threshold. Used only with 1.3.2 = 5. 200 here (raw value, no divider). | installer - do not change |
| `708c` | Reset integral threshold | 1.3.5 | °C·min | Reset integral: heater off threshold. Used only with 1.3.2 = 5. 30 here (raw value, no divider). | installer - do not change |
| `ce8d` | ODU type | 1.0.1 |  |  | installer - do not change |
| `cf8d` | DHW active resistance stages | 1.4.0–1.4.6 |  |  | installer - do not change |
| `d08d` | DHW operation mode | 1.9.3 |  |  | installer |
| `d18d` | IDU type | 1.0.0 |  |  | installer - do not change |
| `d58d` | Tank management | 1.0.2 |  |  | installer - do not change |
| `da8d` | Delay timer | 1.3.3 | min | Delay before the backup heater may join in. Used only with 1.3.2 = 5. 120 here. | installer - do not change |
| `dd8d` | AUX input 2 function (Sensys 1.1.4) | 1.1.3 / 1.1.4 |  | 0=None;1=Humidistat;2=Heat/cool by external control;3=Room thermostat HC3;4=Safety thermostat;5=Photovoltaic… | installer - do not change |
| `008f` | OpenTherm gateway activation | 1.20.2 / 1.20.3 |  |  | installer - do not change |
| `638f` | HP disabling out temp DHW | 1.5.2–1.5.4 |  |  | installer - do not change |
| `6e8f` | Buffer reduced setpoint heating | 20.3.1 | °C ÷10 |  | user |
| `c38f` | Electric heat sources blocking type | 1.1.5 |  |  | installer - do not change |
| `c58f` | Antifreeze HP circulator control | 1.6.0–1.6.4 |  |  | installer - do not change |
| `cb8f` | DHW rating mode | 1.12.8 |  |  | installer - do not change |
| `cc8f` | Humidity alarm threshold | 1.8.0–1.8.4 |  |  | installer - do not change |
| `cd8f` | Humidity alarm hysteresis | 1.8.0–1.8.4 |  |  | installer - do not change |
| `0191` | Zone 1 heat request | 4.3.4 |  | 0=no;1=yes | read-only |
| `0291` | Zone 2 heat request | 5.3.4 |  | 0=no;1=yes | read-only |
| `0391` | Zone 3 heat request | 6.3.4 |  | 0=no;1=yes | read-only |
| `6996` | Zone 1 current room setpoint | 4.3.1 | °C ÷10 |  | read-only |
| `6a96` | Zone 2 current room setpoint | 5.3.1 | °C ÷10 |  | read-only |
| `6b96` | Zone 3 current room setpoint | 6.3.1 | °C ÷10 |  | read-only |
| `6197` | Zone 1 current flow temperature target | 4.3.8 | °C ÷10 |  | read-only |
| `6297` | Zone 2 current flow temperature target | 5.3.8 | °C ÷10 |  | read-only |
| `6397` | Zone 3 current flow temperature target | 6.3.8 | °C ÷10 |  | read-only |
| `d99c` | Buffer setpoint level |  |  | 1 = reduced, 2 = comfort. 1 byte. Changes within ~1 min of each edge of the buffer time program. | read-only |
| `759e` | Buffer high sensor | 20.1.2 / 20.1.0 | °C ÷10 |  | read-only |
| `769e` | Buffer low sensor | 20.1.2 / 20.1.0 | °C ÷10 |  | read-only |
| `649f` | Buffer setpoint in effect |  | °C ÷10 | Setpoint the energy manager currently applies to the buffer: comfort or reduced, following the buffer time pro… | read-only |
| `40d1` | HP running hours | 13.7.0 | h |  | read-only |
| `51d1` | Resistor 1/2/3 running hours | 1.14.3–1.14.5 | h |  | read-only |
| `52d1` | Resistor 1/2/3 running hours | 1.14.3–1.14.5 | h |  | read-only |
| `53d1` | Resistor 1/2/3 running hours | 1.14.3–1.14.5 | h |  | read-only |
| `54d1` | Cooling running hours | 1.14.1 / 1.14.2 / 1.14.6 | h |  | read-only |
| `55d1` | Heating running hours | 1.14.1 / 1.14.2 / 1.14.6 | h |  | read-only |
| `56d1` | DHW running hours | 1.14.1 / 1.14.2 / 1.14.6 | h |  | read-only |
| `5ad1` | Buffer charge hours heating, h/10 (Sensys 20.2.2) | 20.2.2 / 20.2.3 | h |  | read-only |
| `5bd1` | Buffer charge hours cooling, h/10 (Sensys 20.2.3) | 20.2.2 / 20.2.3 | h |  | read-only |
| `52d9` | Electricity used for heating, low word |  | kWh ÷360 | Low 16 bits of a 32-bit counter (with 53d9). Integrates 7c4f during heating; backup heater not counted. Updat… | read-only |
| `53d9` | Electricity used for heating, high word |  | kWh ÷360 | High 16 bits, see 52d9. | read-only |
| `54d9` | Electricity used for DHW, low word |  | kWh ÷360 | Low 16 bits of a 32-bit counter (with 55d9). Same rules as 52d9. | read-only |
| `55d9` | Electricity used for DHW, high word |  | kWh ÷360 | High 16 bits, see 54d9. | read-only |
| `4ada` | Backup heater energy, space heating, low word |  | kWh ÷360 | Low 16 bits of a 32-bit counter (with 4bda), unsigned, for space heating. Read by Sensys every 2 h. Not includ… | read-only |
| `4bda` | Backup heater energy, space heating, high word |  | kWh ÷360 | High 16 bits, see 4ada. | read-only |
| `4cda` | Backup heater energy, DHW, low word |  | kWh ÷360 | Low 16 bits of a 32-bit counter (with 4dda), unsigned, for DHW, boost and thermal cleanse. Read by Sensys ever… | read-only |
| `4dda` | Backup heater energy, DHW, high word |  | kWh ÷360 | High 16 bits, see 4cda. | read-only |
| `42f7` | Energy manager configuration revision |  |  | 2 bytes [18][N]: N grows by one with each energy manager parameter write. First byte always 0x18. | read-only |
| `ccf7` | Buffer status | 20.1.4 |  | 0=absent;1=disabled;2=off;3=charged;4=charge_request;5=antifreeze;6=antifreeze;7=high_probe_error;8=overtempe… | read-only |
| `d4f7` | Hydraulic scheme diagnostic | 1.16.1 |  |  |  |
| `d8f8` | Tank electric heater | 1.18.1 |  |  |  |
| `4bfd` | Backup heater stages running (bit field) |  |  | Backup heater stages: 10 = off, 11 = stage 1 (2 kW), 15 = both stages (4 kW). Bit 0 = stage 1, bit 2 = stage 2… | read-only |
| `4dfd` | Quiet mode / DHW boost flags | ? |  | 01=normal;02=quiet;05=boost pending;09=boost | unknown effect - do not write |

### Hypotheses

| ID | Label | Basis | Seen here |
|---|---|---|---|
| `1903` | heatpump anode | menu number from koszoaron (other Nimbus unit) \| confirmed on another Nimbus installation (koszoaron); not verified here | `00 01` |
| `0007` | timer prog 1 day part 1 | named in: ysard | – |
| `6213` | DHW sensor raw value? (6213) | 30.11–15.12.2026: follows 7017 (DHW tank) about 3 °C below it and drops further when hot water is drawn (17–30 °C against 35–44 °C). Other units show 778–3487 here, so the meaning may differ by model \| 27.12.2026: fell from 47.7 to 40.9 and from 49.0 to 41.0 during two DHW boost runs while the tank (7747) rose to 66 °C, and took about 4 h to recover; fits a lower tank sensor that sees cold inlet water, not confirmed \| 28.12.2026: on a Nimbus FS 80 S (this repo's issue #23) 1288–1467, falling during DHW heating and rising while the tank cools, the same direction as here on 27.12; so probably a raw sensor value (NTC resistance or ADC count), not °C/10 | `e301 df01 e901` |
| `0120` | heating enabled | confirmed on another Nimbus installation (koszoaron); not verified here \| value list from ysard (unchecked here) | `01` |
| `0220` | dhw enabled | named in: claytonn73, hesselonline, koszoaron, tweetgeek, wrongisthenewright, ysard | `01` |
| `0f20` | celectic status | named in: koszoaron, ysard | `00` |
| `1521` | Unknown flag 1521 (0..1) | our register catalogue: candidate, not verified | `01` |
| `7522` | – | our register catalogue: candidate, not verified | – |
| `0f23` | cooling enabled | named in: claytonn73, koszoaron, tweetgeek, wrongisthenewright | `00` |
| `6824` | buffer offset compensation heating | named in: claytonn73, koszoaron | `0000` |
| `6924` | buffer offset compensation cooling | named in: claytonn73, koszoaron | `0000` |
| `6a24` | ch switch off offset | named in: claytonn73, koszoaron | `0000` |
| `6b24` | cooling switch off offset | named in: claytonn73, koszoaron | `0000` |
| `dc28` | hydraulic scheme | menu number from koszoaron (other Nimbus unit) \| value list as given by koszoaron (unchecked here) \| confirmed on anoth… | `fe` |
| `cc2a` | aux 1 afr | our register catalogue lists it in a group ("cc2a / d32a / db8d / dc8d"); group confirmed, this member not individually… | `00` |
| `cf2a` | Manual mode 1 (activation + outputs) | our register catalogue lists it in a group ("cf2a, 00f3–07f3, 0cf4–0ef4, 01f5–03f5"); group confirmed, this member not… | `00` |
| `d32a` | aux 2 afr mean | our register catalogue lists it in a group ("cc2a / d32a / db8d / dc8d"); group confirmed, this member not individually… | `00` |
| `682e` | buffer sg ready setpoint | menu number from koszoaron (other Nimbus unit) \| confirmed on another Nimbus installation (koszoaron); not verified here | `9001` |
| `6a2e` | buffer pv offset | menu number from koszoaron (other Nimbus unit) \| confirmed on another Nimbus installation (koszoaron); not verified here | `0000` |
| `752e` | buffer comfort setpoint cooling | menu number from koszoaron (other Nimbus unit) \| confirmed on another Nimbus installation (koszoaron); not verified here | `b400` |
| `d140` | Configuration change counter | same value on this device over the whole capture; read first in most multi-reads (all upstream configs treat it as a co… | `ff` |
| `d346` | – | our register catalogue: candidate, not verified | `00` |
| `404b` | – | our register catalogue: candidate, not verified | – |
| `fd4c` | – | our register catalogue: candidate, not verified | – |
| `6971` | heat slope 3 | named in: claytonn73, koszoaron | `0000` |
| `7071` | z1 cooling flow temp | menu number from koszoaron (other Nimbus unit) \| confirmed on another Nimbus installation (koszoaron); not verified here | `4600` |
| `7171` | z1 cool water max temp | menu number from koszoaron (other Nimbus unit) \| confirmed on another Nimbus installation (koszoaron); not verified here | `7800` |
| `7271` | broadcast 7271 | named in: claytonn73, koszoaron | `9600` |
| `7371` | z1 cool water min temp | menu number from koszoaron (other Nimbus unit) \| confirmed on another Nimbus installation (koszoaron); not verified here | `4600` |
| `7571` | z1 cooling curve offset | menu number from koszoaron (other Nimbus unit) \| confirmed on another Nimbus installation (koszoaron); not verified here | `0000` |
| `7671` | z1 cool slope | menu number from koszoaron (other Nimbus unit) \| confirmed on another Nimbus installation (koszoaron); not verified here | `1900 0100` |
| `7072` | z2 cool setpoint temp set | named in: claytonn73, koszoaron, tweetgeek, wrongisthenewright | `b400` |
| `7172` | z2 cool water max temp | named in: claytonn73, koszoaron, tweetgeek, wrongisthenewright | `e600` |
| `7372` | z2 cool water min temp | named in: claytonn73, koszoaron, tweetgeek, wrongisthenewright | `b400` |
| `7572` | z2 cool offset | named in: claytonn73, koszoaron, tweetgeek, wrongisthenewright | `0000` |
| `7672` | z2 cool slope | named in: claytonn73, koszoaron, tweetgeek, wrongisthenewright | `1400` |
| `7073` | z3 cool setpoint temp set | named in: claytonn73, koszoaron, tweetgeek, wrongisthenewright | `4600` |
| `7173` | z3 cool water max temp | named in: claytonn73, koszoaron, tweetgeek, wrongisthenewright | `7800` |
| `7373` | z3 cool water min temp | named in: claytonn73, koszoaron, tweetgeek, wrongisthenewright | `4600` |
| `7573` | z3 cool offset | named in: claytonn73, koszoaron, tweetgeek, wrongisthenewright | `0000` |
| `7673` | z3 cool slope | named in: claytonn73, koszoaron, tweetgeek, wrongisthenewright | `1900` |
| `6274` | z4 comfort temp | named in: claytonn73, koszoaron | `be00` |
| `6374` | dump zones 7 | named in: claytonn73, koszoaron, ysard | `8200` |
| `6774` | dump zones 14 | named in: koszoaron, ysard | `c800` |
| `7574` | broadcast 7574 | named in: claytonn73, koszoaron | `0000` |
| `6075` | dump zones 2 | named in: koszoaron, ysard | `5802` |
| `6275` | z5 comfort temp | named in: claytonn73, koszoaron | `be00` |
| `6375` | z5 reduced temp | named in: claytonn73, koszoaron | `8200` |
| `6475` | dump zones 9 | named in: koszoaron, ysard | `0000` |
| `6a75` | Zone 5 heating curve slope (zone not used here) | named from the ID structure (same parameter number as 6a71 / 6a72 in zones 1 / 2); not checked, upstream names differ \| constant in the 15.11–09.12.2026 capture | `9600` |
| `7075` | broadcast 7075 | named in: claytonn73, koszoaron | `4600` |
| `6176` | Zone 6 minimum flow temperature (zone not used here) | named from the ID structure (same parameter number as 6171 / 6172 in zones 1 / 2; matches z6_lwt_min in our edited ariston.csv); not checked, upstream names differ \| constant in the 15.11–09.12.2026 capture | `c800` |
| `6276` | z6 comfort temp | named in: claytonn73, koszoaron | `be00` |
| `6376` | z6 reduced temp | named in: claytonn73, koszoaron | `8200` |
| `6576` | dump zones 11 | named in: koszoaron, ysard | `9001` |
| `6a76` | Zone 6 heating curve slope (zone not used here) | named from the ID structure (same parameter number as 6a71 / 6a72 in zones 1 / 2); not checked, upstream names differ \| constant in the 15.11–09.12.2026 capture | `9600` |
| `7976` | broadcast 7976 | named in: claytonn73, koszoaron | `c800` |
| `d079` | heating type | named in: claytonn73, koszoaron | `01 dc` |
| `d179` | building isolation level | named in: claytonn73, koszoaron | `00` |
| `d279` | building size | named in: claytonn73, koszoaron | `00` |
| `d379` | room influence | named in: claytonn73, koszoaron | `00` |
| `d479` | name | named in: claytonn73, koszoaron | `00` |
| `d07a` | heating type | named in: claytonn73, koszoaron | `00` |
| `d17a` | building isolation level | named in: claytonn73, koszoaron | `00` |
| `d27a` | building size | named in: claytonn73, koszoaron | `00` |
| `d37a` | room influence | named in: claytonn73, koszoaron | `00` |
| `d47a` | name | named in: claytonn73, koszoaron | `00` |
| `d07b` | heating type | named in: claytonn73, koszoaron | `01` |
| `d17b` | building isolation level | named in: claytonn73, koszoaron | `00` |
| `d27b` | building size | named in: claytonn73, koszoaron | `00` |
| `d37b` | room influence | named in: claytonn73, koszoaron | `00` |
| `d47b` | name | named in: claytonn73, koszoaron | `00` |
| `da7b` | z1 humidity control threshold | named in: claytonn73, koszoaron | `46` |
| `db7b` | z1 humidity control hysterisis | named in: claytonn73, koszoaron | `0a` |
| `c07c` | broadcast c07c | named in: claytonn73, koszoaron | `01` |
| `c67c` | unknown c67c limits | named in: claytonn73, koszoaron | `02` |
| `c07d` | thermoregulation 2 | named in: koszoaron, ysard | `01` |
| `c67d` | unknown c67d limits | named in: claytonn73, koszoaron | `02` |
| `c27e` | thermoregulation 4 | named in: koszoaron, ysard | `0a` |
| `c67e` | unknown c67e limits | named in: claytonn73, koszoaron | `02` |
| `c97e` | Zone 6 setting (zone not used here) | named from the ID structure (same parameter number as c979 in zone 1, whose meaning is unknown); not checked, upstream names differ \| constant in the 15.11–09.12.2026 capture | `00` |
| `0681` | z1 cool temp range | menu number from koszoaron (other Nimbus unit) \| confirmed on another Nimbus installation (koszoaron); not verified her… | `00` |
| `0981` | slope adaptation | named in: claytonn73, koszoaron | `00` |
| `0682` | z2 cool temp range | value list from wrongisthenewright (unchecked here) | `01` |
| `0982` | slope adaptation | named in: claytonn73, koszoaron | `00` |
| `0683` | z3 cool temp range | value list from wrongisthenewright (unchecked here) | `00` |
| `0983` | slope adaptation | named in: claytonn73, koszoaron | `00` |
| `0084` | z4 heat temp range | named in: hesselonline, koszoaron | `01` |
| `0085` | z5 heat temp range | value list from wrongisthenewright (unchecked here) | `01` |
| `1888` | buffer solar integration | named in: claytonn73, koszoaron | `00` |
| `1f88` | exogel kit activation | Sensys menu 1.12.x "(two more flags) (group)" read while photographing (16.11) | `00` |
| `db89` | thermo logic | named in: claytonn73, koszoaron, neske | `00` |
| `d28d` | buffer integration scheme | named in: claytonn73, koszoaron | `01` |
| `db8d` | aux output 3 | our register catalogue lists it in a group ("cc2a / d32a / db8d / dc8d"); group confirmed, this member not individually… | `00` |
| `dc8d` | aux output 4 | our register catalogue lists it in a group ("cc2a / d32a / db8d / dc8d"); group confirmed, this member not individually… | `00` |
| `7c8e` | climatic zone | named in: claytonn73, koszoaron | `0000` |
| `6d8f` | buffer reduced temperature cooling | named in: claytonn73, koszoaron | `e600` |
| `0491` | heat request z4 | named in: hesselonline, koszoaron | `00` |
| `0591` | ign6 | value list from ysard (unchecked here) | `00` |
| `0691` | heat request z6 | named in: claytonn73, hesselonline, koszoaron | `00` |
| `c194` | Zone 1 active temperature level | koszoaron's value list (0 off, 1 time program, 2 manual) does not fit \| 28.12.2026: on a Nimbus FS 80 S (this repo's issue #23) 79 of 79 samples match the zone 1 room setpoint 6996 (0 with 5 °C frost protection, 1 with 10 °C reduced, 2 with 27 °C comfort), while c294–c694 stayed 2. Here: always 2 while 6996 is at the comfort setpoint 17.0 °C, and 0 only when the whole system was switched off (18.–20.11.2026, together with c294–c694); 1 never seen here \| 29.12.2026, 3-zone Nimbus Compact log (lvitya586/NetBridge issue #1): 0 there, like c294–c594, while that system was in holiday mode (2071 away until 19.03.2027) with all room setpoints 6996…6e96 at 5.0 °C | `02 00` |
| `c294` | Zone 2 active temperature level | also listed, unnamed, by koszoaron \| 28.12.2026: probably the zone 2 counterpart of c194 (zone 1 active level, see there): 2 here, and 0 together with c194 when the whole system was switched off (18.–20.11.2026); only zone 1 exists on this installation \| 29.12.2026, 3-zone Nimbus Compact log (lvitya586/NetBridge issue #1): the zone 2 room unit (Cube at f0) asks the energy manager for c294 with a broadcast 2000 read every ~64 s and gets 0 (holiday mode); a room unit asking for its own zone's level fits the meaning | `02 00` |
| `c394` | Zone 3 active temperature level | also listed, unnamed, by koszoaron \| 28.12.2026: probably the zone 3 counterpart of c194 (zone 1 active level, see there): 2 here, and 0 together with c194 when the whole system was switched off (18.–20.11.2026); only zone 1 exists on this installation \| 29.12.2026, 3-zone Nimbus Compact log (lvitya586/NetBridge issue #1): the zone 3 room unit (Cube at 01) asks the energy manager for c394 with a broadcast 2000 read every ~64 s and gets 0 (holiday mode) | `02 00` |
| `c494` | Zone 4 active temperature level | also listed, unnamed, by koszoaron \| 28.12.2026: probably the zone 4 counterpart of c194 (zone 1 active level, see there): 2 here, and 0 together with c194 when the whole system was switched off (18.–20.11.2026); only zone 1 exists on this installation | `02 00` |
| `c594` | Zone 5 active temperature level | also listed, unnamed, by koszoaron \| 28.12.2026: probably the zone 5 counterpart of c194 (zone 1 active level, see there): 2 here, and 0 together with c194 when the whole system was switched off (18.–20.11.2026); only zone 1 exists on this installation | `02 00` |
| `c694` | Zone 6 active temperature level | also listed, unnamed, by koszoaron \| 28.12.2026: probably the zone 6 counterpart of c194 (zone 1 active level, see there): 2 here, and 0 together with c194 when the whole system was switched off (18.–20.11.2026); only zone 1 exists on this installation | `02 00` |
| `d394` | broadcast d394 | named in: claytonn73, koszoaron | `02` |
| `6c96` | zone setpoints5 | named in: claytonn73, koszoaron | `be00 3200 0000` |
| `6d96` | zone setpoints2 | named in: claytonn73, koszoaron | `be00 3200 0000` |
| `6e96` | z6 room setpoint | named in: claytonn73, koszoaron | `be00 3200 0000` |
| `6497` | Zone 4 current flow temperature target (zone not used) | named in: koszoaron, ysard \| 29.12.2026: same ID family as the confirmed zone flow targets 6197–6397 (type T3, O = 1…6, group 97); zones that are not set up show 58.0 °C, here zones 3–6 and on a 3-zone Nimbus Compact (lvitya586/NetBridge issue #1 log) zones 4–6 (its zones 1–3 showed 35.0 °C); so the upstream name "hot water target temp 2" probably does not fit \| lvitya586/NetBridge 2038 reference (object model): 6197…6797 is one first-byte instance family with base 60, like 0990…0e90 (base 08) and c194…c794 (base c0) | `4402` |
| `6597` | Zone 5 current flow temperature target (zone not used) | also listed, unnamed, by koszoaron \| 29.12.2026: same ID family as the confirmed zone flow targets 6197–6397 (type T3, O = 1…6, group 97); zones that are not set up show 58.0 °C, here zones 3–6 and on a 3-zone Nimbus Compact (lvitya586/NetBridge issue #1 log) zones 4–6 (its zones 1–3 showed 35.0 °C) \| lvitya586/NetBridge 2038 reference (object model): 6197…6797 is one first-byte instance family with base 60, like 0990…0e90 (base 08) and c194…c794 (base c0) | `4402` |
| `6697` | Zone 6 current flow temperature target (zone not used) | also listed, unnamed, by koszoaron \| 29.12.2026: same ID family as the confirmed zone flow targets 6197–6397 (type T3, O = 1…6, group 97); zones that are not set up show 58.0 °C, here zones 3–6 and on a 3-zone Nimbus Compact (lvitya586/NetBridge issue #1 log) zones 4–6 (its zones 1–3 showed 35.0 °C) \| lvitya586/NetBridge 2038 reference (object model): 6197…6797 is one first-byte instance family with base 60, like 0990…0e90 (base 08) and c194…c794 (base c0) | `4402` |
| `489d` | broadcast 489d | constant in the 15.11–09.12.2026 capture \| first byte 0x48 means an unsigned counter-type value (see "How an ID is built" in protocol-notes.md), so probably not a temperature \| 29.12.2026: the same constant bytes 00 3f from the energy manager on a 3-zone Nimbus Compact (lvitya586/NetBridge issue #1 log) | `003f` |
| `c9c1` | Same value as Sensys 489d (low byte) | 16.–17.12.2026: 33–39, slowly varying; weak correlation only (r = −0.60 with the flow setpoint), so "humidity" is not verified \| 20.–27.12.2026: always the low byte of the Sensys broadcast 489d (296 → 40), so both carry the same value; does not follow the house humidity sensors (40–48 %) \| 28.12.2026: the same on a Nimbus FS 80 S (this repo's issue #23): Sensys 489d 298–305, c9c1 40–49, 48 of 50 pairs are exact low-byte matches \| 29.12.2026: also on a 3-zone Nimbus Compact (lvitya586/NetBridge issue #1 log): 60 = low byte of its Sensys 489d (316), so three installations match | `26 25 27` |
| `cac1` | humidity | named in: claytonn73, koszoaron | `00` |
| `cbc1` | humidity | named in: claytonn73, koszoaron | `00` |
| `4bd1` | hours burner on CH | named in: claytonn73, koszoaron, wrongisthenewright, ysard | – |
| `46d9` | energy | decoded in our local ebusd file, not yet cross-checked | `0000` |
| `47d9` | energy | high word of a 32-bit value (our local ebusd file) \| decoded in our local ebusd file, not yet cross-checked | `0000` |
| `48d9` | energy | decoded in our local ebusd file, not yet cross-checked | `0000` |
| `49d9` | energy | high word of a 32-bit value (our local ebusd file) \| decoded in our local ebusd file, not yet cross-checked | `0000` |
| `56d9` | energy | decoded in our local ebusd file, not yet cross-checked | `0000` |
| `57d9` | energy | high word of a 32-bit value (our local ebusd file) \| decoded in our local ebusd file, not yet cross-checked | `0000` |
| `5cd9` | value | decoded in our local ebusd file, not yet cross-checked | `0000` |
| `5dd9` | value | high word of a 32-bit value (our local ebusd file) \| decoded in our local ebusd file, not yet cross-checked | `0000` |
| `fde3` | – | our register catalogue: candidate, not verified | – |
| `c0f2` | unknown s2l c0f2 | named in: claytonn73, koszoaron | `05` |
| `00f3` | Manual mode 1 (activation + outputs) | our register catalogue lists it in a group ("cf2a, 00f3–07f3, 0cf4–0ef4, 01f5–03f5"); group confirmed, this member not… | `00` |
| `01f3` | manual mode diverter valve control | our register catalogue lists it in a group ("cf2a, 00f3–07f3, 0cf4–0ef4, 01f5–03f5"); group confirmed, this member not… | `00` |
| `02f3` | manual mode diverter valve cooling | our register catalogue lists it in a group ("cf2a, 00f3–07f3, 0cf4–0ef4, 01f5–03f5"); group confirmed, this member not… | `00` |
| `03f3` | manual mode auxiliary circulator | our register catalogue lists it in a group ("cf2a, 00f3–07f3, 0cf4–0ef4, 01f5–03f5"); group confirmed, this member not… | `00` |
| `04f3` | – | our register catalogue lists it in a group ("cf2a, 00f3–07f3, 0cf4–0ef4, 01f5–03f5"); group confirmed, this member not… | `00` |
| `05f3` | – | our register catalogue lists it in a group ("cf2a, 00f3–07f3, 0cf4–0ef4, 01f5–03f5"); group confirmed, this member not… | `00` |
| `06f3` | Manual mode 1 (activation + outputs) | our register catalogue lists it in a group ("cf2a, 00f3–07f3, 0cf4–0ef4, 01f5–03f5"); group confirmed, this member not… | `00` |
| `07f3` | Manual mode 2 | our register catalogue lists it in a group ("cf2a, 00f3–07f3, 0cf4–0ef4, 01f5–03f5"); group confirmed, this member not… | `00` |
| `0cf4` | Manual mode 1 (activation + outputs) | our register catalogue lists it in a group ("cf2a, 00f3–07f3, 0cf4–0ef4, 01f5–03f5"); group confirmed, this member not… | `00` |
| `0df4` | Manual mode 1 (activation + outputs) | our register catalogue lists it in a group ("cf2a, 00f3–07f3, 0cf4–0ef4, 01f5–03f5"); group confirmed, this member not… | `00` |
| `0ef4` | Manual mode 2 | our register catalogue lists it in a group ("cf2a, 00f3–07f3, 0cf4–0ef4, 01f5–03f5"); group confirmed, this member not… | `00` |
| `01f5` | Manual mode 2 | our register catalogue lists it in a group ("cf2a, 00f3–07f3, 0cf4–0ef4, 01f5–03f5"); group confirmed, this member not… | `00` |
| `02f5` | – | our register catalogue lists it in a group ("cf2a, 00f3–07f3, 0cf4–0ef4, 01f5–03f5"); group confirmed, this member not… | `00` |
| `03f5` | Manual mode 2 | our register catalogue lists it in a group ("cf2a, 00f3–07f3, 0cf4–0ef4, 01f5–03f5"); group confirmed, this member not… | `00` |
| `c3f8` | – | our register catalogue: candidate, not verified | `00` |
| `c5f8` | – | our register catalogue: candidate, not verified | `00` |
| `c6f8` | – | our register catalogue: candidate, not verified | `00` |
| `4ffd` | broadcast 4ffd | our register catalogue: candidate, not verified | `0000` |
| `74fd` | System flow temperature (74fd) | 16.–17.12.2026: r = 0.98 against 7610 on a 1-minute grid. Not shown in a Sensys menu we know of, so not confirmed. \| 28.12.2026: the same on a Nimbus FS 80 S (this repo's issue #23): r = 0.995 against 7610, median difference −0.3 °C | `7501 7201 7401` |

### Unknown and unsupported

| ID | Status | Bus behaviour | Typical value |
|---|---|---|---|
| `ce00` | unknown | Broadcast (200e); frames sent by energy manager (13); constant raw value 00. | 0 |
| `2c01` | unknown | Broadcast (200e); frames sent by energy manager (13); constant raw value 00. | 0 |
| `c001` | unknown | Broadcast (200e); frames sent by energy manager (13); constant raw value 00. | 0 |
| `c003` | unknown | Broadcast (200e); frames sent by energy manager (13); constant raw value 00. | 0 |
| `c603` | unknown | Broadcast (200e); frames sent by energy manager (13); constant raw value 00. | 0 |
| `031f` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `041f` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `051f` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `061f` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `da27` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 03. | 3 |
| `db27` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 03. | 3 |
| `dc27` | unsupported | Requested, never answered; frames sent by Light Gateway (7f). | – |
| `d02a` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 02. | 2 |
| `d12a` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `412f` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `c02f` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `c12f` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `8943` | unknown | Requested, never answered; frames sent by Sensys (10). | – |
| `da46` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value a0. | 160 |
| `dc46` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value a0. | 160 |
| `de46` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value a0. | 160 |
| `6447` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `774a` | unknown | Requested, never answered; frames sent by Light Gateway (7f). | – |
| `c74b` | unsupported | Requested, never answered; frames sent by Light Gateway (7f). | – |
| `fd4d` | unknown | Requested, never answered; frames sent by Sensys (10). | – |
| `6671` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value c201. | 450 (45.0) |
| `6771` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value c800. | 200 (20.0) |
| `6b71` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6c71` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `7471` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 4600. | 70 (7.0) |
| `6672` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value c201. | 450 (45.0) |
| `6772` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value c800. | 200 (20.0) |
| `6972` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6b72` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6c72` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `7272` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value e600. | 230 (23.0) |
| `7472` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 9600. | 150 (15.0) |
| `6673` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value bc02. | 700 (70.0) |
| `6773` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value c800. | 200 (20.0) |
| `6973` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6b73` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6c73` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `7273` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 9600. | 150 (15.0) |
| `7473` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 4600. | 70 (7.0) |
| `6074` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 5802. | 600 (60.0) |
| `6174` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value c800. | 200 (20.0) |
| `6474` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6574` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 9001. | 400 (40.0) |
| `6674` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value bc02. | 700 (70.0) |
| `6974` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6a74` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 9600. | 150 (15.0) |
| `6b74` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6c74` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `7074` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 4600. | 70 (7.0) |
| `7174` | unknown | Broadcast (2020); frames sent by energy manager (13); 2 distinct raw values. | 120 (12.0) |
| `7274` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 9600. | 150 (15.0) |
| `7374` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 4600. | 70 (7.0) |
| `7474` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 4600. | 70 (7.0) |
| `7674` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 1900. | 25 (2.5) |
| `7974` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value c800. | 200 (20.0) |
| `7a74` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 2c01. | 300 (30.0) |
| `6175` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value c800. | 200 (20.0) |
| `6575` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 9001. | 400 (40.0) |
| `6675` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value bc02. | 700 (70.0) |
| `6775` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value c800. | 200 (20.0) |
| `6975` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6b75` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6c75` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `7175` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 7800. | 120 (12.0) |
| `7275` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 9600. | 150 (15.0) |
| `7375` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 4600. | 70 (7.0) |
| `7475` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 4600. | 70 (7.0) |
| `7575` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `7675` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 1900. | 25 (2.5) |
| `7975` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value c800. | 200 (20.0) |
| `7a75` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 2c01. | 300 (30.0) |
| `6076` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 5802. | 600 (60.0) |
| `6476` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6676` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value bc02. | 700 (70.0) |
| `6776` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value c800. | 200 (20.0) |
| `6976` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6b76` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6c76` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `7076` | unknown | Broadcast (2020); frames sent by energy manager (13); 2 distinct raw values. | 70 (7.0) |
| `7176` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 7800. | 120 (12.0) |
| `7276` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 9600. | 150 (15.0) |
| `7376` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 4600. | 70 (7.0) |
| `7476` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 4600. | 70 (7.0) |
| `7576` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `7676` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 1900. | 25 (2.5) |
| `7a76` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 2c01. | 300 (30.0) |
| `0277` | unknown | Requested, never answered; frames sent by Light Gateway (7f). | – |
| `c979` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d679` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 01. | 1 |
| `d879` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d979` | unknown | Broadcast (2020); frames sent by energy manager (13); 2 distinct raw values. | 0 |
| `da79` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 46. | 70 |
| `db79` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0a. | 10 |
| `c97a` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d67a` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 01. | 1 |
| `d87a` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d97a` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `da7a` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 46. | 70 |
| `db7a` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0a. | 10 |
| `c97b` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d67b` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 01. | 1 |
| `d87b` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d97b` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `c27c` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0a. | 10 |
| `c97c` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `ce7c` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d07c` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 01. | 1 |
| `d17c` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d27c` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d37c` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d47c` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d57c` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 02. | 2 |
| `d67c` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 01. | 1 |
| `d87c` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d97c` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `da7c` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 46. | 70 |
| `db7c` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0a. | 10 |
| `c27d` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0a. | 10 |
| `c97d` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `ce7d` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d07d` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 01. | 1 |
| `d17d` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d27d` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d37d` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d47d` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d57d` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 02. | 2 |
| `d67d` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 01. | 1 |
| `d87d` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d97d` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `da7d` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 46. | 70 |
| `db7d` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0a. | 10 |
| `c07e` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 01. | 1 |
| `ce7e` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d07e` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 01. | 1 |
| `d17e` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d27e` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d37e` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d47e` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d57e` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 02. | 2 |
| `d67e` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 01. | 1 |
| `d87e` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d97e` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `da7e` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 46. | 70 |
| `db7e` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0a. | 10 |
| `0281` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 01. | 1 |
| `0a81` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `0282` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 01. | 1 |
| `0a82` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `6382` | unknown | Broadcast (200e); frames sent by energy manager (13); constant raw value 0064. | 25600 (2560.0) |
| `0283` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 01. | 1 |
| `0a83` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `0284` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 01. | 1 |
| `0684` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `0784` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `0884` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `0984` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `0a84` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `0285` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 01. | 1 |
| `0685` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `0785` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `0885` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `0985` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `0a85` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `0086` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 01. | 1 |
| `0286` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 01. | 1 |
| `0686` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `0786` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `0886` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `0986` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `0a86` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d689` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 04. | 4 |
| `708a` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0500. | 5 (0.5) |
| `718a` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 1e00. | 30 (3.0) |
| `d38d` | unknown | Broadcast (200f, 2020); asked for with broadcast reads; frames sent by energy manager (13); constant raw value 00. | 0 |
| `6f8f` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 3200. | 50 (5.0) |
| `c48f` | unknown | Broadcast (2020); frames sent by energy manager (13); 2 distinct raw values. | 1 |
| `d194` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 05. | 5 |
| `d294` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 03. | 3 |
| `d494` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 02. | 2 |
| `d594` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 02. | 2 |
| `d694` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 02. | 2 |
| `d994` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `da94` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `db94` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `dc94` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `dd94` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `de94` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d995` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `da95` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `db95` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `dc95` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `dd95` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `de95` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `cf9c` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `da9c` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value a0. | 160 |
| `fda5` | unknown | Requested, never answered; frames sent by Sensys (10). | – |
| `62aa` | unknown | Broadcast (200e); frames sent by energy manager (13); constant raw value 0064. | 25600 (2560.0) |
| `ccc1` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `cdc1` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `cec1` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `c9d1` | unknown | Requested, never answered; frames sent by Sensys (10). | – |
| `63d2` | unknown | Broadcast (200e); frames sent by energy manager (13); constant raw value 0064. | 25600 (2560.0) |
| `73d2` | unknown | Broadcast (200e); frames sent by energy manager (13); constant raw value 0064. | 25600 (2560.0) |
| `4eda` | unsupported | Requested, never answered; frames sent by Light Gateway (7f), Sensys (10). | – |
| `4fda` | unsupported | Requested, never answered; frames sent by Light Gateway (7f), Sensys (10). | – |
| `50da` | unsupported | Frames sent by Light Gateway (7f), Sensys (10). | – |
| `51da` | unsupported | Frames sent by Light Gateway (7f), Sensys (10). | – |
| `62e0` | unknown | Broadcast (200e); frames sent by energy manager (13); constant raw value 015e. | 24065 (2406.5) |
| `4ce3` | unknown | Requested, never answered; frames sent by Sensys (10). | – |
| `62e6` | unknown | Broadcast (200e); frames sent by energy manager (13); constant raw value 0064. | 25600 (2560.0) |
| `d1f2` | unknown | Broadcast (200f, 2010); asked for with broadcast reads; frames sent by energy manager (13); constant raw value 0b. | 11 |
| `d2f2` | unknown | Broadcast (200f, 2010); asked for with broadcast reads; frames sent by energy manager (13); constant raw value 08. | 8 |
| `d3f2` | unknown | Broadcast (200f, 2010); asked for with broadcast reads; frames sent by energy manager (13); constant raw value 03. | 3 |
| `daf2` | unknown | Broadcast (200f, 2010); asked for with broadcast reads; frames sent by energy manager (13); 2 distinct raw values. | 2 |
| `dcf2` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `dff7` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `c0f8` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `c1f8` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `c2f8` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `c4f8` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 00. | 0 |
| `c7f8` | unknown | Broadcast (2020); frames sent by energy manager (13); 2 distinct raw values. | 0 |
| `c8f8` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `cdf8` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 64. | 100 |
| `40fb` | unsupported | Frames sent by Light Gateway (7f). | – |
| `4cfd` | unknown | Answered to 2000 multi-reads; frames sent by Sensys (10); constant raw value 0000. Not shown in Sensys menus 1.16/1.17. | 0 (0.0) |
| `50fd` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value fd00. | 253 (25.3) |

## Light Gateway (slave 84)

54 IDs: 15 confirmed, 12 hypothesis, 15 unknown, 12 artefact.

### Confirmed

| ID | Label | Menu | Unit / ÷ | Values / notes | Writable |
|---|---|---|---|---|---|
| `7617` | Online outdoor temperature (Sensys 19.1.5) | 19.1.5 / 19.1.6 | °C ÷10 |  | read-only |
| `0921` | Wi-Fi on/off (Sensys 19.0.0) | 19.0.0 |  | 0=off;1=on | user (via Sensys) |
| `1421` | Internet time on/off (Sensys 19.0.3); with 1 Sensys ignores the clock from ebusd, 0 is needed but no longer enough (see protocol-notes) | 19.0.3 |  | 0=off;1=on | user (via Sensys) |
| `6126` | DHW comfort setpoint | 1.9.0 | °C ÷10 |  | user |
| `6226` | DHW reduced setpoint | 1.9.1 | °C ÷10 |  | user |
| `c028` | DHW comfort function | 1.9.2 |  | 0=off;1=by program;2=always | user |
| `692e` | Buffer comfort setpoint heating | 20.0.3 | °C ÷10 |  | user |
| `cc4b` | Connectivity status (Sensys 19.1.0) | 19.1.0 |  | 0=Off;1=Initialization;2=Idle;3=Access point initializing;4=Access point mode on;5=Station mode connecting;6=… | read-only |
| `6471` | Zone 1 heating curve offset | 4.2.3 | °C ÷10 |  | user |
| `c679` | Zone 1 mode (as confirmed by the energy manager) | main screen / app |  | 2=heat;3=auto | user |
| `0488` | Internet weather on/off (Sensys 19.0.4) | 19.0.4 |  | 0=off;1=on | user (via Sensys) |
| `c19a` | Online weather data (Sensys 19.1.6) | 19.1.5 / 19.1.6 |  |  | read-only |
| `c89c` | Software upgrade status (Sensys 19.1.4) | 19.1.2 / 19.1.4 |  | 0=Initialization;1=Waiting for Update;2=Updating Micro 1;3=Updating Micro 2 | read-only |
| `c3f0` | Wi-Fi signal level (Sensys 19.1.1) | 19.1.1 | % |  | read-only |
| `c4f0` | Active status (Sensys 19.1.2) | 19.1.2 / 19.1.4 |  | 0=not_connected;1=not_activated;2=activated | read-only |

### Hypotheses

| ID | Label | Basis | Seen here |
|---|---|---|---|
| `d140` | Configuration change counter | same value on this device over the whole capture; read first in most multi-reads (all upstream configs treat it as a co… | `01 08` |
| `0990` | z1 override active | confirmed on another Nimbus installation (koszoaron); not verified here \| 29.12.2026, 3-zone Nimbus Compact log (lvitya586/NetBridge issue #1): broadcast with 2020 by the zone 1 room unit (Sensys at 70); 0a90 and 0b90 come from the Cubes of zones 2 and 3, 0c90–0e90 from the gateway; always 0 there. The zone is in the O part of the ID (09…0e), as in the room setpoints 6996…6e96. Here the gateway sends all six because the Sensys (10) has no zone | `00` |
| `0a90` | Zone 2 counterpart of 0990 | named in: claytonn73, koszoaron \| 29.12.2026, 3-zone Nimbus Compact log (lvitya586/NetBridge issue #1): sent by the zone 2 Cube (master address f0), 0 | `00 93` |
| `0b90` | Zone 3 counterpart of 0990 | named in: claytonn73, koszoaron \| 29.12.2026, 3-zone Nimbus Compact log (lvitya586/NetBridge issue #1): sent by the zone 3 Cube (master address 01), 0 | `00 85` |
| `0c90` | Zone 4 counterpart of 0990 | named in: claytonn73, koszoaron \| 29.12.2026, 3-zone Nimbus Compact log (lvitya586/NetBridge issue #1): sent by the gateway (no room unit for zone 4), 0 | `00 e7` |
| `0d90` | Zone 5 counterpart of 0990 | named in: claytonn73, koszoaron \| 29.12.2026, 3-zone Nimbus Compact log (lvitya586/NetBridge issue #1): sent by the gateway (no room unit for zone 5), 0 | `00` |
| `0e90` | Zone 6 counterpart of 0990 | named in: claytonn73, koszoaron \| 29.12.2026, 3-zone Nimbus Compact log (lvitya586/NetBridge issue #1): sent by the gateway (no room unit for zone 6), 0 | `00 cb` |
| `9a92` | – | our register catalogue: candidate, not verified | – |
| `c8cc` | – | our register catalogue: candidate, not verified | – |
| `c0f2` | unknown s2l c0f2 | named in: claytonn73, koszoaron | `04` |
| `cff9` | broadcast cff9 | named in: claytonn73, koszoaron \| 29.12.2026, 3-zone Nimbus Compact log (lvitya586/NetBridge issue #1): sent by the Sensys at 70 (zone 1 room unit) instead of the gateway, value 101 (here 75), every ~25 s | `4b` |
| `d3f9` | broadcast d3f9 | named in: claytonn73, koszoaron \| 29.12.2026, 3-zone Nimbus Compact log (lvitya586/NetBridge issue #1): sent by the Sensys at 70 (zone 1 room unit) instead of the gateway, value 2, every 10 s | `02 00 f9` |

### Unknown and unsupported

| ID | Status | Bus behaviour | Typical value |
|---|---|---|---|
| `432f` | unknown | Broadcast (2020); frames sent by Light Gateway (7f); constant raw value 0000. | 0 (0.0) |
| `442f` | unknown | Broadcast (2020); frames sent by Light Gateway (7f); constant raw value 0000. | 0 (0.0) |
| `452f` | unknown | Broadcast (2020); frames sent by Light Gateway (7f); constant raw value 0000. | 0 (0.0) |
| `c48b` | unknown | Broadcast (2020); frames sent by Light Gateway (7f); constant raw value 00. | 0 |
| `c58b` | unknown | Broadcast (2020); frames sent by Light Gateway (7f); constant raw value 00. | 0 |
| `c68b` | unknown | Broadcast (2020); frames sent by Light Gateway (7f); constant raw value 00. | 0 |
| `c78b` | unknown | Broadcast (2020); frames sent by Light Gateway (7f); constant raw value 00. | 0 |
| `cc92` | unknown | Requested, never answered; frames sent by Sensys (10). | – |
| `cc9a` | unknown | Answered to 2000 multi-reads; frames sent by Sensys (10); constant raw value 00. | 0 |
| `cc9e` | unknown | Answered to 2000 multi-reads; frames sent by Sensys (10); constant raw value 00. | 0 |
| `40c8` | unknown | Requested, never answered; frames sent by Sensys (10). | – |
| `9ccc` | unknown | Requested, never answered; frames sent by Sensys (10). | – |
| `ccd1` | unknown | Requested, never answered; frames sent by Sensys (10). | – |
| `c5f0` | unknown | Answered to 2000 multi-reads; frames sent by Sensys (10); constant raw value 00. | 0 |
| `ddf2` | unknown | Broadcast (2010); frames sent by Light Gateway (7f); 3 distinct raw values. | 1 |

## Sensys HD (slave 15)

4 IDs: 2 confirmed, 2 hypothesis.

### Confirmed

| ID | Label | Menu | Unit / ÷ | Values / notes | Writable |
|---|---|---|---|---|---|
| `1023` | Cooling mode activation | 1.8.0–1.8.4 |  |  | installer - do not change |
| `7e2b` | DHW thermal cleanse start time 7e2b (Sensys 1.9.7) | 1.9.7 |  |  | user |

### Hypotheses

| ID | Label | Basis | Seen here |
|---|---|---|---|
| `489d` | broadcast 489d | 16.–17.12.2026: 289–295, slowly varying; 20.–27.12.2026: 289–297, its low byte is always the energy manager's c9c1; not the room temperature (rooms 22.8–23.2 °C while it moved by 0.5) \| first byte 0x48 means an unsigned counter-type value (see "How an ID is built" in protocol-notes.md), so probably not a temperature \| 28.12.2026: the same on a Nimbus FS 80 S (this repo's issue #23): Sensys 489d 298–305, c9c1 40–49, 48 of 50 pairs are exact low-byte matches \| 29.12.2026, 3-zone Nimbus Compact log (lvitya586/NetBridge issue #1): its Sensys (master address 70, zone 1 room unit) sends 316 while flow, return, buffer, DHW tank and room temperatures are all 11.5–14.0 °C, so it is not a temperature (not the Sensys internal one either); the energy manager's c9c1 there is 60, the low byte again | `2601 2501 2701` |
| `c0f2` | unknown s2l c0f2 | named in: claytonn73, koszoaron | `02` |

## Unknown slave fc (asked for by Sensys, never answers)

10 IDs: 4 confirmed, 6 hypothesis.

On a 3-zone Nimbus Compact ([lvitya586/NetBridge issue #1](https://github.com/lvitya586/NetBridge/issues/1) log, 29.12.2026) slave `fc` is a real device: master `f7` announces `fc` with `203b` and broadcasts `1191`, `1291`, `1391` every ~5 s. What it is (a zone module?) is not known. This unit has no such device, so direct requests to `fc` get no reply.

### Confirmed

| ID | Label | Menu | Unit / ÷ | Values / notes | Writable |
|---|---|---|---|---|---|
| `6126` | DHW comfort setpoint | 1.9.0 | °C ÷10 |  | user |
| `6047` | CH flow set T | 1.16.2 | °C ÷10 |  | read-only |
| `7547` | Heating circuit pressure | 1.16.7 | bar ÷10 |  | read-only |
| `ccf7` | Buffer status | 20.1.4 |  | 0=absent;1=disabled;2=off;3=charged;4=charge_request;5=antifreeze;6=antifreeze;7=high_probe_error;8=overtempe… | read-only |

### Hypotheses

| ID | Label | Basis | Seen here |
|---|---|---|---|
| `d346` | – | our register catalogue: candidate, not verified | – |
| `c3f8` | – | our register catalogue: candidate, not verified | – |
| `c5f8` | – | our register catalogue: candidate, not verified | – |
| `c6f8` | – | our register catalogue: candidate, not verified | – |
| `4dfd` | c4dfd | our register catalogue: candidate, not verified | – |
| `4ffd` | broadcast 4ffd | our register catalogue: candidate, not verified | – |

## Only seen in broadcast reads (fe 2000 / fe 2001)

36 IDs: 3 hypothesis, 33 unknown.

### Hypotheses

| ID | Label | Basis | Seen here |
|---|---|---|---|
| `7118` | z1 room temp | menu number from koszoaron (other Nimbus unit) \| confirmed on another Nimbus installation (koszoaron); not verified here \| 29.12.2026, 3-zone Nimbus Compact log (lvitya586/NetBridge issue #1): broadcast with 2010 every 2 min by the zone 1 room unit (Sensys at master address 70), 14.0 °C in an unheated house (outdoor 12.8 °C) | – |
| `7218` | z2 room temp | named in: hesselonline, koszoaron, tweetgeek, wrongisthenewright, ysard \| 29.12.2026, 3-zone Nimbus Compact log (lvitya586/NetBridge issue #1): broadcast with 2010 every 2 min by the zone 2 room unit (Cube at master address f0), 12.5 °C | – |
| `7318` | z3 room temp | named in: claytonn73, hesselonline, koszoaron, tweetgeek, wrongisthenewright, ysard \| 29.12.2026, 3-zone Nimbus Compact log (lvitya586/NetBridge issue #1): broadcast with 2010 every 2 min by the zone 3 room unit (Cube at master address 01), 12.5 °C | – |

### Unknown and unsupported

| ID | Status | Bus behaviour | Typical value |
|---|---|---|---|
| `0100` | unknown | Asked for with broadcast reads; frames sent by energy manager (13). | – |
| `6301` | unknown | Asked for with broadcast reads; frames sent by energy manager (13). | – |
| `9102` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `9103` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `9104` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `9636` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `9649` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `6e4e` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `964e` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `f85a` | unknown | Asked for with broadcast reads; frames sent by Sensys (10). | – |
| `9e65` | unknown | Asked for with broadcast reads; frames sent by energy manager (13). | – |
| `0669` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `9169` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `6a6b` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `966b` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `966c` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `6c6d` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `6d6e` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `6e6e` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `966e` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `7b70` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `0076` | unknown | Asked for with broadcast reads; frames sent by energy manager (13). | – |
| `1691` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `04a1` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `91a1` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `6eb5` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `64b8` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `f8c3` | unknown | Asked for with broadcast reads; frames sent by Sensys (10). | – |
| `96c8` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `8acb` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `05de` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `20de` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |
| `6ef2` | unknown | Asked for with broadcast reads; frames sent by Light Gateway (7f). | – |

## Seen only on another installation

These IDs have not been seen on this bus, so they are not in `registers.csv` and not in the counts above. They were broadcast on the 3-zone Nimbus Compact 120 M NET R32 whose 10-minute log is in [lvitya586/NetBridge issue #1](https://github.com/lvitya586/NetBridge/issues/1) (see [room unit addresses](protocol-notes.md#room-unit-addresses-zones)). That system was in holiday mode during the log. Widths follow the [ID type rule](protocol-notes.md#how-an-id-is-built).

| ID | Sent by | Value there | Note |
|---|---|---|---|
| `d92a` | energy manager | 1 | DHW group `2a` |
| `7b71` … `7b76` | energy manager | 300 (30.0) each | zones 1–6 (groups `71`–`76`) |
| `dc79` … `dc7e` | energy manager | 3 each | zone settings 1–6 (groups `79`–`7e`) |
| `dd79` … `dd7e` | energy manager | 8 each | zone settings 1–6 |
| `de79` … `de7e` | energy manager | 40 each | zone settings 1–6 |
| `79c0`, `7ac0`, `7bc0` | energy manager | 50 (5.0) each | only the three zones in use; zone in O (`19`–`1b`) |
| `1191`, `1291`, `1391` | device `f7` / `fc` | 0 each, every ~5 s | zones 1–3, next to the zone heat requests `0191` … `0691` |

## Decoder artefacts (not registers)

These 67 IDs were produced by our first decoder, which split some `2010` / `200f` / `2020` broadcast records with the wrong width. For example `9101` is the second ID byte and the value of the `200f` record `0191` = `01`. The current decoder takes the width from the ID type (see [How an ID is built](protocol-notes.md#how-an-id-is-built)) and finds them rarely or never: replays of the raw log from 15.11.–09.12. and 14.–27.12.2026, checked on 28.12.2026. `9100` and `96be` are T4 IDs, which never answer here, and appeared only in the night of 17.–18.11.2026, when many broadcast records were corrupt. `0000` and `c300` are named in other projects, so they may still exist on other units or in direct reads.

| Device | IDs |
|---|---|
| Energy manager (18) | `0000`, `0101`, `0200`, `0300`, `0500`, `0600`, `0800`, `4218`, `46a0`, `471e`, `472c`, `65c8`, `67c8`, `69aa`, `6ae6`, `6be6`, `6cbe`, `6dbe`, `6ebe`, `7132`, `71dc`, `7300`, `7396`, `7446`, `7627`, `9100`, `9101`, `9400`, `9402`, `9403`, `9405`, `9601`, `96aa`, `96be`, `96e6`, `9744`, `975e`, `9e37`, `9e75`, `aa00`, `be00`, `c100`, `c300`, `c500`, `c5fc`, `c600`, `cb00`, `cc04`, `d105`, `d900`, `e600`, `f718`, `f800`, `fd00`, `fdfd` |
| Light Gateway (84) | `00c1`, `00dd`, `092a`, `13e9`, `9a03`, `9a83`, `cf4b`, `d302`, `d3d3`, `dd01`, `f201`, `f902` |

## Contributing

If you have a Nimbus and can match one of the `hypothesis` or `unknown` IDs to a Sensys menu or a behaviour, open an issue with the menu number, the value shown and the raw bus value. Please do not test-write unknown IDs: some change protection or service settings.
