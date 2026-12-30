# ebusd files

- `nimbus_local.csv` – definitions for this unit, loaded next to `ariston.csv` and `_templates.csv` from
  [wrongisthenewright/ebusd-configuration-ariston-bridgenet](https://github.com/wrongisthenewright/ebusd-configuration-ariston-bridgenet).
  Comments in the file say when and how each block was verified.
- `docker_run_ebusd.sh` – example container start. `--lograwdata` is needed for `decoder/bn.py`.

Notes:
- Lines with source address `7f` are **passive**: ebusd only decodes the Ariston Wi-Fi gateway's own reads. They stop updating if the gateway is offline (cloud disconnected). Add your own `r` lines without the QQ if you need those values without the cloud.
- Never poll `2001` from ebusd (31): on this setup it hung the adapter. Use `2000`.
- Writes (`w` lines) were tested on site one at a time, with the Sensys display checked and the old value restored. Lines marked `NOT TESTED` (zone 2 and 3 mode) were never sent; this unit uses zone 1 only.
- `counter_4ada` and `counter_4cda` are the backup heater energy counters for heating and DHW (kWh); the message names are older than that finding. The Home Assistant integration shows them as *Backup heater energy, heating* and *Backup heater energy, DHW*.
- Before adding a periodic read to the heat pump (`1e`), read *Polling safety* in [docs/protocol-notes.md](../docs/protocol-notes.md#polling-safety-reads-of-1e-that-trigger-a-bus-re-scan).
- `sensys_hydraulics`, `sensys_inputs`, `sensys_outputs`, `buffer_charge_hours` and the `inst_*` lines (added 14.12.2026) are periodic reads that the Home Assistant integration uses for the pumps, valves, inputs and outputs, buffer charge hours and installer settings. The poll `sensys_tdm` of the same day is not included: every read of it caused a bus re-initialisation.
- Three local edits to `ariston.csv` (upstream may already differ):
  - `hydraulic_scheme` (dc28) enum;
  - `6176` broadcast renamed to `z6_lwt_min`;
  - `hybrid_status` (c94b) enum names.
