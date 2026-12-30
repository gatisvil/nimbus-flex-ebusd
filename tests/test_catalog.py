"""Catalogue consistency."""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys

from custom_components.nimbus_flex.catalog import CONTROLS, ITEMS

ROOT = Path(__file__).resolve().parent.parent
COMP = ROOT / "custom_components" / "nimbus_flex"
REGISTER_ID = re.compile(r"^[0-9a-f]{4}$")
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


def test_decoder_catalogue_publishes_what_the_integration_reads() -> None:
    """Every register the integration reads from the decoder must have "ha": true there."""
    decoder = json.loads((ROOT / "decoder" / "catalog.json").read_text(encoding="utf-8"))
    sources = [s for i in ITEMS for s in i.sources]
    sources += [s for c in CONTROLS if c.state is not None for s in c.state.sources]
    # 2071 (holiday) is a frame of its own that bn.py always publishes, not a catalogue register
    missing = sorted({sub for kind, sub, _f in sources if kind == "b" and REGISTER_ID.match(sub)
                      and sub != "2071" and not decoder.get(sub, {}).get("ha")})
    assert not missing, missing
