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
import subprocess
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
    tracked = subprocess.run(["git", "ls-files", "site"], cwd=ROOT, capture_output=True, text=True,
                             check=True).stdout.split()
    assert not [f for f in tracked if f.endswith(".json")]  # site/ commits no data of its own
    doc = json.loads(FIXTURES[0].read_text(encoding="utf-8"))
    assert doc["settled"] and doc["record"]["overall"]["picks"] == len(doc["settled"])


def test_config_holds_every_swappable_setting() -> None:
    cfg = (SITE / "config.js").read_text(encoding="utf-8")
    for key in ("DISCORD_URL", "SITE_URL", "AFFILIATE_TEXT", "DATA_URL"):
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
    assert html.count("Built and run by an AI agent team. Every pick approved by human desk review before dispatch.") >= 2
    assert "no parlays" not in html.lower()                  # parlays can be on the record now


def test_site_reads_only_schema_fields() -> None:
    js = (SITE / "app.js").read_text(encoding="utf-8")
    used = set(re.findall(r"\bp\.([a-z_]+)", js))
    schema = load_schema(pe.SCHEMA_PATH)["definitions"]
    allowed = set(schema["free_play"]["properties"]) | set(schema["settled_pick"]["properties"])
    assert used <= allowed, used - allowed
    assert "innerHTML" in js and "esc(" in js                # every data string is escaped


def test_site_reads_the_data_the_desk_mirrors_into_it() -> None:
    cfg = (SITE / "config.js").read_text(encoding="utf-8")
    assert re.search(r'^\s*DATA_URL: "data/data\.json",', cfg, re.M)
    assert pe.SITE_DATA_DIR == SITE / "data" and pe.EXPORT_NAME == "data.json"
    headers = (SITE / "_headers").read_text(encoding="utf-8")
    rule = re.search(r"^/data/\*\n((?:[ \t]+.*\n?)+)", headers, re.M)
    assert rule and re.search(r"Cache-Control:\s*no-cache", rule.group(1)), headers  # never cached
    assert "site/data/" in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()


def test_the_overview_video_plays_inline_with_sound() -> None:
    html = (SITE / "index.html").read_text(encoding="utf-8")
    tag = re.search(r"<video[^>]*>", html).group(0)
    assert 'src="./media/evra-overview.mp4"' in tag and "controls" in tag and "playsinline" in tag
    assert "muted" not in tag
    js = (SITE / "app.js").read_text(encoding="utf-8")
    click = js[js.index("function setupShowcase"):js.index("// ------", js.index("function setupShowcase"))]
    assert "video.muted = false" in click and "video.volume = 1" in click and "video.play()" in click
    for asset in ("media/evra-overview.mp4", "media/evra-overview-poster.jpg"):
        assert (SITE / asset).is_file(), asset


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


# ==========================================================================
# The Evra Brand System: tokens and classes map cleanly
# ==========================================================================
BRAND_TOKENS = {
    "--bg-canvas": "#F6F7F9", "--bg-card": "#FFFFFF", "--text-primary": "#09090B",
    "--text-secondary": "#525866", "--brand-accent": "#2E44FF", "--border-subtle": "#E2E5EC",
    "--fill-interactive": "#EFF1F5", "--brand-badge-premium": "#181B20",
    "--win-text": "#0F7A4D", "--win-bg": "#ECFDF3", "--loss-text": "#C81E2B", "--loss-bg": "#FEF2F2",
}
CSS = (SITE / "styles.css").read_text(encoding="utf-8")
HTML = (SITE / "index.html").read_text(encoding="utf-8")
JS = (SITE / "app.js").read_text(encoding="utf-8")


