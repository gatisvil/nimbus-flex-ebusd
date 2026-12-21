"""Catalogue consistency."""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys

from custom_components.nimbus_flex.catalog import ITEMS

COMP = Path(__file__).resolve().parent.parent / "custom_components" / "nimbus_flex"
SLUG = re.compile(r"^[a-z0-9_-]+$")


def test_keys_unique_and_slugs() -> None:
    keys = [i.key for i in ITEMS]
    assert len(keys) == len(set(keys))
    for item in ITEMS:
        assert SLUG.match(item.key), item.key
        for opt in item.options or []:
            assert SLUG.match(opt), (item.key, opt)
        assert item.platform in ("sensor", "binary_sensor")
        if item.device_class == "enum":
            assert item.options, item.key


def test_strings_in_sync(tmp_path) -> None:
    before = (COMP / "strings.json").read_text(encoding="utf-8")
    lv_before = (COMP / "translations" / "lv.json").read_text(encoding="utf-8")
    subprocess.run([sys.executable, str(COMP.parent.parent / "tools" / "gen_strings.py")], check=True)
    after = (COMP / "strings.json").read_text(encoding="utf-8")
    assert before == after, "run tools/gen_strings.py"
    assert lv_before == (COMP / "translations" / "lv.json").read_text(encoding="utf-8"), "run tools/gen_strings.py"
    assert json.loads(after) == json.loads((COMP / "translations" / "en.json").read_text(encoding="utf-8"))
