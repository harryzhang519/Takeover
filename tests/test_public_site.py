"""The static public site (site/) and its preview fixtures.

The site has no build step, so these checks are structural:
- the preview data under tests/fixtures/public_site/ is a real ledger export, never synthetic, and matches the schema;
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


def test_preview_data_is_only_the_real_ledger_export() -> None:
    assert [p.name for p in FIXTURES] == ["ledger.json"]  # no synthetic or randomized preview data
    assert not list(SITE.rglob("*.json"))                  # site/ ships no data of its own
    doc = json.loads(FIXTURES[0].read_text(encoding="utf-8"))
    assert doc["settled"] and doc["record"]["overall"]["picks"] == len(doc["settled"])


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
    assert "no parlays" not in html.lower()                  # parlays can be on the record now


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


# Closing line value was removed from everything the public (and the desk) sees.
CLV_WORDS = re.compile(r"\bclv\b|clv_|closing[ _-]?(line|odds)|beat(s|ing)? the close", re.I)


def test_no_clv_on_the_public_site_or_in_its_data() -> None:
    for path in [*SITE.rglob("*.html"), *SITE.rglob("*.js"), *SITE.rglob("*.css"), *FIXTURES,
                 pe.SCHEMA_PATH]:
        hits = CLV_WORDS.findall(path.read_text(encoding="utf-8"))
        assert not hits, (path.name, hits)


def test_no_clv_fields_in_a_built_export(tmp_path) -> None:
    from datetime import timedelta
    from src.core import database as db
    from src.core.ledger import Ledger
    from src.web import desk

    conn = db.connect(tmp_path / "takeover.db")
    try:
        now = db.utcnow()
        Ledger(conn, db.ORIGIN_LIVE).record_position({
            "pick_id": "PK-c1c000000001", "commence_time": db.iso(now + timedelta(hours=2)),
            "sport": "basketball_nba", "event_id": "ev-1", "event_name": "A @ B",
            "market_type": "spreads", "selection": "B", "line_point": -3.5,
            "bookmaker": "DraftKings", "offered_american": 105, "fair_prob": 0.55,
            "ev_percent": 12.75, "kelly_units": 1.0, "hitl_status": "PENDING_CAPTAIN_HZ",
            "origin": db.ORIGIN_LIVE})
        desk.approve(conn, "PK-c1c000000001", now)
        # an old row with a closing price and CLV stored: none of it may reach the export
        db.update_pick(conn, "PK-c1c000000001", clv_percent=2.5, closing_american=-110,
                       closing_fair_prob=0.52)
        Ledger(conn, db.ORIGIN_LIVE).settle_position("PK-c1c000000001", "WIN",
                                                     now + timedelta(hours=4))
        doc = pe.build_public_export(conn, now + timedelta(hours=5))
    finally:
        conn.close()
    assert doc["settled"] and doc["schema_version"] == 5
    assert not CLV_WORDS.findall(json.dumps(doc))
    assert not {k for k in _keys(doc) if "clv" in k or "closing" in k}


def test_no_clv_on_the_desk_page() -> None:
    static = ROOT / "static"
    for path in [*static.glob("*.html"), *static.glob("*.js")]:
        assert not CLV_WORDS.findall(path.read_text(encoding="utf-8")), path.name
