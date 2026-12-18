#!/usr/bin/env python3
"""Regenerate strings.json and translations/en.json of the Home Assistant integration
from custom_components/nimbus_flex/catalog.py. Run after changing the catalogue:

    python3 tools/gen_strings.py
"""

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMP = ROOT / "custom_components" / "nimbus_flex"

spec = importlib.util.spec_from_file_location("catalog", COMP / "catalog.py")
catalog = importlib.util.module_from_spec(spec)
sys.modules["catalog"] = catalog
spec.loader.exec_module(catalog)

# English labels for enum options; anything missing falls back to the slug in sentence case
OPTION_LABELS = {
    "dhw": "Domestic hot water", "heat": "Heating", "auto": "Auto (time program)",
    "by_program": "By time program", "always": "Always on", "eco": "Eco", "comfort": "Comfort",
    "reduced": "Reduced", "low": "Low temperature", "high": "High temperature",
    "time_based": "Time based", "stand_by": "Standby", "dhw_antifreeze": "DHW antifreeze",
    "pv": "PV", "buffer_heating_dhw": "Buffer heating + DHW", "buffer_cooling_dhw": "Buffer cooling + DHW",
    "heating_temp_reached": "Heating temperature reached", "pv_charge_request": "PV charge request",
    "defrost_17": "Defrost (17)", "overtemp_protection": "Overtemperature protection",
}


def label(opt: str) -> str:
    return OPTION_LABELS.get(opt, opt.replace("_", " ").capitalize())


CONFIG_FIELDS = {
    "ebusd_prefix": ("ebusd MQTT topic prefix", "The --mqtttopic prefix of ebusd, usually ebusd."),
    "decoder_prefix": ("BridgeNet decoder topic prefix", "Topic prefix of decoder/bn.py, usually nimbus_bn."),
    "zones": ("Number of heating zones", "Zone entities are created only for zones up to this number."),
    "enable_writes": (
        "Enable writes",
        "Adds controls that change heat pump settings (setpoints, modes, quiet mode, holiday). "
        "Off by default. Each setting can be written at most 12 times per hour.",
    ),
}


def form(title: str, description: str) -> dict:
    return {
        "title": title,
        "description": description,
        "data": {k: v[0] for k, v in CONFIG_FIELDS.items()},
        "data_description": {k: v[1] for k, v in CONFIG_FIELDS.items()},
    }


strings = {
    "config": {
        "step": {
            "user": form(
                "Nimbus Flex",
                "Read-only entities from ebusd (MQTT JSON) and the optional BridgeNet decoder. "
                "The MQTT integration must be set up first.",
            )
        },
        "error": {"invalid_prefix": "Use letters, digits, _, - and / only."},
        "abort": {"already_configured": "This ebusd topic prefix is already configured."},
    },
    "options": {
        "step": {"init": form("Nimbus Flex options", "Changes reload the integration.")},
        "error": {"invalid_prefix": "Use letters, digits, _, - and / only."},
    },
    "entity": {p: {} for p in ("binary_sensor", "button", "datetime", "number", "select", "sensor", "switch", "time")},
    "exceptions": {
        "writes_disabled": {"message": "Writes are disabled in the integration options."},
        "write_too_soon": {"message": "Wait {seconds} s before writing this setting again."},
        "write_limit": {
            "message": "This setting was written {count} times in the last hour. "
            "Writes are paused to protect the heat pump memory."
        },
        "out_of_range": {"message": "Value must be between {min} and {max}."},
        "holiday_past": {"message": "The holiday end must be at least 10 minutes in the future."},
    },
}

for item in catalog.ITEMS:
    entry = {"name": item.name}
    opts = item.options
    if item.platform == "sensor" and opts:
        entry["state"] = {o: label(o) for o in opts}
    strings["entity"][item.platform][item.key] = entry

for control in catalog.CONTROLS:
    entry = {"name": control.name}
    if control.platform == "select" and control.options:
        entry["state"] = {o: label(o) for o in control.options}
    strings["entity"][control.platform][control.key] = entry

text = json.dumps(strings, indent=2, ensure_ascii=False) + "\n"
(COMP / "strings.json").write_text(text, encoding="utf-8")
(COMP / "translations").mkdir(exist_ok=True)
(COMP / "translations" / "en.json").write_text(text, encoding="utf-8")
print(f"{len(catalog.ITEMS)} entities written")