def _root_tokens() -> dict[str, str]:
    root = re.search(r":root\s*\{(.*?)\n\}", CSS, re.S).group(1)
    return {k: v.strip() for k, v in re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", root)}


def test_brand_tokens_have_the_exact_brand_values() -> None:
    tokens = _root_tokens()
    for name, value in BRAND_TOKENS.items():
        assert tokens.get(name, "").upper() == value, (name, tokens.get(name))


def test_every_custom_property_is_defined_and_used() -> None:
    defined = set(_root_tokens())
    used = set(re.findall(r"var\((--[\w-]+)", CSS))
    assert used <= defined, f"undefined: {used - defined}"
    assert defined <= used, f"defined but never used: {defined - used}"


def test_page_ground_cards_and_signal_use_the_brand_tokens() -> None:
    body = re.search(r"\nbody \{(.*?)\}", CSS, re.S).group(1)
    assert "background: var(--bg-canvas)" in body and "color: var(--text-primary)" in body
    for sel in (".card {", ".totals {", ".tier {", ".ledger-wrap {", ".timecard-wrap {"):
        rule = CSS[CSS.index(sel):CSS.index("}", CSS.index(sel))]
        assert "var(--bg-card)" in rule and "var(--border-subtle)" in rule, sel
        radius = re.search(r"border-radius: var\(--radius-card\)", rule)
        assert radius, sel
    assert re.search(r"--radius-card:\s*([4-8])px", CSS)
    buttons = CSS[CSS.index(".plate-join, .btn-join, .tab {"):]
    assert "background: var(--brand-accent)" in buttons.split("}")[0]
    assert '.filter button[aria-pressed="true"] { background: var(--brand-accent); color: #FFFFFF; }' in CSS
    pill = CSS[CSS.index(".filter button {"):]
    assert "background: var(--fill-interactive); color: var(--text-secondary)" in pill.split("}")[0]


def test_results_zebra_and_punch_states_use_their_tokens() -> None:
    assert ".r-win .stamp { color: var(--win-text); background: var(--win-bg); border-color: var(--win-text); }" in CSS
    assert ".r-loss .stamp { color: var(--loss-text); background: var(--loss-bg); border-color: var(--loss-text); }" in CSS
    assert ".ledger tbody tr:nth-child(even) { background: var(--fill-interactive); }" in CSS
    proof = CSS[CSS.index(".proof {"):].split("}")[0]
    assert "color: var(--brand-accent)" in proof
    bf = CSS[CSS.index(".bf {"):].split("}")[0]
    assert "var(--border-subtle)" in bf and "color: var(--text-secondary)" in bf
    assert "LINK_ICON" in JS and "<svg" in JS                 # a drawn link indicator, not a glyph


def test_no_punch_clock_styling_is_left() -> None:
    old = ("#2F5D4F", "#23473C", "#1B3A31", "#285143", "#E8DCB5", "#EBC4B9", "#4B3C8F", "#A62D25",
           "Martian Mono", "Extra Condensed", "--lift", "--wall", "--steel", "--card-rule")
    for text in (CSS, HTML, JS, (SITE / "brand" / "evra-favicon.svg").read_text(encoding="utf-8")):
        assert not [o for o in old if o.lower() in text.lower()]
    assert not re.search(r"box-shadow:[^;]*(inset|0 14px)", CSS)          # no heavy card-stock lift
    assert not re.search(r"text-shadow|glow", CSS, re.I)


def test_every_css_class_is_used_by_the_page() -> None:
    markup = HTML + JS
    dynamic = {"r-win": "r-${", "r-loss": "r-${", "chip-free": "chip-${", "chip-premium": "chip-${"}
    classes = set(re.findall(r"\.([a-z][a-z0-9-]*)(?=[\s.,:{\[>)])", re.sub(r"/\*.*?\*/", "", CSS, flags=re.S)))
    classes -= {"woff2", "js"}
    unused = sorted(c for c in classes
                    if not re.search(rf"(?<![\w-]){re.escape(c)}(?![\w-])", markup)
                    and not (c in dynamic and dynamic[c] in JS))
    assert not unused, unused


def test_fonts_referenced_by_the_css_exist_and_none_are_orphaned() -> None:
    referenced = set(re.findall(r'url\("fonts/([^"]+)"\)', CSS))
    on_disk = {f.name for f in (SITE / "fonts").glob("*.woff2")}
    assert referenced == on_disk
    for href in re.findall(r'rel="preload" href="fonts/([^"]+)"', HTML):
        assert href in on_disk
    assert '<meta name="theme-color" content="#F6F7F9">' in HTML
