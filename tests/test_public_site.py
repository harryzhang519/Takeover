"""The static public site (site/) and its preview fixtures.

The site has no build step, so these checks are structural:
- every fixture under tests/fixtures/public_site/ matches the public schema;
- the site reads only what the schema promises and keeps its settings in config.js;
- the footer carries the confirmed legal and helpline copy.
Run: python -m pytest tests/test_public_site.py -v
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.core.schema_validator import load_schema, validate  # noqa: E402
from src.web import public_export as pe  # noqa: E402
from tests.test_public_export import PRIVATE_FIELDS, _keys  # noqa: E402

SITE = ROOT / "site"
FIXTURES = sorted((ROOT / "tests" / "fixtures" / "public_site").glob("*.json"))


@pytest.mark.parametrize("path", FIXTURES, ids=lambda p: p.name)
def test_fixtures_match_the_public_schema(path: Path) -> None:
    doc = json.loads(path.read_text(encoding="utf-8"))
    errors, _ = validate(doc, load_schema(pe.SCHEMA_PATH))
    assert errors == []
    assert not _keys(doc) & PRIVATE_FIELDS


def test_fixture_set_covers_every_state() -> None:
    docs = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in FIXTURES}
    assert {"empty", "early", "full", "sample"} <= set(docs)
    assert docs["empty"]["free_card"]["plays"] == [] and docs["empty"]["settled"] == []
    full = docs["full"]
    assert len(full["free_card"]["plays"]) >= 3 and len(full["settled"]) > 25
    results = {p["result"] for p in full["settled"]}
    assert results == {"WIN", "LOSS", "PUSH", "VOID"}
    assert {p["tier"] for p in full["settled"]} == {"free", "premium"}
    assert any(p["clv_percent"] is None for p in full["settled"])
    assert any(p["writeup"] is None for p in full["free_card"]["plays"])


def test_config_holds_every_swappable_setting() -> None:
    cfg = (SITE / "config.js").read_text(encoding="utf-8")
    for key in ("DISCORD_URL", "VIDEO_LANDSCAPE", "VIDEO_PORTRAIT", "VIDEO_POSTER", "SITE_URL",
                "AFFILIATE_TEXT", "DATA_URL"):
        assert re.search(rf"^\s*{key}:", cfg, re.M), key
    html = (SITE / "index.html").read_text(encoding="utf-8")
    assert html.index('src="config.js"') < html.index('src="app.js"')
    assert "discord.gg" not in html                       # the link comes from config.js only


def test_footer_carries_the_confirmed_legal_copy() -> None:
    html = (SITE / "index.html").read_text(encoding="utf-8")
    assert ("Must be of legal gambling age in your jurisdiction (19+ in Ontario and most of "
            "Canada, 21+ in the US, 18+ where permitted).") in html
    for line in ("1-800-GAMBLER", "ConnexOntario", "1-866-531-2600", "GamCare",
                 "0808 8020 133", "gamblingtherapy.org", "Not financial advice"):
        assert line in html, line
    assert html.count("Built and run by an AI agent team. Every pick signed off by Captain HZ.") >= 2
    assert "parlay" in html.lower()


def test_site_reads_only_schema_fields() -> None:
    js = (SITE / "app.js").read_text(encoding="utf-8")
    used = set(re.findall(r"\bp\.([a-z_]+)", js))
    schema = load_schema(pe.SCHEMA_PATH)["definitions"]
    allowed = set(schema["free_play"]["properties"]) | set(schema["settled_pick"]["properties"])
    assert used <= allowed, used - allowed
    assert "innerHTML" in js and "esc(" in js                # every data string is escaped


def test_site_only_takes_a_data_override_on_localhost() -> None:
    js = (SITE / "app.js").read_text(encoding="utf-8")
    fn = js[js.index("function dataUrl"):js.index("function wireConfig")]
    assert '"localhost"' in fn and 'includes("//")' in fn
