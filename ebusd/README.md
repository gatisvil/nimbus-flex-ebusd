# ebusd files

- `nimbus_local.csv` – definitions for this unit, loaded next to `ariston.csv` and `_templates.csv` from
  [wrongisthenewright/ebusd-configuration-ariston-bridgenet](https://github.com/wrongisthenewright/ebusd-configuration-ariston-bridgenet).
  Comments in the file say when and how each block was verified.
- `docker_run_ebusd.sh` – example container start. `--lograwdata` is needed for `decoder/bn.py`.

Notes:
- Lines with source address `7f` are **passive**: ebusd only decodes the Ariston Wi-Fi gateway's own reads. They stop updating if the gateway is offline (cloud disconnected). Add your own `r` lines without the QQ if you need those values without the cloud.
- Never poll `2001` from ebusd (31): on this setup it hung the adapter. Use `2000`.
- Writes (`w` lines) were tested on site one at a time, with the Sensys display checked and the old value restored. Lines marked `NOT TESTED` were never sent.
- Three local edits to `ariston.csv` (upstream may already differ):
  - `hydraulic_scheme` (dc28) enum;
  - `6176` broadcast renamed to `z6_lwt_min`;
  - `hybrid_status` (c94b) enum names.
