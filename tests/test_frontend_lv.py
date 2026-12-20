"""Bundled schedule card and the Latvian translation."""

from __future__ import annotations

import json
from pathlib import Path
import re

from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.core import HomeAssistant

from custom_components.nimbus_flex import frontend

COMP = Path(__file__).parent.parent / "custom_components" / "nimbus_flex"


def _keys(obj, prefix=""):
    if isinstance(obj, dict):
        out = set()
        for k, v in obj.items():
            out |= _keys(v, f"{prefix}/{k}")
        return out
    return {prefix}


def _placeholders(obj, prefix=""):
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            out.update(_placeholders(v, f"{prefix}/{k}"))
        return out
    return {prefix: sorted(re.findall(r"\{\w+\}", obj))}


def test_lv_matches_en() -> None:
    en = json.loads((COMP / "translations" / "en.json").read_text(encoding="utf-8"))
    lv = json.loads((COMP / "translations" / "lv.json").read_text(encoding="utf-8"))
    assert _keys(lv) == _keys(en)
    assert _placeholders(lv) == _placeholders(en)
    assert lv["entity"]["sensor"]["z1_comfort_temp"]["name"] == "Z1 dienas temperatūra"
    assert lv["device"]["heat_pump"]["name"] == "Nimbus siltumsūknis"


def test_card_version_matches_manifest() -> None:
    manifest = json.loads((COMP / "manifest.json").read_text())
    card = (COMP / "www" / frontend.CARD_FILE).read_text(encoding="utf-8")
    assert f"const CARD_VERSION = '{manifest['version']}';" in card


class _Urls(set):
    pass


class _Http:
    def __init__(self) -> None:
        self.paths = []

    async def async_register_static_paths(self, configs) -> None:
        self.paths.extend(configs)


async def test_card_registered_once(hass: HomeAssistant) -> None:
    hass.http = _Http()
    hass.data[DATA_EXTRA_MODULE_URL] = _Urls()
    await frontend.async_register_card(hass, "0.5.0")
    await frontend.async_register_card(hass, "0.5.0")
    assert hass.data[DATA_EXTRA_MODULE_URL] == {"/nimbus_flex_static/nimbus-flex-schedule-card.js?v=0.5.0"}
    assert len(hass.http.paths) == 1
    assert Path(hass.http.paths[0].path, frontend.CARD_FILE).is_file()


async def test_card_skipped_without_frontend(hass: HomeAssistant) -> None:
    hass.http = _Http()
    await frontend.async_register_card(hass, "0.5.0")
    assert hass.http.paths == []
