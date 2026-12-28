# Tools

`archive_daily.sh` – keeps a daily gzip archive of the ebusd raw log (run hourly with today's date and once after midnight without arguments). The long history is what made decoding possible.

`registers_to_mqtt.py` – publishes `registers/registers.csv` (from GitHub or a local path) as a retained MQTT discovery sensor (`sensor.nimbus_register_list` by default, one compact line per register in the `rows` attribute), so a Home Assistant markdown card can search it. `--labels local.json` overlays your own language (labels, writability words, sensor name/object_id); see the docstring. Uses the same MQTT settings as `decoder/bn.py` and never touches the bus.

`heater_analysis.py` – reads the raw log archive and reconstructs when and why the backup heater switches on (Sensys 1.3.3–1.3.5): 1-minute time series, heater events, buffer charge periods and a model fit. Read-only. Findings: [docs/backup-heater-analysis.md](../docs/backup-heater-analysis.md).

## gen_strings.py

Regenerates `strings.json`, `translations/en.json` and `translations/lv.json` of the Home Assistant integration from `custom_components/nimbus_flex/catalog.py`; the Latvian texts come from `translations_lv.py`. Run it after changing the catalogue.
