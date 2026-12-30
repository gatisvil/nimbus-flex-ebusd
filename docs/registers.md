# Register reference – Ariston Nimbus Flex 80 S NET R32

Every register ID seen on this installation's eBUS (BridgeNet), with what is known about it and how sure we are. The list and the bus statistics cover 2026-11-15 to 2026-12-09; the meanings and evidence are updated to 2026-12-30.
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
| hypothesis | 288 |
| unknown | 171 |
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
- [claytonn73/ariston-nimbus-ebusd](https://github.com/claytonn73/ariston-nimbus-ebusd) (`zone1.csv` … `zone6.csv`, read directly for the [zone families](#zone-families-energy-manager))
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

## Zone families (energy manager)

Most zone parameters exist six times on the energy manager, once for each possible zone, even on a unit with fewer zones. The zone is one byte of the ID: the second byte in the groups `71`–`76`, `79`–`7e` and `81`–`86` (`6071` … `6076` = Max T of zones 1–6), or the first byte in instance families such as `0191` … `0691` (see [How an ID is built](protocol-notes.md#how-an-id-is-built)). Zone 1 has the Sensys menus 4.x.y, zone 2 has 5.x.y and zone 3 has 6.x.y; zones 4–6 have no menu.

On this unit zones 1 and 2 are set up. Zone 3 and zones 4–6 keep the factory defaults from the parameter table of the installer manual (Nimbus Plus S NET R32, 420000656300), and claytonn73/ariston-nimbus-ebusd lists the same IDs zone by zone (`zone1.csv` … `zone6.csv`). That is how the zone 4–6 IDs below were named. They stay `hypothesis`: nothing on this unit can show them.

Zones: ✅ confirmed, 🔸 hypothesis, ❔ unknown. HT / LT = high / low temperature range, FC / UFH = fan coil / underfloor cooling.

| IDs (zones 1 … 6) | Parameter | Menu (zone 1) | Manual default | Zones 1–6 |
|---|---|---|---|---|
| **Setpoints** | | | | |
| `6271` … `6276` | T Day (comfort room temperature) | 4.0.0 | 19 °C | ✅✅✅🔸🔸🔸 |
| `6371` … `6376` | T Night (reduced room temperature) | 4.0.1 | 13 °C | ✅✅✅🔸🔸🔸 |
| `6571` … `6576` | T set (fixed flow temperature) | 4.0.2 | 40 °C HT / 20 °C LT | ✅✅✅🔸🔸🔸 |
| **Automatic winter mode** | | | | |
| `0781` … `0786` | Automatic winter mode on/off | 4.1.0 | off | ✅✅✅🔸🔸🔸 |
| `7971` … `7976` | Automatic winter mode threshold | 4.1.1 | 20 °C | ✅✅✅🔸🔸🔸 |
| `7a71` … `7a76` | Automatic winter mode delay | 4.1.2 | 300 min | ✅✅✅🔸🔸🔸 |
| **Heating setup** | | | | |
| `0081` … `0086` | Zone temperature range (low / high) | 4.2.0 | high | ✅✅✅🔸🔸🔸 |
| `c079` … `c07e` | Thermoregulation type | 4.2.1 | basic | ✅✅✅🔸🔸🔸 |
| `6a71` … `6a76` | Heating curve slope | 4.2.2 | 1.5 HT / 0.6 LT | ✅✅✅🔸🔸🔸 |
| `6471` … `6476` | Heating curve offset | 4.2.3 | 0 °C | ✅✅✅🔸🔸🔸 |
| `c279` … `c27e` | Room influence (proportional) | 4.2.4 | 10 HT / 2 LT | ✅✅✅🔸🔸🔸 |
| `6071` … `6076` | Max T | 4.2.5 | 60 °C HT / 45 °C LT | ✅✅✅🔸🔸🔸 |
| `6171` … `6176` | Min T | 4.2.6 | 20 °C | ✅✅✅🔸🔸🔸 |
| `0881` … `0886` | Quick night setback | 4.2.8 | off | ✅✅✅🔸🔸🔸 |
| `ce79` … `ce7e` | Heat request mode | 4.2.9 | standard | ✅✅✅🔸🔸🔸 |
| `6671` … `6676` | Upper end of the Max T range (45 °C LT, 70 °C HT) | – | – | 🔸🔸🔸🔸🔸🔸 |
| `6771` … `6776` | Lower end of the Max T / Min T range (20 °C) | – | – | 🔸🔸🔸🔸🔸🔸 |
| **Live values** | | | | |
| `6996` … `6e96` | Current room setpoint | 4.3.1 | – | ✅✅✅🔸🔸🔸 |
| `0191` … `0691` | Heat request | 4.3.4 | – | ✅✅✅🔸🔸🔸 |
| `c9c1` … `cec1` | Relative humidity | 4.3.7 | – | 🔸🔸🔸🔸🔸🔸 |
| `6197` … `6697` | Current flow temperature target | 4.3.8 | – | ✅✅✅🔸🔸🔸 |
| `c194` … `c694` | Active temperature level (off / reduced / comfort) | – | – | 🔸🔸🔸🔸🔸🔸 |
| **Cooling (menus shown only with 1.8.0 = 1; 0 here)** | | | | |
| `7071` … `7076` | T Set Cool (fixed flow temperature) | 4.5.0 | 7 °C FC / 18 °C UFH | 🔸🔸🔸🔸🔸🔸 |
| `0681` … `0686` | Cooling temperature range (fan coil / underfloor) | 4.5.1 | fan coil | 🔸🔸🔸🔸🔸🔸 |
| `7671` … `7676` | Cooling curve slope (curve number) | 4.5.3 | 25 FC / 20 UFH | 🔸🔸🔸🔸🔸🔸 |
| `7571` … `7576` | Cooling curve offset | 4.5.4 | 0 °C | 🔸🔸🔸🔸🔸🔸 |
| `7171` … `7176` | Cooling Max T | 4.5.6 | 12 °C FC / 23 °C UFH | 🔸🔸🔸🔸🔸🔸 |
| `7371` … `7376` | Cooling Min T | 4.5.7 | 7 °C FC / 18 °C UFH | 🔸🔸🔸🔸🔸🔸 |
| `7271` … `7276` | Upper end of the cooling Max T range (15 °C FC, 23 °C UFH) | – | – | 🔸🔸🔸🔸🔸🔸 |
| `7471` … `7476` | Lower end of the cooling Min T range (7 °C FC, 15 °C UFH) | – | – | 🔸🔸🔸🔸🔸🔸 |
| **Zone regulation (menus shown only with Smart logic, n.2.7 = 1)** | | | | |
| `d079` … `d07e` | Heating type | 4.7.0 | floor heating | 🔸🔸🔸🔸🔸🔸 |
| `d379` … `d37e` | Room influence (Smart logic: off … more) | 4.7.1 | off | 🔸🔸🔸🔸🔸🔸 |
| `d179` … `d17e` | Building insulation level | 4.7.2 | poor | 🔸🔸🔸🔸🔸🔸 |
| `d279` … `d27e` | Building size | 4.7.3 | small | 🔸🔸🔸🔸🔸🔸 |
| `0981` … `0986` | Auto slope adaptation | 4.7.5 | off | 🔸🔸🔸🔸🔸🔸 |
| **Advanced** | | | | |
| `d579` … `d57e` | Heating controller | 4.8.3 | room sensor | ✅✅✅🔸🔸🔸 |
| `d679` … `d67e` | Cooling controller | 4.8.4 | room thermostat | 🔸🔸🔸🔸🔸🔸 |
| `da79` … `da7e` | Humidity control threshold | 4.8.7 | 70 % | 🔸🔸🔸🔸🔸🔸 |
| `db79` … `db7e` | Humidity control hysteresis | 4.8.8 | 10 % | 🔸🔸🔸🔸🔸🔸 |
| **Other** | | | | |
| `d479` … `d47e` | Zone name (index into the Sensys name list, 0–24) | – | – | 🔸🔸🔸🔸🔸🔸 |
| `011f` … `061f` | Room thermostat input | 1.17.0 (inputs 1–2) | – | ✅✅🔸🔸🔸🔸 |
| **Zone known, meaning unknown** | | | | |
| `0281` … `0286` | unknown (value here: 1) | – | – | ❔❔❔❔❔❔ |
| `0a81` … `0a86` | unknown (value here: 0) | – | – | ❔❔❔❔❔❔ |
| `6971` … `6976` | unknown (value here: 0) | – | – | ❔❔❔❔❔❔ |
| `6b71` … `6b76` | unknown (value here: 0) | – | – | ❔❔❔❔❔❔ |
| `6c71` … `6c76` | unknown (value here: 0) | – | – | ❔❔❔❔❔❔ |
| `c979` … `c97e` | unknown (value here: 0) | – | – | ❔❔❔❔❔❔ |
| `d879` … `d87e` | unknown (value here: 0) | – | – | ❔❔❔❔❔❔ |
| `d979` … `d97e` | unknown (value here: 0) | – | – | ❔❔❔❔❔❔ |
| `d194` … `d694` | unknown (value here: 2 / 3 / 5) | – | – | ❔❔❔❔❔❔ |
| `d994` … `de94` | unknown (value here: 0) | – | – | ❔❔❔❔❔❔ |
| `d995` … `de95` | unknown (value here: 0) | – | – | ❔❔❔❔❔❔ |

Not per zone: `6426` zone frost temperature (one ID for all zones, Sensys 4.0.3 / 5.0.3 / 6.0.3) and `7c8e`, which claytonn73 names zone 1 climatic zone (4.7.4).

## Energy manager / indoor unit (slave 18)

619 IDs: 186 confirmed, 253 hypothesis, 118 unknown, 7 unsupported, 55 artefact.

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
| `d579` | Zone 1 heating controller | 4.8.3 |  | 0=none;1=room thermostat;2=room sensor | installer - do not change |
| `c07a` | Zone 2 thermoregulation type | 5.2.1 |  | 0=fixed_temp;1=basic_on_off;2=outdoor_temp_only;3=room_temp_only;4=outdoor_and_room | installer |
| `c27a` | Zone 2 room influence | 5.2.4 |  |  | installer |
| `c67a` | Zone 2 mode (as confirmed by the energy manager) | main screen / app |  | 2=heat;3=auto | user |
| `ce7a` | Zone 2 heat request mode | 5.2.9 |  | 0=standard;1=no_time_program;2=forced | installer |
| `d57a` | Zone 2 heating controller | 5.8.3 |  | 0=none;1=room thermostat;2=room sensor | installer - do not change |
| `c07b` | Zone 3 thermoregulation type | 6.2.1 |  | 0=fixed_temp;1=basic_on_off;2=outdoor_temp_only;3=room_temp_only;4=outdoor_and_room | installer |
| `c27b` | Zone 3 room influence | 6.2.4 |  |  | installer |
| `c67b` | Zone 3 mode (as confirmed by the energy manager) | main screen / app |  | 2=heat;3=auto | user |
| `ce7b` | Zone 3 heat request mode | 6.2.9 |  | 0=standard;1=no_time_program;2=forced | installer |
| `d57b` | Zone 3 heating controller | 6.8.3 |  | 0=none;1=room thermostat;2=room sensor | installer - do not change |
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
| `031f` | Room thermostat 3 (not used here) | 30.12.2026: instance family `011f`…`061f` (first ID byte 01…06 = zones 1–6), like `0191`…`0691`; inputs 1–2 confirmed via Sensys 1.17.0 / 1.17.1 (0 = off, 1 = on); 0 here; not in the per-zone lists of claytonn73 | `00` |
| `041f` | Room thermostat 4 (not used here) | 30.12.2026: instance family `011f`…`061f` (first ID byte 01…06 = zones 1–6), like `0191`…`0691`; inputs 1–2 confirmed via Sensys 1.17.0 / 1.17.1 (0 = off, 1 = on); 0 here; not in the per-zone lists of claytonn73 | `00` |
| `051f` | Room thermostat 5 (not used here) | 30.12.2026: instance family `011f`…`061f` (first ID byte 01…06 = zones 1–6), like `0191`…`0691`; inputs 1–2 confirmed via Sensys 1.17.0 / 1.17.1 (0 = off, 1 = on); 0 here; not in the per-zone lists of claytonn73 | `00` |
| `061f` | Room thermostat 6 (not used here) | 30.12.2026: instance family `011f`…`061f` (first ID byte 01…06 = zones 1–6), like `0191`…`0691`; inputs 1–2 confirmed via Sensys 1.17.0 / 1.17.1 (0 = off, 1 = on); 0 here; not in the per-zone lists of claytonn73 | `00` |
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
| `6671` | Zone 1 heating flow upper limit | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `6671`…`6676` (second ID byte 71…76 = zones 1–6); 45.0 in zones 1–2, which use the low temperature range (0081/0082 = 0), and 70.0 in zones 3–6, which keep the high range (0083…0086 = 1): the upper ends of the Max T setting range in the installer manual | `c201` |
| `6771` | Zone 1 heating flow lower limit | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `6771`…`6776` (second ID byte 71…76 = zones 1–6); 20.0 in all six zones: the lower end of the Max T and Min T setting ranges in both temperature ranges (installer manual) | `c800` |
| `7071` | Zone 1 cooling fixed flow temperature | menu number from koszoaron (other Nimbus unit) \| confirmed on another Nimbus installation (koszoaron); not verified here \| 30.12.2026: zone family `7071`…`7076` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 4.5.0 T Set Cool, default 7 °C fan coil / 18 °C underfloor; claytonn73: ignored.cooling_fixed_flow_setpoint; value here 7.0, the manual default; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `4600` |
| `7171` | Zone 1 cooling maximum flow temperature | menu number from koszoaron (other Nimbus unit) \| confirmed on another Nimbus installation (koszoaron); not verified here \| 30.12.2026: zone family `7171`…`7176` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 4.5.6 Max T, default 12 °C fan coil / 23 °C underfloor; claytonn73: ignored.cooling_lwt_max; value here 12.0, the manual default; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `7800` |
| `7271` | Zone 1 cooling flow upper limit | 30.12.2026: zone family `7271`…`7276` (second ID byte 71…76 = zones 1–6); claytonn73: ignored.cooling_lwt_max_custom; 23.0 in zone 2, which uses underfloor cooling (0682 = 1), and 15.0 in the fan-coil zones: the upper ends of the cooling Max T setting range in the installer manual | `9600` |
| `7371` | Zone 1 cooling minimum flow temperature | menu number from koszoaron (other Nimbus unit) \| confirmed on another Nimbus installation (koszoaron); not verified here \| 30.12.2026: zone family `7371`…`7376` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 4.5.7 Min T, default 7 °C fan coil / 18 °C underfloor; claytonn73: ignored.cooling_lwt_min; value here 7.0, the manual default; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `4600` |
| `7471` | Zone 1 cooling flow lower limit | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7471`…`7476` (second ID byte 71…76 = zones 1–6); claytonn73: ignored.cooling_lwt_min_custom; 15.0 in zone 2 (underfloor cooling, 0682 = 1) and 7.0 in the fan-coil zones: the lower ends of the cooling Min T setting range in the installer manual | `4600` |
| `7571` | Zone 1 cooling curve offset | menu number from koszoaron (other Nimbus unit) \| confirmed on another Nimbus installation (koszoaron); not verified here \| 30.12.2026: zone family `7571`…`7576` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 4.5.4 Offset, default 0 °C; claytonn73: ignored.cooling_offset; value here 0.0, the manual default; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `0000` |
| `7671` | Zone 1 cooling curve slope | menu number from koszoaron (other Nimbus unit) \| confirmed on another Nimbus installation (koszoaron); not verified here \| 30.12.2026: zone family `7671`…`7676` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 4.5.3 Slope, default 25 fan coil / 20 underfloor (curve number, 18–33 fan coil, 0–60 underfloor); claytonn73: ignored.cooling_slope; value here 25, the manual default; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `1900 0100` |
| `6672` | Zone 2 heating flow upper limit | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `6671`…`6676` (second ID byte 71…76 = zones 1–6); 45.0 in zones 1–2, which use the low temperature range (0081/0082 = 0), and 70.0 in zones 3–6, which keep the high range (0083…0086 = 1): the upper ends of the Max T setting range in the installer manual | `c201` |
| `6772` | Zone 2 heating flow lower limit | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `6771`…`6776` (second ID byte 71…76 = zones 1–6); 20.0 in all six zones: the lower end of the Max T and Min T setting ranges in both temperature ranges (installer manual) | `c800` |
| `7072` | Zone 2 cooling fixed flow temperature | 30.12.2026: zone family `7071`…`7076` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 5.5.0 T Set Cool, default 7 °C fan coil / 18 °C underfloor; claytonn73: zone2.cooling_fixed_flow_setpoint; value here 18.0; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `b400` |
| `7172` | Zone 2 cooling maximum flow temperature | 30.12.2026: zone family `7171`…`7176` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 5.5.6 Max T, default 12 °C fan coil / 23 °C underfloor; claytonn73: zone2.cooling_lwt_max; value here 23.0; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `e600` |
| `7272` | Zone 2 cooling flow upper limit | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7271`…`7276` (second ID byte 71…76 = zones 1–6); claytonn73: zone2.cooling_lwt_max_custom; 23.0 in zone 2, which uses underfloor cooling (0682 = 1), and 15.0 in the fan-coil zones: the upper ends of the cooling Max T setting range in the installer manual | `e600` |
| `7372` | Zone 2 cooling minimum flow temperature | 30.12.2026: zone family `7371`…`7376` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 5.5.7 Min T, default 7 °C fan coil / 18 °C underfloor; claytonn73: zone2.cooling_lwt_min; value here 18.0; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `b400` |
| `7472` | Zone 2 cooling flow lower limit | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7471`…`7476` (second ID byte 71…76 = zones 1–6); claytonn73: zone2.cooling_lwt_min_custom; 15.0 in zone 2 (underfloor cooling, 0682 = 1) and 7.0 in the fan-coil zones: the lower ends of the cooling Min T setting range in the installer manual | `9600` |
| `7572` | Zone 2 cooling curve offset | 30.12.2026: zone family `7571`…`7576` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 5.5.4 Offset, default 0 °C; claytonn73: zone2.cooling_offset; value here 0.0, the manual default; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `0000` |
| `7672` | Zone 2 cooling curve slope | 30.12.2026: zone family `7671`…`7676` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 5.5.3 Slope, default 25 fan coil / 20 underfloor (curve number, 18–33 fan coil, 0–60 underfloor); claytonn73: zone2.cooling_slope; value here 20; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `1400` |
| `6673` | Zone 3 heating flow upper limit | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `6671`…`6676` (second ID byte 71…76 = zones 1–6); 45.0 in zones 1–2, which use the low temperature range (0081/0082 = 0), and 70.0 in zones 3–6, which keep the high range (0083…0086 = 1): the upper ends of the Max T setting range in the installer manual | `bc02` |
| `6773` | Zone 3 heating flow lower limit | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `6771`…`6776` (second ID byte 71…76 = zones 1–6); 20.0 in all six zones: the lower end of the Max T and Min T setting ranges in both temperature ranges (installer manual) | `c800` |
| `7073` | Zone 3 cooling fixed flow temperature | 30.12.2026: zone family `7071`…`7076` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 6.5.0 T Set Cool, default 7 °C fan coil / 18 °C underfloor; claytonn73: zone3.cooling_fixed_flow_setpoint; value here 7.0, the manual default, as in the other zones that are not set up here; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `4600` |
| `7173` | Zone 3 cooling maximum flow temperature | 30.12.2026: zone family `7171`…`7176` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 6.5.6 Max T, default 12 °C fan coil / 23 °C underfloor; claytonn73: zone3.cooling_lwt_max; value here 12.0, the manual default, as in the other zones that are not set up here; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `7800` |
| `7273` | Zone 3 cooling flow upper limit | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7271`…`7276` (second ID byte 71…76 = zones 1–6); claytonn73: zone3.cooling_lwt_max_custom; 23.0 in zone 2, which uses underfloor cooling (0682 = 1), and 15.0 in the fan-coil zones: the upper ends of the cooling Max T setting range in the installer manual | `9600` |
| `7373` | Zone 3 cooling minimum flow temperature | 30.12.2026: zone family `7371`…`7376` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 6.5.7 Min T, default 7 °C fan coil / 18 °C underfloor; claytonn73: zone3.cooling_lwt_min; value here 7.0, the manual default, as in the other zones that are not set up here; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `4600` |
| `7473` | Zone 3 cooling flow lower limit | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7471`…`7476` (second ID byte 71…76 = zones 1–6); claytonn73: zone3.cooling_lwt_min_custom; 15.0 in zone 2 (underfloor cooling, 0682 = 1) and 7.0 in the fan-coil zones: the lower ends of the cooling Min T setting range in the installer manual | `4600` |
| `7573` | Zone 3 cooling curve offset | 30.12.2026: zone family `7571`…`7576` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 6.5.4 Offset, default 0 °C; claytonn73: zone3.cooling_offset; value here 0.0, the manual default, as in the other zones that are not set up here; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `0000` |
| `7673` | Zone 3 cooling curve slope | 30.12.2026: zone family `7671`…`7676` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 6.5.3 Slope, default 25 fan coil / 20 underfloor (curve number, 18–33 fan coil, 0–60 underfloor); claytonn73: zone3.cooling_slope; value here 25, the manual default, as in the other zones that are not set up here; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `1900` |
| `6074` | Zone 4 maximum flow temperature (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `6071`…`6076` (second ID byte 71…76 = zones 1–6); zones 1–3 (`6071` / `6072` / `6073`) confirmed via Sensys 4.2.5 / 5.2.5 / 6.2.5; claytonn73 lists this ID as zone4.lwt_max; the value here (60.0) is the installer-manual default (60 °C in the high temperature range), as in the other zones that are not set up here; zone 4 is not used on this unit, so this cannot be checked here | `5802` |
| `6174` | Zone 4 minimum flow temperature (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `6171`…`6176` (second ID byte 71…76 = zones 1–6); zones 1–3 (`6171` / `6172` / `6173`) confirmed via Sensys 4.2.6 / 5.2.6 / 6.2.6; claytonn73 lists this ID as zone4.lwt_min; the value here (20.0) is the installer-manual default (20 °C), as in the other zones that are not set up here; zone 4 is not used on this unit, so this cannot be checked here | `c800` |
| `6274` | Zone 4 comfort (day) room temperature (zone not used here) | 30.12.2026: zone family `6271`…`6276` (second ID byte 71…76 = zones 1–6); zones 1–3 (`6271` / `6272` / `6273`) confirmed via Sensys 4.0.0 / 5.0.0 / 6.0.0; claytonn73 lists this ID as zone4.comfort_temp; the value here (19.0) is the installer-manual default (19 °C), as in the other zones that are not set up here; zone 4 is not used on this unit, so this cannot be checked here | `be00` |
| `6374` | Zone 4 reduced (night) room temperature (zone not used here) | 30.12.2026: zone family `6371`…`6376` (second ID byte 71…76 = zones 1–6); zones 1–3 (`6371` / `6372` / `6373`) confirmed via Sensys 4.0.1 / 5.0.1 / 6.0.1; claytonn73 lists this ID as zone4.reduced_temp; the value here (13.0) is the installer-manual default (13 °C), as in the other zones that are not set up here; zone 4 is not used on this unit, so this cannot be checked here | `8200` |
| `6474` | Zone 4 heating curve offset (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `6471`…`6476` (second ID byte 71…76 = zones 1–6); zones 1–3 (`6471` / `6472` / `6473`) confirmed via Sensys 4.2.3 / 5.2.3 / 6.2.3; claytonn73 lists this ID as zone4.offset; the value here (0.0) is the installer-manual default (0 °C), as in the other zones that are not set up here; zone 4 is not used on this unit, so this cannot be checked here | `0000` |
| `6574` | Zone 4 fixed flow temperature (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `6571`…`6576` (second ID byte 71…76 = zones 1–6); zones 1–3 (`6571` / `6572` / `6573`) confirmed via Sensys 4.0.2 / 5.0.2 / 6.0.2; claytonn73 lists this ID as zone4.fixed_flow_setpoint; the value here (40.0) is the installer-manual default (40 °C in the high temperature range), as in the other zones that are not set up here; zone 4 is not used on this unit, so this cannot be checked here | `9001` |
| `6674` | Zone 4 heating flow upper limit (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `6671`…`6676` (second ID byte 71…76 = zones 1–6); 45.0 in zones 1–2, which use the low temperature range (0081/0082 = 0), and 70.0 in zones 3–6, which keep the high range (0083…0086 = 1): the upper ends of the Max T setting range in the installer manual; zone 4 is not used on this unit | `bc02` |
| `6774` | Zone 4 heating flow lower limit (zone not used here) | 30.12.2026: zone family `6771`…`6776` (second ID byte 71…76 = zones 1–6); 20.0 in all six zones: the lower end of the Max T and Min T setting ranges in both temperature ranges (installer manual); zone 4 is not used on this unit | `c800` |
| `6a74` | Zone 4 heating curve slope (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `6a71`…`6a76` (second ID byte 71…76 = zones 1–6); zones 1–3 (`6a71` / `6a72` / `6a73`) confirmed via Sensys 4.2.2 / 5.2.2 / 6.2.2; claytonn73 lists this ID as zone4.slope; the value here (1.5) is the installer-manual default (1.5 in the high temperature range), as in the other zones that are not set up here; zone 4 is not used on this unit, so this cannot be checked here | `9600` |
| `7074` | Zone 4 cooling fixed flow temperature (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7071`…`7076` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 4.5.0 (zone 1) T Set Cool, default 7 °C fan coil / 18 °C underfloor; claytonn73: zone4.cooling_fixed_flow_setpoint; value here 7.0, the manual default, as in the other zones that are not set up here; zone 4 is not used on this unit | `4600` |
| `7174` | Zone 4 cooling maximum flow temperature (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7171`…`7176` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 4.5.6 (zone 1) Max T, default 12 °C fan coil / 23 °C underfloor; claytonn73: zone4.cooling_lwt_max; value here 12.0, the manual default, as in the other zones that are not set up here; zone 4 is not used on this unit | `7800 00df` |
| `7274` | Zone 4 cooling flow upper limit (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7271`…`7276` (second ID byte 71…76 = zones 1–6); claytonn73: zone4.cooling_lwt_max_custom; 23.0 in zone 2, which uses underfloor cooling (0682 = 1), and 15.0 in the fan-coil zones: the upper ends of the cooling Max T setting range in the installer manual; zone 4 is not used on this unit | `9600` |
| `7374` | Zone 4 cooling minimum flow temperature (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7371`…`7376` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 4.5.7 (zone 1) Min T, default 7 °C fan coil / 18 °C underfloor; claytonn73: zone4.cooling_lwt_min; value here 7.0, the manual default, as in the other zones that are not set up here; zone 4 is not used on this unit | `4600` |
| `7474` | Zone 4 cooling flow lower limit (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7471`…`7476` (second ID byte 71…76 = zones 1–6); claytonn73: zone4.cooling_lwt_min_custom; 15.0 in zone 2 (underfloor cooling, 0682 = 1) and 7.0 in the fan-coil zones: the lower ends of the cooling Min T setting range in the installer manual; zone 4 is not used on this unit | `4600` |
| `7574` | Zone 4 cooling curve offset (zone not used here) | 30.12.2026: zone family `7571`…`7576` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 4.5.4 (zone 1) Offset, default 0 °C; claytonn73: zone4.cooling_offset; value here 0.0, the manual default, as in the other zones that are not set up here; zone 4 is not used on this unit | `0000` |
| `7674` | Zone 4 cooling curve slope (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7671`…`7676` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 4.5.3 (zone 1) Slope, default 25 fan coil / 20 underfloor (curve number, 18–33 fan coil, 0–60 underfloor); claytonn73: zone4.cooling_slope; value here 25, the manual default, as in the other zones that are not set up here; zone 4 is not used on this unit | `1900` |
| `7974` | Zone 4 automatic winter mode threshold (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7971`…`7976` (second ID byte 71…76 = zones 1–6); zones 1–3 (`7971` / `7972` / `7973`) confirmed via Sensys 4.1.1 / 5.1.1 / 6.1.1; claytonn73 lists this ID as zone4.winter_mode_temp; the value here (20.0) is the installer-manual default (20 °C), as in the other zones that are not set up here; zone 4 is not used on this unit, so this cannot be checked here | `c800` |
| `7a74` | Zone 4 automatic winter mode delay (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7a71`…`7a76` (second ID byte 71…76 = zones 1–6); zones 1–3 (`7a71` / `7a72` / `7a73`) confirmed via Sensys 4.1.2 / 5.1.2 / 6.1.2; claytonn73 lists this ID as zone4.winter_mode_delay; the value here (300) is the installer-manual default (300 min), as in the other zones that are not set up here; zone 4 is not used on this unit, so this cannot be checked here | `2c01` |
| `6075` | Zone 5 maximum flow temperature (zone not used here) | 30.12.2026: zone family `6071`…`6076` (second ID byte 71…76 = zones 1–6); zones 1–3 (`6071` / `6072` / `6073`) confirmed via Sensys 4.2.5 / 5.2.5 / 6.2.5; claytonn73 lists this ID as zone5.lwt_max; the value here (60.0) is the installer-manual default (60 °C in the high temperature range), as in the other zones that are not set up here; zone 5 is not used on this unit, so this cannot be checked here | `5802` |
| `6175` | Zone 5 minimum flow temperature (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `6171`…`6176` (second ID byte 71…76 = zones 1–6); zones 1–3 (`6171` / `6172` / `6173`) confirmed via Sensys 4.2.6 / 5.2.6 / 6.2.6; claytonn73 lists this ID as zone5.lwt_min; the value here (20.0) is the installer-manual default (20 °C), as in the other zones that are not set up here; zone 5 is not used on this unit, so this cannot be checked here | `c800` |
| `6275` | Zone 5 comfort (day) room temperature (zone not used here) | 30.12.2026: zone family `6271`…`6276` (second ID byte 71…76 = zones 1–6); zones 1–3 (`6271` / `6272` / `6273`) confirmed via Sensys 4.0.0 / 5.0.0 / 6.0.0; claytonn73 lists this ID as zone5.comfort_temp; the value here (19.0) is the installer-manual default (19 °C), as in the other zones that are not set up here; zone 5 is not used on this unit, so this cannot be checked here | `be00` |
| `6375` | Zone 5 reduced (night) room temperature (zone not used here) | 30.12.2026: zone family `6371`…`6376` (second ID byte 71…76 = zones 1–6); zones 1–3 (`6371` / `6372` / `6373`) confirmed via Sensys 4.0.1 / 5.0.1 / 6.0.1; claytonn73 lists this ID as zone5.reduced_temp; the value here (13.0) is the installer-manual default (13 °C), as in the other zones that are not set up here; zone 5 is not used on this unit, so this cannot be checked here | `8200` |
| `6475` | Zone 5 heating curve offset (zone not used here) | 30.12.2026: zone family `6471`…`6476` (second ID byte 71…76 = zones 1–6); zones 1–3 (`6471` / `6472` / `6473`) confirmed via Sensys 4.2.3 / 5.2.3 / 6.2.3; claytonn73 lists this ID as zone5.offset; the value here (0.0) is the installer-manual default (0 °C), as in the other zones that are not set up here; zone 5 is not used on this unit, so this cannot be checked here | `0000` |
| `6575` | Zone 5 fixed flow temperature (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `6571`…`6576` (second ID byte 71…76 = zones 1–6); zones 1–3 (`6571` / `6572` / `6573`) confirmed via Sensys 4.0.2 / 5.0.2 / 6.0.2; claytonn73 lists this ID as zone5.fixed_flow_setpoint; the value here (40.0) is the installer-manual default (40 °C in the high temperature range), as in the other zones that are not set up here; zone 5 is not used on this unit, so this cannot be checked here | `9001` |
| `6675` | Zone 5 heating flow upper limit (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `6671`…`6676` (second ID byte 71…76 = zones 1–6); 45.0 in zones 1–2, which use the low temperature range (0081/0082 = 0), and 70.0 in zones 3–6, which keep the high range (0083…0086 = 1): the upper ends of the Max T setting range in the installer manual; zone 5 is not used on this unit | `bc02` |
| `6775` | Zone 5 heating flow lower limit (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `6771`…`6776` (second ID byte 71…76 = zones 1–6); 20.0 in all six zones: the lower end of the Max T and Min T setting ranges in both temperature ranges (installer manual); zone 5 is not used on this unit | `c800` |
| `6a75` | Zone 5 heating curve slope (zone not used here) | named from the ID structure (same parameter number as 6a71 / 6a72 in zones 1 / 2); not checked, upstream names differ \| constant in the 15.11–09.12.2026 capture \| 30.12.2026: zone family `6a71`…`6a76` (second ID byte 71…76 = zones 1–6); zones 1–3 (`6a71` / `6a72` / `6a73`) confirmed via Sensys 4.2.2 / 5.2.2 / 6.2.2; claytonn73 lists this ID as zone5.slope; the value here (1.5) is the installer-manual default (1.5 in the high temperature range), as in the other zones that are not set up here; zone 5 is not used on this unit, so this cannot be checked here | `9600` |
| `7075` | Zone 5 cooling fixed flow temperature (zone not used here) | 30.12.2026: zone family `7071`…`7076` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 4.5.0 (zone 1) T Set Cool, default 7 °C fan coil / 18 °C underfloor; claytonn73: zone5.cooling_fixed_flow_setpoint; value here 7.0, the manual default, as in the other zones that are not set up here; zone 5 is not used on this unit | `4600` |
| `7175` | Zone 5 cooling maximum flow temperature (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7171`…`7176` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 4.5.6 (zone 1) Max T, default 12 °C fan coil / 23 °C underfloor; claytonn73: zone5.cooling_lwt_max; value here 12.0, the manual default, as in the other zones that are not set up here; zone 5 is not used on this unit | `7800` |
| `7275` | Zone 5 cooling flow upper limit (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7271`…`7276` (second ID byte 71…76 = zones 1–6); claytonn73: zone5.cooling_lwt_max_custom; 23.0 in zone 2, which uses underfloor cooling (0682 = 1), and 15.0 in the fan-coil zones: the upper ends of the cooling Max T setting range in the installer manual; zone 5 is not used on this unit | `9600` |
| `7375` | Zone 5 cooling minimum flow temperature (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7371`…`7376` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 4.5.7 (zone 1) Min T, default 7 °C fan coil / 18 °C underfloor; claytonn73: zone5.cooling_lwt_min; value here 7.0, the manual default, as in the other zones that are not set up here; zone 5 is not used on this unit | `4600` |
| `7475` | Zone 5 cooling flow lower limit (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7471`…`7476` (second ID byte 71…76 = zones 1–6); claytonn73: zone5.cooling_lwt_min_custom; 15.0 in zone 2 (underfloor cooling, 0682 = 1) and 7.0 in the fan-coil zones: the lower ends of the cooling Min T setting range in the installer manual; zone 5 is not used on this unit | `4600` |
| `7575` | Zone 5 cooling curve offset (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7571`…`7576` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 4.5.4 (zone 1) Offset, default 0 °C; claytonn73: zone5.cooling_offset; value here 0.0, the manual default, as in the other zones that are not set up here; zone 5 is not used on this unit | `0000` |
| `7675` | Zone 5 cooling curve slope (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7671`…`7676` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 4.5.3 (zone 1) Slope, default 25 fan coil / 20 underfloor (curve number, 18–33 fan coil, 0–60 underfloor); claytonn73: zone5.cooling_slope; value here 25, the manual default, as in the other zones that are not set up here; zone 5 is not used on this unit | `1900` |
| `7975` | Zone 5 automatic winter mode threshold (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7971`…`7976` (second ID byte 71…76 = zones 1–6); zones 1–3 (`7971` / `7972` / `7973`) confirmed via Sensys 4.1.1 / 5.1.1 / 6.1.1; claytonn73 lists this ID as zone5.winter_mode_temp; the value here (20.0) is the installer-manual default (20 °C), as in the other zones that are not set up here; zone 5 is not used on this unit, so this cannot be checked here | `c800` |
| `7a75` | Zone 5 automatic winter mode delay (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7a71`…`7a76` (second ID byte 71…76 = zones 1–6); zones 1–3 (`7a71` / `7a72` / `7a73`) confirmed via Sensys 4.1.2 / 5.1.2 / 6.1.2; claytonn73 lists this ID as zone5.winter_mode_delay; the value here (300) is the installer-manual default (300 min), as in the other zones that are not set up here; zone 5 is not used on this unit, so this cannot be checked here | `2c01` |
| `6076` | Zone 6 maximum flow temperature (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `6071`…`6076` (second ID byte 71…76 = zones 1–6); zones 1–3 (`6071` / `6072` / `6073`) confirmed via Sensys 4.2.5 / 5.2.5 / 6.2.5; claytonn73 lists this ID as zone6.lwt_max; the value here (60.0) is the installer-manual default (60 °C in the high temperature range), as in the other zones that are not set up here; zone 6 is not used on this unit, so this cannot be checked here | `5802` |
| `6176` | Zone 6 minimum flow temperature (zone not used here) | named from the ID structure (same parameter number as 6171 / 6172 in zones 1 / 2; matches z6_lwt_min in our edited ariston.csv); not checked, upstream names differ \| constant in the 15.11–09.12.2026 capture \| 30.12.2026: zone family `6171`…`6176` (second ID byte 71…76 = zones 1–6); zones 1–3 (`6171` / `6172` / `6173`) confirmed via Sensys 4.2.6 / 5.2.6 / 6.2.6; claytonn73 lists this ID as ignored.day_temp_settings; the value here (20.0) is the installer-manual default (20 °C), as in the other zones that are not set up here; zone 6 is not used on this unit, so this cannot be checked here | `c800` |
| `6276` | Zone 6 comfort (day) room temperature (zone not used here) | 30.12.2026: zone family `6271`…`6276` (second ID byte 71…76 = zones 1–6); zones 1–3 (`6271` / `6272` / `6273`) confirmed via Sensys 4.0.0 / 5.0.0 / 6.0.0; claytonn73 lists this ID as zone6.comfort_temp; the value here (19.0) is the installer-manual default (19 °C), as in the other zones that are not set up here; zone 6 is not used on this unit, so this cannot be checked here | `be00` |
| `6376` | Zone 6 reduced (night) room temperature (zone not used here) | 30.12.2026: zone family `6371`…`6376` (second ID byte 71…76 = zones 1–6); zones 1–3 (`6371` / `6372` / `6373`) confirmed via Sensys 4.0.1 / 5.0.1 / 6.0.1; claytonn73 lists this ID as zone6.reduced_temp; the value here (13.0) is the installer-manual default (13 °C), as in the other zones that are not set up here; zone 6 is not used on this unit, so this cannot be checked here | `8200` |
| `6476` | Zone 6 heating curve offset (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `6471`…`6476` (second ID byte 71…76 = zones 1–6); zones 1–3 (`6471` / `6472` / `6473`) confirmed via Sensys 4.2.3 / 5.2.3 / 6.2.3; claytonn73 lists this ID as zone6.offset; the value here (0.0) is the installer-manual default (0 °C), as in the other zones that are not set up here; zone 6 is not used on this unit, so this cannot be checked here | `0000` |
| `6576` | Zone 6 fixed flow temperature (zone not used here) | 30.12.2026: zone family `6571`…`6576` (second ID byte 71…76 = zones 1–6); zones 1–3 (`6571` / `6572` / `6573`) confirmed via Sensys 4.0.2 / 5.0.2 / 6.0.2; claytonn73 lists this ID as zone6.fixed_flow_setpoint; the value here (40.0) is the installer-manual default (40 °C in the high temperature range), as in the other zones that are not set up here; zone 6 is not used on this unit, so this cannot be checked here | `9001` |
| `6676` | Zone 6 heating flow upper limit (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `6671`…`6676` (second ID byte 71…76 = zones 1–6); 45.0 in zones 1–2, which use the low temperature range (0081/0082 = 0), and 70.0 in zones 3–6, which keep the high range (0083…0086 = 1): the upper ends of the Max T setting range in the installer manual; zone 6 is not used on this unit | `bc02` |
| `6776` | Zone 6 heating flow lower limit (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `6771`…`6776` (second ID byte 71…76 = zones 1–6); 20.0 in all six zones: the lower end of the Max T and Min T setting ranges in both temperature ranges (installer manual); zone 6 is not used on this unit | `c800` |
| `6a76` | Zone 6 heating curve slope (zone not used here) | named from the ID structure (same parameter number as 6a71 / 6a72 in zones 1 / 2); not checked, upstream names differ \| constant in the 15.11–09.12.2026 capture \| 30.12.2026: zone family `6a71`…`6a76` (second ID byte 71…76 = zones 1–6); zones 1–3 (`6a71` / `6a72` / `6a73`) confirmed via Sensys 4.2.2 / 5.2.2 / 6.2.2; claytonn73 lists this ID as zone6.slope; the value here (1.5) is the installer-manual default (1.5 in the high temperature range), as in the other zones that are not set up here; zone 6 is not used on this unit, so this cannot be checked here | `9600` |
| `7076` | Zone 6 cooling fixed flow temperature (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7071`…`7076` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 4.5.0 (zone 1) T Set Cool, default 7 °C fan coil / 18 °C underfloor; claytonn73: zone6.cooling_fixed_flow_setpoint; value here 7.0, the manual default, as in the other zones that are not set up here; zone 6 is not used on this unit | `4600 000f` |
| `7176` | Zone 6 cooling maximum flow temperature (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7171`…`7176` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 4.5.6 (zone 1) Max T, default 12 °C fan coil / 23 °C underfloor; claytonn73: zone6.cooling_lwt_max; value here 12.0, the manual default, as in the other zones that are not set up here; zone 6 is not used on this unit | `7800` |
| `7276` | Zone 6 cooling flow upper limit (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7271`…`7276` (second ID byte 71…76 = zones 1–6); claytonn73: zone6.cooling_lwt_max_custom; 23.0 in zone 2, which uses underfloor cooling (0682 = 1), and 15.0 in the fan-coil zones: the upper ends of the cooling Max T setting range in the installer manual; zone 6 is not used on this unit | `9600` |
| `7376` | Zone 6 cooling minimum flow temperature (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7371`…`7376` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 4.5.7 (zone 1) Min T, default 7 °C fan coil / 18 °C underfloor; claytonn73: zone6.cooling_lwt_min; value here 7.0, the manual default, as in the other zones that are not set up here; zone 6 is not used on this unit | `4600` |
| `7476` | Zone 6 cooling flow lower limit (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7471`…`7476` (second ID byte 71…76 = zones 1–6); claytonn73: zone6.cooling_lwt_min_custom; 15.0 in zone 2 (underfloor cooling, 0682 = 1) and 7.0 in the fan-coil zones: the lower ends of the cooling Min T setting range in the installer manual; zone 6 is not used on this unit | `4600` |
| `7576` | Zone 6 cooling curve offset (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7571`…`7576` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 4.5.4 (zone 1) Offset, default 0 °C; claytonn73: zone6.cooling_offset; value here 0.0, the manual default, as in the other zones that are not set up here; zone 6 is not used on this unit | `0000` |
| `7676` | Zone 6 cooling curve slope (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7671`…`7676` (second ID byte 71…76 = zones 1–6); installer manual (parameter table) 4.5.3 (zone 1) Slope, default 25 fan coil / 20 underfloor (curve number, 18–33 fan coil, 0–60 underfloor); claytonn73: zone6.cooling_slope; value here 25, the manual default, as in the other zones that are not set up here; zone 6 is not used on this unit | `1900` |
| `7976` | Zone 6 automatic winter mode threshold (zone not used here) | 30.12.2026: zone family `7971`…`7976` (second ID byte 71…76 = zones 1–6); zones 1–3 (`7971` / `7972` / `7973`) confirmed via Sensys 4.1.1 / 5.1.1 / 6.1.1; claytonn73 lists this ID as zone6.winter_mode_temp; the value here (20.0) is the installer-manual default (20 °C), as in the other zones that are not set up here; zone 6 is not used on this unit, so this cannot be checked here | `c800` |
| `7a76` | Zone 6 automatic winter mode delay (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `7a71`…`7a76` (second ID byte 71…76 = zones 1–6); zones 1–3 (`7a71` / `7a72` / `7a73`) confirmed via Sensys 4.1.2 / 5.1.2 / 6.1.2; claytonn73 lists this ID as zone6.winter_mode_delay; the value here (300) is the installer-manual default (300 min), as in the other zones that are not set up here; zone 6 is not used on this unit, so this cannot be checked here | `2c01` |
| `d079` | Zone 1 heating type | 30.12.2026: zone family `d079`…`d07e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.7.0 Heating Type, default 0 = floor heating; claytonn73: ignored.heating_type; zones 1–6 here: 1, 0, 1, 1, 1, 1 (manual default 0); not checkable on this unit: the 4.7 group is shown only with thermoregulation logic n.2.7 = 1 (Smart) | `01 dc` |
| `d179` | Zone 1 building insulation level | 30.12.2026: zone family `d179`…`d17e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.7.2 Building Isolation Level, default 0 = poor; claytonn73: ignored.building_isolation_level; value here 0, the manual default; not checkable on this unit: the 4.7 group is shown only with thermoregulation logic n.2.7 = 1 (Smart) | `00` |
| `d279` | Zone 1 building size | 30.12.2026: zone family `d279`…`d27e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.7.3 Building Size, default 0 = small; claytonn73: ignored.building_size; value here 0, the manual default; not checkable on this unit: the 4.7 group is shown only with thermoregulation logic n.2.7 = 1 (Smart) | `00` |
| `d379` | Zone 1 Smart-logic room influence | 30.12.2026: zone family `d379`…`d37e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.7.1 Room Influence, default 0 = off; claytonn73: ignored.room_influence; value here 0, the manual default; not checkable on this unit: the 4.7 group is shown only with thermoregulation logic n.2.7 = 1 (Smart) | `00` |
| `d479` | Zone 1 name (list index) | 30.12.2026: zone family `d479`…`d47e` (second ID byte 79…7e = zones 1–6); claytonn73: zone1.name; value here 0; Sensys read on 16.11.2026 (fe 200e value / min / max): 0, range 0–24 | `00` |
| `d679` | Zone 1 cooling controller | 30.12.2026: zone family `d679`…`d67e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.8.4 Cooling controller, default 1 = room thermostat; claytonn73: ignored.cooling_controller; value here 1, the manual default; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `01` |
| `da79` | Zone 1 humidity control threshold | 30.12.2026: zone family `da79`…`da7e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.8.7 Humidity Control Threshold, default 70 % (40–100); claytonn73: ignored.humidity_control_threshold; value here 70, the manual default; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `46` |
| `db79` | Zone 1 humidity control hysteresis | 30.12.2026: zone family `db79`…`db7e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.8.8 Humidity Control Hysteresis, default 10 % (0–30); claytonn73: ignored.humidity_control_hysterisis; value here 10, the manual default; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `0a` |
| `d07a` | Zone 2 heating type | 30.12.2026: zone family `d079`…`d07e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 5.7.0 Heating Type, default 0 = floor heating; claytonn73: zone2.heating_type; value here 0; not checkable on this unit: the 4.7 group is shown only with thermoregulation logic n.2.7 = 1 (Smart) | `00` |
| `d17a` | Zone 2 building insulation level | 30.12.2026: zone family `d179`…`d17e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 5.7.2 Building Isolation Level, default 0 = poor; claytonn73: zone2.building_isolation_level; value here 0, the manual default; not checkable on this unit: the 4.7 group is shown only with thermoregulation logic n.2.7 = 1 (Smart) | `00` |
| `d27a` | Zone 2 building size | 30.12.2026: zone family `d279`…`d27e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 5.7.3 Building Size, default 0 = small; claytonn73: zone2.building_size; value here 0, the manual default; not checkable on this unit: the 4.7 group is shown only with thermoregulation logic n.2.7 = 1 (Smart) | `00` |
| `d37a` | Zone 2 Smart-logic room influence | 30.12.2026: zone family `d379`…`d37e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 5.7.1 Room Influence, default 0 = off; claytonn73: zone2.room_influence; value here 0, the manual default; not checkable on this unit: the 4.7 group is shown only with thermoregulation logic n.2.7 = 1 (Smart) | `00` |
| `d47a` | Zone 2 name (list index) | 30.12.2026: zone family `d479`…`d47e` (second ID byte 79…7e = zones 1–6); claytonn73: zone2.name; value here 0; Sensys read on 16.11.2026 (fe 200e value / min / max): 0, range 0–24 | `00` |
| `d67a` | Zone 2 cooling controller | 30.12.2026: zone family `d679`…`d67e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 5.8.4 Cooling controller, default 1 = room thermostat; claytonn73: zone2.cooling_controller; value here 1, the manual default; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `01` |
| `da7a` | Zone 2 humidity control threshold | 30.12.2026: zone family `da79`…`da7e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 5.8.7 Humidity Control Threshold, default 70 % (40–100); claytonn73: zone2.humidity_control_threshold; value here 70, the manual default; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `46` |
| `db7a` | Zone 2 humidity control hysteresis | 30.12.2026: zone family `db79`…`db7e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 5.8.8 Humidity Control Hysteresis, default 10 % (0–30); claytonn73: zone2.humidity_control_hysterisis; value here 10, the manual default; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `0a` |
| `d07b` | Zone 3 heating type | 30.12.2026: zone family `d079`…`d07e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 6.7.0 Heating Type, default 0 = floor heating; claytonn73: zone3.heating_type; value here 1; not checkable on this unit: the 4.7 group is shown only with thermoregulation logic n.2.7 = 1 (Smart) | `01` |
| `d17b` | Zone 3 building insulation level | 30.12.2026: zone family `d179`…`d17e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 6.7.2 Building Isolation Level, default 0 = poor; claytonn73: zone3.building_isolation_level; value here 0, the manual default, as in the other zones that are not set up here; not checkable on this unit: the 4.7 group is shown only with thermoregulation logic n.2.7 = 1 (Smart) | `00` |
| `d27b` | Zone 3 building size | 30.12.2026: zone family `d279`…`d27e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 6.7.3 Building Size, default 0 = small; claytonn73: zone3.building_size; value here 0, the manual default, as in the other zones that are not set up here; not checkable on this unit: the 4.7 group is shown only with thermoregulation logic n.2.7 = 1 (Smart) | `00` |
| `d37b` | Zone 3 Smart-logic room influence | 30.12.2026: zone family `d379`…`d37e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 6.7.1 Room Influence, default 0 = off; claytonn73: zone3.room_influence; value here 0, the manual default, as in the other zones that are not set up here; not checkable on this unit: the 4.7 group is shown only with thermoregulation logic n.2.7 = 1 (Smart) | `00` |
| `d47b` | Zone 3 name (list index) | 30.12.2026: zone family `d479`…`d47e` (second ID byte 79…7e = zones 1–6); claytonn73: zone3.name; value here 0; Sensys read on 16.11.2026 (fe 200e value / min / max): 0, range 0–24 | `00` |
| `d67b` | Zone 3 cooling controller | 30.12.2026: zone family `d679`…`d67e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 6.8.4 Cooling controller, default 1 = room thermostat; claytonn73: zone3.cooling_controller; value here 1, the manual default, as in the other zones that are not set up here; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `01` |
| `da7b` | Zone 3 humidity control threshold | 30.12.2026: zone family `da79`…`da7e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 6.8.7 Humidity Control Threshold, default 70 % (40–100); claytonn73: zone3.humidity_control_threshold; value here 70, the manual default, as in the other zones that are not set up here; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `46` |
| `db7b` | Zone 3 humidity control hysteresis | 30.12.2026: zone family `db79`…`db7e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 6.8.8 Humidity Control Hysteresis, default 10 % (0–30); claytonn73: zone3.humidity_control_hysterisis; value here 10, the manual default, as in the other zones that are not set up here; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `0a` |
| `c07c` | Zone 4 thermoregulation type (zone not used here) | 30.12.2026: zone family `c079`…`c07e` (second ID byte 79…7e = zones 1–6); zones 1–3 (`c079` / `c07a` / `c07b`) confirmed via Sensys 4.2.1 / 5.2.1 / 6.2.1; claytonn73 lists this ID as zone4.heat_therm_type; the value here (1) is the installer-manual default (1 = basic thermoregulation), as in the other zones that are not set up here; zone 4 is not used on this unit, so this cannot be checked here | `01` |
| `c27c` | Zone 4 room influence (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `c279`…`c27e` (second ID byte 79…7e = zones 1–6); zones 1–3 (`c279` / `c27a` / `c27b`) confirmed via Sensys 4.2.4 / 5.2.4 / 6.2.4; claytonn73 lists this ID as zone4.room_influence_proportion; the value here (10) is the installer-manual default (10 in the high temperature range), as in the other zones that are not set up here; zone 4 is not used on this unit, so this cannot be checked here | `0a` |
| `c67c` | unknown c67c limits | named in: claytonn73, koszoaron | `02` |
| `ce7c` | Zone 4 heat request mode (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `ce79`…`ce7e` (second ID byte 79…7e = zones 1–6); zones 1–3 (`ce79` / `ce7a` / `ce7b`) confirmed via Sensys 4.2.9 / 5.2.9 / 6.2.9; claytonn73 lists this ID as zone4.heat_request_mode; the value here (0) is the installer-manual default (0 = standard), as in the other zones that are not set up here; zone 4 is not used on this unit, so this cannot be checked here | `00` |
| `d07c` | Zone 4 heating type (zone not used here) | 30.12.2026: zone family `d079`…`d07e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.7.0 (zone 1) Heating Type, default 0 = floor heating; claytonn73: zone4.heating_type; value here 1; zone 4 is not used on this unit | `01` |
| `d17c` | Zone 4 building insulation level (zone not used here) | 30.12.2026: zone family `d179`…`d17e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.7.2 (zone 1) Building Isolation Level, default 0 = poor; claytonn73: zone4.building_isolation_level; value here 0, the manual default, as in the other zones that are not set up here; zone 4 is not used on this unit | `00` |
| `d27c` | Zone 4 building size (zone not used here) | 30.12.2026: zone family `d279`…`d27e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.7.3 (zone 1) Building Size, default 0 = small; claytonn73: zone4.building_size; value here 0, the manual default, as in the other zones that are not set up here; zone 4 is not used on this unit | `00` |
| `d37c` | Zone 4 Smart-logic room influence (zone not used here) | 30.12.2026: zone family `d379`…`d37e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.7.1 (zone 1) Room Influence, default 0 = off; claytonn73: zone4.room_influence; value here 0, the manual default, as in the other zones that are not set up here; zone 4 is not used on this unit | `00` |
| `d47c` | Zone 4 name (list index) (zone not used here) | 30.12.2026: zone family `d479`…`d47e` (second ID byte 79…7e = zones 1–6); claytonn73: zone4.name; value here 0; zone 4 is not used on this unit | `00` |
| `d57c` | Zone 4 heating controller (zone not used here) | 30.12.2026: zone family `d579`…`d57e` (second ID byte 79…7e = zones 1–6); zones 1–3 (`d579` / `d57a` / `d57b`) confirmed via Sensys 4.8.3 / 5.8.3 / 6.8.3; claytonn73 lists this ID as zone4.heating_controller; the value here (2) is the installer-manual default (2 = room sensor), as in the other zones that are not set up here; zone 4 is not used on this unit, so this cannot be checked here | `02` |
| `d67c` | Zone 4 cooling controller (zone not used here) | 30.12.2026: zone family `d679`…`d67e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.8.4 (zone 1) Cooling controller, default 1 = room thermostat; claytonn73: zone4.cooling_controller; value here 1, the manual default, as in the other zones that are not set up here; zone 4 is not used on this unit | `01` |
| `da7c` | Zone 4 humidity control threshold (zone not used here) | 30.12.2026: zone family `da79`…`da7e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.8.7 (zone 1) Humidity Control Threshold, default 70 % (40–100); claytonn73: zone4.humidity_control_threshold; value here 70, the manual default, as in the other zones that are not set up here; zone 4 is not used on this unit | `46` |
| `db7c` | Zone 4 humidity control hysteresis (zone not used here) | 30.12.2026: zone family `db79`…`db7e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.8.8 (zone 1) Humidity Control Hysteresis, default 10 % (0–30); claytonn73: zone4.humidity_control_hysterisis; value here 10, the manual default, as in the other zones that are not set up here; zone 4 is not used on this unit | `0a` |
| `c07d` | Zone 5 thermoregulation type (zone not used here) | 30.12.2026: zone family `c079`…`c07e` (second ID byte 79…7e = zones 1–6); zones 1–3 (`c079` / `c07a` / `c07b`) confirmed via Sensys 4.2.1 / 5.2.1 / 6.2.1; claytonn73 lists this ID as zone5.heat_therm_type; the value here (1) is the installer-manual default (1 = basic thermoregulation), as in the other zones that are not set up here; zone 5 is not used on this unit, so this cannot be checked here | `01` |
| `c27d` | Zone 5 room influence (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `c279`…`c27e` (second ID byte 79…7e = zones 1–6); zones 1–3 (`c279` / `c27a` / `c27b`) confirmed via Sensys 4.2.4 / 5.2.4 / 6.2.4; claytonn73 lists this ID as zone5.room_influence_proportion; the value here (10) is the installer-manual default (10 in the high temperature range), as in the other zones that are not set up here; zone 5 is not used on this unit, so this cannot be checked here | `0a` |
| `c67d` | unknown c67d limits | named in: claytonn73, koszoaron | `02` |
| `ce7d` | Zone 5 heat request mode (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `ce79`…`ce7e` (second ID byte 79…7e = zones 1–6); zones 1–3 (`ce79` / `ce7a` / `ce7b`) confirmed via Sensys 4.2.9 / 5.2.9 / 6.2.9; claytonn73 lists this ID as zone5.heat_request_mode; the value here (0) is the installer-manual default (0 = standard), as in the other zones that are not set up here; zone 5 is not used on this unit, so this cannot be checked here | `00` |
| `d07d` | Zone 5 heating type (zone not used here) | 30.12.2026: zone family `d079`…`d07e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.7.0 (zone 1) Heating Type, default 0 = floor heating; claytonn73: zone5.heating_type; value here 1; zone 5 is not used on this unit | `01` |
| `d17d` | Zone 5 building insulation level (zone not used here) | 30.12.2026: zone family `d179`…`d17e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.7.2 (zone 1) Building Isolation Level, default 0 = poor; claytonn73: zone5.building_isolation_level; value here 0, the manual default, as in the other zones that are not set up here; zone 5 is not used on this unit | `00` |
| `d27d` | Zone 5 building size (zone not used here) | 30.12.2026: zone family `d279`…`d27e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.7.3 (zone 1) Building Size, default 0 = small; claytonn73: zone5.building_size; value here 0, the manual default, as in the other zones that are not set up here; zone 5 is not used on this unit | `00` |
| `d37d` | Zone 5 Smart-logic room influence (zone not used here) | 30.12.2026: zone family `d379`…`d37e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.7.1 (zone 1) Room Influence, default 0 = off; claytonn73: zone5.room_influence; value here 0, the manual default, as in the other zones that are not set up here; zone 5 is not used on this unit | `00` |
| `d47d` | Zone 5 name (list index) (zone not used here) | 30.12.2026: zone family `d479`…`d47e` (second ID byte 79…7e = zones 1–6); claytonn73: zone5.name; value here 0; zone 5 is not used on this unit | `00` |
| `d57d` | Zone 5 heating controller (zone not used here) | 30.12.2026: zone family `d579`…`d57e` (second ID byte 79…7e = zones 1–6); zones 1–3 (`d579` / `d57a` / `d57b`) confirmed via Sensys 4.8.3 / 5.8.3 / 6.8.3; claytonn73 lists this ID as zone5.heating_controller; the value here (2) is the installer-manual default (2 = room sensor), as in the other zones that are not set up here; zone 5 is not used on this unit, so this cannot be checked here | `02` |
| `d67d` | Zone 5 cooling controller (zone not used here) | 30.12.2026: zone family `d679`…`d67e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.8.4 (zone 1) Cooling controller, default 1 = room thermostat; claytonn73: zone5.cooling_controller; value here 1, the manual default, as in the other zones that are not set up here; zone 5 is not used on this unit | `01` |
| `da7d` | Zone 5 humidity control threshold (zone not used here) | 30.12.2026: zone family `da79`…`da7e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.8.7 (zone 1) Humidity Control Threshold, default 70 % (40–100); claytonn73: zone5.humidity_control_threshold; value here 70, the manual default, as in the other zones that are not set up here; zone 5 is not used on this unit | `46` |
| `db7d` | Zone 5 humidity control hysteresis (zone not used here) | 30.12.2026: zone family `db79`…`db7e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.8.8 (zone 1) Humidity Control Hysteresis, default 10 % (0–30); claytonn73: zone5.humidity_control_hysterisis; value here 10, the manual default, as in the other zones that are not set up here; zone 5 is not used on this unit | `0a` |
| `c07e` | Zone 6 thermoregulation type (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `c079`…`c07e` (second ID byte 79…7e = zones 1–6); zones 1–3 (`c079` / `c07a` / `c07b`) confirmed via Sensys 4.2.1 / 5.2.1 / 6.2.1; claytonn73 lists this ID as zone6.heat_therm_type; the value here (1) is the installer-manual default (1 = basic thermoregulation), as in the other zones that are not set up here; zone 6 is not used on this unit, so this cannot be checked here | `01` |
| `c27e` | Zone 6 room influence (zone not used here) | 30.12.2026: zone family `c279`…`c27e` (second ID byte 79…7e = zones 1–6); zones 1–3 (`c279` / `c27a` / `c27b`) confirmed via Sensys 4.2.4 / 5.2.4 / 6.2.4; claytonn73 lists this ID as zone6.room_influence_proportion; the value here (10) is the installer-manual default (10 in the high temperature range), as in the other zones that are not set up here; zone 6 is not used on this unit, so this cannot be checked here | `0a` |
| `c67e` | unknown c67e limits | named in: claytonn73, koszoaron | `02` |
| `ce7e` | Zone 6 heat request mode (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `ce79`…`ce7e` (second ID byte 79…7e = zones 1–6); zones 1–3 (`ce79` / `ce7a` / `ce7b`) confirmed via Sensys 4.2.9 / 5.2.9 / 6.2.9; claytonn73 lists this ID as zone6.heat_request_mode; the value here (0) is the installer-manual default (0 = standard), as in the other zones that are not set up here; zone 6 is not used on this unit, so this cannot be checked here | `00` |
| `d07e` | Zone 6 heating type (zone not used here) | 30.12.2026: zone family `d079`…`d07e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.7.0 (zone 1) Heating Type, default 0 = floor heating; claytonn73: zone6.heating_type; value here 1; zone 6 is not used on this unit | `01` |
| `d17e` | Zone 6 building insulation level (zone not used here) | 30.12.2026: zone family `d179`…`d17e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.7.2 (zone 1) Building Isolation Level, default 0 = poor; claytonn73: zone6.building_isolation_level; value here 0, the manual default, as in the other zones that are not set up here; zone 6 is not used on this unit | `00` |
| `d27e` | Zone 6 building size (zone not used here) | 30.12.2026: zone family `d279`…`d27e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.7.3 (zone 1) Building Size, default 0 = small; claytonn73: zone6.building_size; value here 0, the manual default, as in the other zones that are not set up here; zone 6 is not used on this unit | `00` |
| `d37e` | Zone 6 Smart-logic room influence (zone not used here) | 30.12.2026: zone family `d379`…`d37e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.7.1 (zone 1) Room Influence, default 0 = off; claytonn73: zone6.room_influence; value here 0, the manual default, as in the other zones that are not set up here; zone 6 is not used on this unit | `00` |
| `d47e` | Zone 6 name (list index) (zone not used here) | 30.12.2026: zone family `d479`…`d47e` (second ID byte 79…7e = zones 1–6); claytonn73: zone6.name; value here 0; zone 6 is not used on this unit | `00` |
| `d57e` | Zone 6 heating controller (zone not used here) | 30.12.2026: zone family `d579`…`d57e` (second ID byte 79…7e = zones 1–6); zones 1–3 (`d579` / `d57a` / `d57b`) confirmed via Sensys 4.8.3 / 5.8.3 / 6.8.3; claytonn73 lists this ID as zone6.heating_controller; the value here (2) is the installer-manual default (2 = room sensor), as in the other zones that are not set up here; zone 6 is not used on this unit, so this cannot be checked here | `02` |
| `d67e` | Zone 6 cooling controller (zone not used here) | 30.12.2026: zone family `d679`…`d67e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.8.4 (zone 1) Cooling controller, default 1 = room thermostat; claytonn73: zone6.cooling_controller; value here 1, the manual default, as in the other zones that are not set up here; zone 6 is not used on this unit | `01` |
| `da7e` | Zone 6 humidity control threshold (zone not used here) | 30.12.2026: zone family `da79`…`da7e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.8.7 (zone 1) Humidity Control Threshold, default 70 % (40–100); claytonn73: zone6.humidity_control_threshold; value here 70, the manual default, as in the other zones that are not set up here; zone 6 is not used on this unit | `46` |
| `db7e` | Zone 6 humidity control hysteresis (zone not used here) | 30.12.2026: zone family `db79`…`db7e` (second ID byte 79…7e = zones 1–6); installer manual (parameter table) 4.8.8 (zone 1) Humidity Control Hysteresis, default 10 % (0–30); claytonn73: zone6.humidity_control_hysterisis; value here 10, the manual default, as in the other zones that are not set up here; zone 6 is not used on this unit | `0a` |
| `0681` | Zone 1 cooling temperature range | menu number from koszoaron (other Nimbus unit) \| confirmed on another Nimbus installation (koszoaron); not verified here \| value list from wrongisthenewright (unchecked here) \| 30.12.2026: zone family `0681`…`0686` (second ID byte 81…86 = zones 1–6); installer manual (parameter table) 4.5.1 Cooling Temp Range, default 0 = fan coil; claytonn73: ignored.cooling_temp_range; value here 0, the manual default; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `00` |
| `0981` | Zone 1 auto slope adaptation | 30.12.2026: zone family `0981`…`0986` (second ID byte 81…86 = zones 1–6); installer manual (parameter table) 4.7.5 Auto Slope Adaptation, default 0 = off; claytonn73: ignored.slope_adaptation; value here 0, the manual default; not checkable on this unit: the 4.7 group is shown only with thermoregulation logic n.2.7 = 1 (Smart) | `00` |
| `0682` | Zone 2 cooling temperature range | value list from wrongisthenewright (unchecked here) \| 30.12.2026: zone family `0681`…`0686` (second ID byte 81…86 = zones 1–6); installer manual (parameter table) 5.5.1 Cooling Temp Range, default 0 = fan coil; claytonn73: zone2.cooling_temp_range; value here 1; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `01` |
| `0982` | Zone 2 auto slope adaptation | 30.12.2026: zone family `0981`…`0986` (second ID byte 81…86 = zones 1–6); installer manual (parameter table) 5.7.5 Auto Slope Adaptation, default 0 = off; claytonn73: zone2.slope_adaptation; value here 0, the manual default; not checkable on this unit: the 4.7 group is shown only with thermoregulation logic n.2.7 = 1 (Smart) | `00` |
| `0683` | Zone 3 cooling temperature range | value list from wrongisthenewright (unchecked here) \| 30.12.2026: zone family `0681`…`0686` (second ID byte 81…86 = zones 1–6); installer manual (parameter table) 6.5.1 Cooling Temp Range, default 0 = fan coil; claytonn73: zone3.cooling_temp_range; value here 0, the manual default, as in the other zones that are not set up here; not checkable on this unit: the cooling menus are shown only with 1.8.0 cooling mode activation = 1 (0 here) | `00` |
| `0983` | Zone 3 auto slope adaptation | 30.12.2026: zone family `0981`…`0986` (second ID byte 81…86 = zones 1–6); installer manual (parameter table) 6.7.5 Auto Slope Adaptation, default 0 = off; claytonn73: zone3.slope_adaptation; value here 0, the manual default, as in the other zones that are not set up here; not checkable on this unit: the 4.7 group is shown only with thermoregulation logic n.2.7 = 1 (Smart) | `00` |
| `0084` | Zone 4 temperature range (low/high) (zone not used here) | 30.12.2026: zone family `0081`…`0086` (second ID byte 81…86 = zones 1–6); zones 1–3 (`0081` / `0082` / `0083`) confirmed via Sensys 4.2.0 / 5.2.0 / 6.2.0; claytonn73 lists this ID as zone4.heat_temp_range; the value here (1) is the installer-manual default (1 = high), as in the other zones that are not set up here; zone 4 is not used on this unit, so this cannot be checked here | `01` |
| `0684` | Zone 4 cooling temperature range (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `0681`…`0686` (second ID byte 81…86 = zones 1–6); installer manual (parameter table) 4.5.1 (zone 1) Cooling Temp Range, default 0 = fan coil; claytonn73: zone4.cooling_temp_range; value here 0, the manual default, as in the other zones that are not set up here; zone 4 is not used on this unit | `00` |
| `0784` | Zone 4 automatic winter mode on/off (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `0781`…`0786` (second ID byte 81…86 = zones 1–6); zones 1–3 (`0781` / `0782` / `0783`) confirmed via Sensys 4.1.0 / 5.1.0 / 6.1.0; claytonn73 lists this ID as zone4.winter_mode; the value here (0) is the installer-manual default (0 = off), as in the other zones that are not set up here; zone 4 is not used on this unit, so this cannot be checked here | `00` |
| `0884` | Zone 4 quick night setback (zone not used here) | 30.12.2026: zone family `0881`…`0886` (second ID byte 81…86 = zones 1–6); zones 1–3 (`0881` / `0882` / `0883`) confirmed via Sensys 4.2.8 / 5.2.8 / 6.2.8; claytonn73 lists this ID as zone4.quick_night_setback; the value here (0) is the installer-manual default (0 = off), as in the other zones that are not set up here; zone 4 is not used on this unit, so this cannot be checked here | `00` |
| `0984` | Zone 4 auto slope adaptation (zone not used here) | 30.12.2026: zone family `0981`…`0986` (second ID byte 81…86 = zones 1–6); installer manual (parameter table) 4.7.5 (zone 1) Auto Slope Adaptation, default 0 = off; claytonn73: zone4.slope_adaptation; value here 0, the manual default, as in the other zones that are not set up here; zone 4 is not used on this unit | `00` |
| `0085` | Zone 5 temperature range (low/high) (zone not used here) | value list from wrongisthenewright (unchecked here) \| 30.12.2026: zone family `0081`…`0086` (second ID byte 81…86 = zones 1–6); zones 1–3 (`0081` / `0082` / `0083`) confirmed via Sensys 4.2.0 / 5.2.0 / 6.2.0; claytonn73 lists this ID as zone5.heat_temp_range; the value here (1) is the installer-manual default (1 = high), as in the other zones that are not set up here; zone 5 is not used on this unit, so this cannot be checked here | `01` |
| `0685` | Zone 5 cooling temperature range (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `0681`…`0686` (second ID byte 81…86 = zones 1–6); installer manual (parameter table) 4.5.1 (zone 1) Cooling Temp Range, default 0 = fan coil; claytonn73: zone5.cooling_temp_range; value here 0, the manual default, as in the other zones that are not set up here; zone 5 is not used on this unit | `00` |
| `0785` | Zone 5 automatic winter mode on/off (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `0781`…`0786` (second ID byte 81…86 = zones 1–6); zones 1–3 (`0781` / `0782` / `0783`) confirmed via Sensys 4.1.0 / 5.1.0 / 6.1.0; claytonn73 lists this ID as zone5.winter_mode; the value here (0) is the installer-manual default (0 = off), as in the other zones that are not set up here; zone 5 is not used on this unit, so this cannot be checked here | `00` |
| `0885` | Zone 5 quick night setback (zone not used here) | 30.12.2026: zone family `0881`…`0886` (second ID byte 81…86 = zones 1–6); zones 1–3 (`0881` / `0882` / `0883`) confirmed via Sensys 4.2.8 / 5.2.8 / 6.2.8; claytonn73 lists this ID as zone5.quick_night_setback; the value here (0) is the installer-manual default (0 = off), as in the other zones that are not set up here; zone 5 is not used on this unit, so this cannot be checked here | `00` |
| `0985` | Zone 5 auto slope adaptation (zone not used here) | 30.12.2026: zone family `0981`…`0986` (second ID byte 81…86 = zones 1–6); installer manual (parameter table) 4.7.5 (zone 1) Auto Slope Adaptation, default 0 = off; claytonn73: zone5.slope_adaptation; value here 0, the manual default, as in the other zones that are not set up here; zone 5 is not used on this unit | `00` |
| `0086` | Zone 6 temperature range (low/high) (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `0081`…`0086` (second ID byte 81…86 = zones 1–6); zones 1–3 (`0081` / `0082` / `0083`) confirmed via Sensys 4.2.0 / 5.2.0 / 6.2.0; claytonn73 lists this ID as zone6.heat_temp_range; the value here (1) is the installer-manual default (1 = high), as in the other zones that are not set up here; zone 6 is not used on this unit, so this cannot be checked here | `01` |
| `0686` | Zone 6 cooling temperature range (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `0681`…`0686` (second ID byte 81…86 = zones 1–6); installer manual (parameter table) 4.5.1 (zone 1) Cooling Temp Range, default 0 = fan coil; claytonn73: zone6.cooling_temp_range; value here 0, the manual default, as in the other zones that are not set up here; zone 6 is not used on this unit | `00` |
| `0786` | Zone 6 automatic winter mode on/off (zone not used here) | also listed, unnamed, by koszoaron \| 30.12.2026: zone family `0781`…`0786` (second ID byte 81…86 = zones 1–6); zones 1–3 (`0781` / `0782` / `0783`) confirmed via Sensys 4.1.0 / 5.1.0 / 6.1.0; claytonn73 lists this ID as zone6.winter_mode; the value here (0) is the installer-manual default (0 = off), as in the other zones that are not set up here; zone 6 is not used on this unit, so this cannot be checked here | `00` |
| `0886` | Zone 6 quick night setback (zone not used here) | 30.12.2026: zone family `0881`…`0886` (second ID byte 81…86 = zones 1–6); zones 1–3 (`0881` / `0882` / `0883`) confirmed via Sensys 4.2.8 / 5.2.8 / 6.2.8; claytonn73 lists this ID as zone6.quick_night_setback; the value here (0) is the installer-manual default (0 = off), as in the other zones that are not set up here; zone 6 is not used on this unit, so this cannot be checked here | `00` |
| `0986` | Zone 6 auto slope adaptation (zone not used here) | 30.12.2026: zone family `0981`…`0986` (second ID byte 81…86 = zones 1–6); installer manual (parameter table) 4.7.5 (zone 1) Auto Slope Adaptation, default 0 = off; claytonn73: zone6.slope_adaptation; value here 0, the manual default, as in the other zones that are not set up here; zone 6 is not used on this unit | `00` |
| `1888` | buffer solar integration | named in: claytonn73, koszoaron | `00` |
| `1f88` | exogel kit activation | Sensys menu 1.12.x "(two more flags) (group)" read while photographing (16.11) | `00` |
| `db89` | thermo logic | named in: claytonn73, koszoaron, neske | `00` |
| `d28d` | buffer integration scheme | named in: claytonn73, koszoaron | `01` |
| `db8d` | aux output 3 | our register catalogue lists it in a group ("cc2a / d32a / db8d / dc8d"); group confirmed, this member not individually… | `00` |
| `dc8d` | aux output 4 | our register catalogue lists it in a group ("cc2a / d32a / db8d / dc8d"); group confirmed, this member not individually… | `00` |
| `7c8e` | climatic zone | named in: claytonn73, koszoaron | `0000` |
| `6d8f` | buffer reduced temperature cooling | named in: claytonn73, koszoaron | `e600` |
| `0491` | Zone 4 heat request (zone not used here) | 30.12.2026: zone family `0191`…`0691` (first ID byte 01…06 = zones 1–6); zones 1–3 (`0191` / `0291` / `0391`) confirmed via Sensys 4.3.4 / 5.3.4 / 6.3.4; claytonn73 lists this ID as zone4.heat_request_panel; value here 0; zone 4 is not used on this unit, so this cannot be checked here | `00` |
| `0591` | Zone 5 heat request (zone not used here) | value list from ysard (unchecked here) \| 30.12.2026: zone family `0191`…`0691` (first ID byte 01…06 = zones 1–6); zones 1–3 (`0191` / `0291` / `0391`) confirmed via Sensys 4.3.4 / 5.3.4 / 6.3.4; claytonn73 lists this ID as zone5.heat_request_panel; value here 0; zone 5 is not used on this unit, so this cannot be checked here | `00` |
| `0691` | Zone 6 heat request (zone not used here) | 30.12.2026: zone family `0191`…`0691` (first ID byte 01…06 = zones 1–6); zones 1–3 (`0191` / `0291` / `0391`) confirmed via Sensys 4.3.4 / 5.3.4 / 6.3.4; claytonn73 lists this ID as zone6.heat_request_panel; value here 0; zone 6 is not used on this unit, so this cannot be checked here | `00` |
| `c194` | Zone 1 active temperature level | koszoaron's value list (0 off, 1 time program, 2 manual) does not fit \| 28.12.2026: on a Nimbus FS 80 S (this repo's issue #23) 79 of 79 samples match the zone 1 room setpoint 6996 (0 with 5 °C frost protection, 1 with 10 °C reduced, 2 with 27 °C comfort), while c294–c694 stayed 2. Here: always 2 while 6996 is at the comfort setpoint 17.0 °C, and 0 only when the whole system was switched off (18.–20.11.2026, together with c294–c694); 1 never seen here \| 29.12.2026, 3-zone Nimbus Compact log (lvitya586/NetBridge issue #1): 0 there, like c294–c594, while that system was in holiday mode (2071 away until 19.03.2027) with all room setpoints 6996…6e96 at 5.0 °C | `02 00` |
| `c294` | Zone 2 active temperature level | also listed, unnamed, by koszoaron \| 28.12.2026: probably the zone 2 counterpart of c194 (zone 1 active level, see there): 2 here, and 0 together with c194 when the whole system was switched off (18.–20.11.2026); only zone 1 exists on this installation \| 29.12.2026, 3-zone Nimbus Compact log (lvitya586/NetBridge issue #1): the zone 2 room unit (Cube at f0) asks the energy manager for c294 with a broadcast 2000 read every ~64 s and gets 0 (holiday mode); a room unit asking for its own zone's level fits the meaning | `02 00` |
| `c394` | Zone 3 active temperature level | also listed, unnamed, by koszoaron \| 28.12.2026: probably the zone 3 counterpart of c194 (zone 1 active level, see there): 2 here, and 0 together with c194 when the whole system was switched off (18.–20.11.2026); only zone 1 exists on this installation \| 29.12.2026, 3-zone Nimbus Compact log (lvitya586/NetBridge issue #1): the zone 3 room unit (Cube at 01) asks the energy manager for c394 with a broadcast 2000 read every ~64 s and gets 0 (holiday mode) | `02 00` |
| `c494` | Zone 4 active temperature level | also listed, unnamed, by koszoaron \| 28.12.2026: probably the zone 4 counterpart of c194 (zone 1 active level, see there): 2 here, and 0 together with c194 when the whole system was switched off (18.–20.11.2026); only zone 1 exists on this installation | `02 00` |
| `c594` | Zone 5 active temperature level | also listed, unnamed, by koszoaron \| 28.12.2026: probably the zone 5 counterpart of c194 (zone 1 active level, see there): 2 here, and 0 together with c194 when the whole system was switched off (18.–20.11.2026); only zone 1 exists on this installation | `02 00` |
| `c694` | Zone 6 active temperature level | also listed, unnamed, by koszoaron \| 28.12.2026: probably the zone 6 counterpart of c194 (zone 1 active level, see there): 2 here, and 0 together with c194 when the whole system was switched off (18.–20.11.2026); only zone 1 exists on this installation | `02 00` |
| `6c96` | Zone 4 current room setpoint (zone not used here) | 30.12.2026: zone family `6996`…`6e96` (first ID byte 69…6e = zones 1–6); zones 1–3 (`6996` / `6a96` / `6b96`) confirmed via Sensys 4.3.1 / 5.3.1 / 6.3.1; claytonn73 lists this ID as zone4.room_setpoint; value here 19.0; zone 4 is not used on this unit, so this cannot be checked here | `be00 3200 0000` |
| `6d96` | Zone 5 current room setpoint (zone not used here) | 30.12.2026: zone family `6996`…`6e96` (first ID byte 69…6e = zones 1–6); zones 1–3 (`6996` / `6a96` / `6b96`) confirmed via Sensys 4.3.1 / 5.3.1 / 6.3.1; claytonn73 lists this ID as zone5.room_setpoint; value here 19.0; zone 5 is not used on this unit, so this cannot be checked here | `be00 3200 0000` |
| `6e96` | Zone 6 current room setpoint (zone not used here) | 30.12.2026: zone family `6996`…`6e96` (first ID byte 69…6e = zones 1–6); zones 1–3 (`6996` / `6a96` / `6b96`) confirmed via Sensys 4.3.1 / 5.3.1 / 6.3.1; claytonn73 lists this ID as zone6.room_setpoint; value here 19.0; zone 6 is not used on this unit, so this cannot be checked here | `be00 3200 0000` |
| `6497` | Zone 4 current flow temperature target (zone not used) | named in: koszoaron, ysard \| 29.12.2026: same ID family as the confirmed zone flow targets 6197–6397 (type T3, O = 1…6, group 97); zones that are not set up show 58.0 °C, here zones 3–6 and on a 3-zone Nimbus Compact (lvitya586/NetBridge issue #1 log) zones 4–6 (its zones 1–3 showed 35.0 °C); so the upstream name "hot water target temp 2" probably does not fit \| lvitya586/NetBridge 2038 reference (object model): 6197…6797 is one first-byte instance family with base 60, like 0990…0e90 (base 08) and c194…c794 (base c0) | `4402` |
| `6597` | Zone 5 current flow temperature target (zone not used) | also listed, unnamed, by koszoaron \| 29.12.2026: same ID family as the confirmed zone flow targets 6197–6397 (type T3, O = 1…6, group 97); zones that are not set up show 58.0 °C, here zones 3–6 and on a 3-zone Nimbus Compact (lvitya586/NetBridge issue #1 log) zones 4–6 (its zones 1–3 showed 35.0 °C) \| lvitya586/NetBridge 2038 reference (object model): 6197…6797 is one first-byte instance family with base 60, like 0990…0e90 (base 08) and c194…c794 (base c0) | `4402` |
| `6697` | Zone 6 current flow temperature target (zone not used) | also listed, unnamed, by koszoaron \| 29.12.2026: same ID family as the confirmed zone flow targets 6197–6397 (type T3, O = 1…6, group 97); zones that are not set up show 58.0 °C, here zones 3–6 and on a 3-zone Nimbus Compact (lvitya586/NetBridge issue #1 log) zones 4–6 (its zones 1–3 showed 35.0 °C) \| lvitya586/NetBridge 2038 reference (object model): 6197…6797 is one first-byte instance family with base 60, like 0990…0e90 (base 08) and c194…c794 (base c0) | `4402` |
| `489d` | broadcast 489d | constant in the 15.11–09.12.2026 capture \| first byte 0x48 means an unsigned counter-type value (see "How an ID is built" in protocol-notes.md), so probably not a temperature \| 29.12.2026: the same constant bytes 00 3f from the energy manager on a 3-zone Nimbus Compact (lvitya586/NetBridge issue #1 log) | `003f` |
| `c9c1` | Zone 1 relative humidity? | 16.–17.12.2026: 33–39, slowly varying; weak correlation only (r = −0.60 with the flow setpoint), so "humidity" is not verified \| 20.–27.12.2026: always the low byte of the Sensys broadcast 489d (296 → 40), so both carry the same value; does not follow the house humidity sensors (40–48 %) \| 28.12.2026: the same on a Nimbus FS 80 S (this repo's issue #23): Sensys 489d 298–305, c9c1 40–49, 48 of 50 pairs are exact low-byte matches \| 29.12.2026: also on a 3-zone Nimbus Compact (lvitya586/NetBridge issue #1 log): 60 = low byte of its Sensys 489d (316), so three installations match \| 30.12.2026: claytonn73 reads c9c1…cec1 as the zone 1–6 humidity (zone1.csv: Z1 Humidity); the installer manual has 4.3.7 / 5.3.7 / 6.3.7 Relative humidity (%); c9c1 is the first byte of Sensys 489d (second byte always 01): 35–41 here (heated house in winter) and 60 on the unheated 3-zone Nimbus Compact (lvitya586/NetBridge issue #1 log), both plausible humidity values; the weak negative correlation with the flow setpoint (colder weather, drier indoor air) fits too; against it: on 20.–27.12 it did not follow the house humidity sensors (40–48 %), so this stays open | `26 25 27 24 28 23` |
| `cac1` | Zone 2 relative humidity | 30.12.2026: zone family `c9c1`…`cec1` (first ID byte c9…ce = zones 1–6); installer manual (parameter table) 5.3.7 Relative humidity; claytonn73: zone2.humidity; 0 here (no humidity sensor in this zone) | `00` |
| `cbc1` | Zone 3 relative humidity | 30.12.2026: zone family `c9c1`…`cec1` (first ID byte c9…ce = zones 1–6); installer manual (parameter table) 6.3.7 Relative humidity; claytonn73: zone3.humidity; 0 here (no humidity sensor in this zone) | `00` |
| `ccc1` | Zone 4 relative humidity (zone not used here) | 30.12.2026: zone family `c9c1`…`cec1` (first ID byte c9…ce = zones 1–6); installer manual (parameter table) 4.3.7 (zone 1) Relative humidity; claytonn73: zone4.humidity; 0 here (no humidity sensor in this zone); zone 4 is not used on this unit | `00` |
| `cdc1` | Zone 5 relative humidity (zone not used here) | 30.12.2026: zone family `c9c1`…`cec1` (first ID byte c9…ce = zones 1–6); installer manual (parameter table) 4.3.7 (zone 1) Relative humidity; claytonn73: zone5.humidity; 0 here (no humidity sensor in this zone); zone 5 is not used on this unit | `00` |
| `cec1` | Zone 6 relative humidity (zone not used here) | 30.12.2026: zone family `c9c1`…`cec1` (first ID byte c9…ce = zones 1–6); installer manual (parameter table) 4.3.7 (zone 1) Relative humidity; claytonn73: zone6.humidity; 0 here (no humidity sensor in this zone); zone 6 is not used on this unit | `00` |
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
| `6971` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6b71` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6c71` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6972` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6b72` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6c72` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6973` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6b73` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6c73` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6974` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6b74` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6c74` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6975` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6b75` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6c75` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6976` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6b76` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `6c76` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0000. | 0 (0.0) |
| `0277` | unknown | Requested, never answered; frames sent by Light Gateway (7f). | – |
| `c979` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d879` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d979` | unknown | Broadcast (2020); frames sent by energy manager (13); 2 distinct raw values. | 0 |
| `c97a` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d87a` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d97a` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `c97b` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d87b` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d97b` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `c97c` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d87c` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d97c` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `c97d` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d87d` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d97d` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `c97e` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d87e` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d97e` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `0281` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 01. | 1 |
| `0a81` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `0282` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 01. | 1 |
| `0a82` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `6382` | unknown | Broadcast (200e); frames sent by energy manager (13); constant raw value 0064. | 25600 (2560.0) |
| `0283` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 01. | 1 |
| `0a83` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `0284` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 01. | 1 |
| `0a84` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `0285` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 01. | 1 |
| `0a85` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `0286` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 01. | 1 |
| `0a86` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 00. | 0 |
| `d689` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 04. | 4 |
| `708a` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 0500. | 5 (0.5) |
| `718a` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 1e00. | 30 (3.0) |
| `d38d` | unknown | Broadcast (200f, 2020); asked for with broadcast reads; frames sent by energy manager (13); constant raw value 00. | 0 |
| `6f8f` | unknown | Broadcast (2020); frames sent by energy manager (13); constant raw value 3200. | 50 (5.0) |
| `c48f` | unknown | Broadcast (2020); frames sent by energy manager (13); 2 distinct raw values. | 1 |
| `d194` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 05. | 5 |
| `d294` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 03. | 3 |
| `d394` | unknown | Broadcast (2010); frames sent by energy manager (13); constant raw value 02. | 2 |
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
| `489d` | Room relative humidity? (first byte, %) | 16.–17.12.2026: 289–295, slowly varying; 20.–27.12.2026: 289–297, its low byte is always the energy manager's c9c1; not the room temperature (rooms 22.8–23.2 °C while it moved by 0.5) \| first byte 0x48 means an unsigned counter-type value (see "How an ID is built" in protocol-notes.md), so probably not a temperature \| 28.12.2026: the same on a Nimbus FS 80 S (this repo's issue #23): Sensys 489d 298–305, c9c1 40–49, 48 of 50 pairs are exact low-byte matches \| 29.12.2026, 3-zone Nimbus Compact log (lvitya586/NetBridge issue #1): its Sensys (master address 70, zone 1 room unit) sends 316 while flow, return, buffer, DHW tank and room temperatures are all 11.5–14.0 °C, so it is not a temperature (not the Sensys internal one either); the energy manager's c9c1 there is 60, the low byte again \| 30.12.2026: read as two bytes, the first byte is the energy manager's c9c1 (zone 1 relative humidity per claytonn73 and the installer manual 4.3.7) and the second is always 01: 0x21–0x29 = 33–41 % here, 0x3c = 60 % on the unheated 3-zone Nimbus Compact | `2601 2501 2701 2401 2801 2301` |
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
