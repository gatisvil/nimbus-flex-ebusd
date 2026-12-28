# Error codes (Nimbus R32, Sensys / Energy Manager)

Source: NIMBUS PLUS S NET R32 installation manual, chapter 7.3 (pages 96–99). The Nimbus Flex S NET R32 uses the same Energy Manager, TDM and Sensys menus.

Reset types: **volatile** clears on its own · **user** reset from Sensys · **power** needs the heat pump power switched off · **service** service reset only.

## Indoor unit (Energy Manager)

| Code | Description | What to check |
|---|---|---|
| 114 | Outside temperature not available | outdoor sensor (SE) |
| 730 / 732 | Buffer high / low probe error | buffer sensor (BUF) |
| 731 | Buffer overtemperature | buffer sensor, hydraulic scheme |
| 902 | System flow sensor damaged | flow sensor |
| 923 | Heating circuit pressure error | leaks, pressure switch and its cable |
| 924 | Communication error | cable between the TDM board and the Energy Manager |
| 927 | AUX inputs correspondence error | parameters 1.1.3 / 1.1.4 |
| 928 | Energy supply shutdown configuration error | parameter 1.1.5 |
| 933 | Flow sensor overtemperature | primary flow, flow sensor |
| 934 | DHW tank sensor damaged | TNK sensor |
| 935 | Tank overtemperature | 3-way valve stuck on DHW, tank sensor |
| 936 | Floor thermostat 1 error | IN-AUX2 STE (bridge it if no floor thermostat) |
| 937 | No circulation error | main circulator |
| 938 | Anode fault | anode wiring, water in cylinder, parameter 1.2.6 |
| 940 | Hydraulic scheme not defined | parameter 1.1.0 |
| 955 | Water flow check error | flow and return sensors |
| 970 | Aux pump configuration mismatch | parameter 1.2.5 |
| 2P2 | Thermal cleanse not complete | cleanse temperature not reached in 6 h; DHW draw, heater |
| 2P3 | DHW setpoint not reached in boost | DHW draw during boost, heater |
| 2P4 / 2P5 | Electric heater thermostat (manual / auto reset) | circulator, flow (13.9.3), safety thermostat |
| 2P7 | Precirculation error | flow meter, run air purge 1.12.0 |
| 2P8 | Low pressure warning | leaks, pressure switch |
| 2P9 | SG Ready input configuration error | only one of 1.1.0 / 1.1.1 set to SG |

## Outdoor unit

| Code | Description | Reset |
|---|---|---|
| 905 / 906 / 907 / 908 | Compressor / fan / 4-way valve / expansion valve mismatch | power |
| 909 | Fan off and heat pump on | power |
| 910 | Inverter–TDM communication error | volatile |
| 912 | 4-way valve error | service |
| 913 / 914 | LWT / TR sensor error | volatile |
| 917 | Freeze error | service |
| 918 | Pump down error | service |
| 922 | Freeze error | user |
| 931 | Inverter error (sub-code in 13.9.1, see below) | volatile |
| 947 | 4-way valve error | user |
| 950 | Compressor delivery sensor error | service |
| 951 | TD sensor error | user |
| 956 / 957 | Compressor / fan model mismatch | power |
| 960 | EWT sensor error | volatile |
| 962 | Defrost energy | volatile |
| 968 | ATGBUS TDM–EM communication error | volatile |
| 994 | Low refrigerant charge error | user |
| 997 / 998 | Compressor overcurrent | power / service |
| 9E5 | High-pressure switch intervention | volatile |
| 9E8 | Low-pressure switch error with compressor off | volatile |
| 9E9 | Klixon error with compressor off | volatile |
| 9E18 | ST1 safety thermostat error | volatile |
| 9E21 | Low refrigerant charge error | user |
| 9E22 | Machine empty error | service |
| 9E24 | EXV seized up | user |
| 9E28 / 9E29 | High pressure protection | user / service |
| 9E31 / 9E32 | Compressor thermostat protection | user / service |
| 9E34 / 9E35 | Low-pressure protection | user / service |
| 9E36 / 9E37 | Compressor phase current imbalance | user / service |
| 9E38 / 9E39 | Excessively steep compressor current variation | user / service |

9E4 is **not in the manual's list**. Sensys shows it as **"Modbus communication error"** (menu 13.13.0): a communication fault on the Modbus link between the indoor and outdoor unit, related to 910. Seen here a few times, first right after power-on; it cleared by itself.

## Inverter sub-codes (error 931, Sensys 13.9.1, eBUS `c54b` on 1e)

| Code | Description | 35 S / 50 S / 80 S | 80 S-T / 120 S / 150 S | 120 S-T / 150 S-T |
|---|---|---|---|---|
| 1 | Inverter output current sensor error | x | x | x |
| 2 | DC bus capacitor pre-charge error | x | | |
| 3 | Inverter input voltage sensor error | x | | |
| 4 | Inverter heat sink temperature sensor error | x | x | x |
| 5 | DSP & MCU communication error | x | | |
| 6 | Inverter input AC overcurrent | x | x | x |
| 7 | Inverter PFC current sensor error | | x | x |
| 8 | Inverter PFC temperature sensor error | | x | x |
| 9 | Corrupt EPROM | | x | x |
| 10 | PFC HW overcurrent | | x | x |
| 11 | PFC SW overcurrent | | x | x |
| 12 | Inverter PFC overvoltage | | x | x |
| 13 | A/D error | | x | x |
| 14 | Addressing error | | x | x |
| 15 | Compressor inverse rotation | | x | x |
| 16 | No current variation on compressor phase | | x | x |
| 17 | Misalignment between real and calculated speed | x | x | x |
| 18–26 | Vaux, Vstep, inrush, PFC inverter, DC bus overcurrent, module, loss of sync, PCB overheating, HW interruption | | | x |
| 27 | Absence of configuration | x | x | x |
| 28 | SW error | | | x |

The single-phase 80 S is in the first column: its possible sub-codes are 1–6, 17 and 27.

Note: older (non-R32) Nimbus Plus tables use different meanings (for example 17 = outdoor air sensor TO). Use the R32 table for R32 units.
