"""The Evra rebrand: names, logo and favicon, one brand system on the site and the desk,
human-in-the-loop copy, WCAG contrast, and legacy sign-offs that keep working untouched."""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core import database as db  # noqa: E402
from src.core.engine import HITL_PENDING  # noqa: E402
from src.core.ledger import Ledger  # noqa: E402
from src.core.orchestrator import (LEGACY_OPERATORS, OPERATOR, desk_review_gate,  # noqa: E402
                                   display_actor, is_desk_signoff, signoff_hash)
from src.web import desk  # noqa: E402
from src.web import public_export as pe  # noqa: E402
from templates.discord_templates import HONEST_TAGLINE  # noqa: E402

SITE, STATIC = ROOT / "site", ROOT / "static"
LEGACY = next(iter(LEGACY_OPERATORS))           # the former reviewer name, read from its one home
OLD_BRAND = "Breeze" + " Bets"
NOW = datetime(2026, 11, 14, 12, 0).astimezone()


# ==========================================================================
# Names
# ==========================================================================
def _texts(*globs: str):
    for g in globs:
        for path in ROOT.glob(g):
            if path.is_file() and "__pycache__" not in path.parts:
                yield path, path.read_text(encoding="utf-8")


USER_FACING = ("site/*.html", "site/*.js", "site/*.css", "site/brand/*.svg",
               "static/*.html", "static/*.js", "static/*.css", "static/brand/*.svg",
               "templates/*.py", "docs/*.md", "README.md", "PRODUCT.md", "DESIGN.md")


def test_no_former_reviewer_name_anywhere_but_its_legacy_alias() -> None:
    needle = LEGACY.lower()
    hits = [p.relative_to(ROOT).as_posix() for p, t in _texts(*USER_FACING, "src/**/*.py", "tests/*.py",
                                                        "tests/fixtures/**/*.json", "schemas/*.json",
                                                        "web_server.py", "run_pipeline.py")
            if needle in t.lower()]
    assert hits == ["src/core/orchestrator.py"], hits
    orch = (ROOT / "src/core/orchestrator.py").read_text(encoding="utf-8").lower()
    assert orch.count(needle) == 1                       # only LEGACY_OPERATORS itself


def test_no_former_brand_name_in_user_facing_ui_and_templates() -> None:
    hits = [p.relative_to(ROOT).as_posix() for p, t in _texts(*USER_FACING, "schemas/*.json")
            if OLD_BRAND.lower() in t.lower().replace("breeze bets 9am desk run", "")]
    assert not hits, hits                                # the Windows task keeps its registered name


def test_both_interfaces_are_named_evra() -> None:
    site, static = (SITE / "index.html").read_text("utf-8"), (STATIC / "index.html").read_text("utf-8")
    assert re.search(r"<title>Evra[^<]*</title>", site) and "<title>Evra Desk</title>" in static
    assert "evra.ai" in site and 'SITE_URL: "https://evra.ai"' in (SITE / "config.js").read_text("utf-8")
    assert pe.BRAND == "Evra" and OPERATOR == "Desk Review"
    assert "human desk review" in HONEST_TAGLINE and LEGACY not in HONEST_TAGLINE


def test_public_site_drops_the_punch_clock_and_rack_copy() -> None:
    html = (SITE / "index.html").read_text("utf-8")
    words = re.sub(r"<[^>]+>", " ", html) + " " + " ".join(re.findall(r'content="([^"]*)"', html))
    assert not re.search(r"\b(rack|punch(ed)?|punch-?clock)\b", words, re.I)
    for phrase in ("Verified Ledger", "Dispatched", "Pre-game timestamp", "Live in Discord"):
        assert phrase in html, phrase
    js = (SITE / "app.js").read_text("utf-8")
    visible = " ".join(re.findall(r"`[^`]*`|\"[^\"]*\"", js))
    assert not re.search(r"\bon the rack\b|\bpunched in\b|The rack\b", visible, re.I)


def test_human_in_the_loop_copy_on_the_site_and_the_desk() -> None:
    site, static = (SITE / "index.html").read_text("utf-8"), (STATIC / "index.html").read_text("utf-8")
    for text in (site, static):
        assert re.search(r"model-generated pick", text)
        assert "hallucination" in text and "black-box error" in text
        assert re.search(r"approv\w* before (it is )?dispatch|dispatched without human approval", text)
    for step in ("Odds Scan", "Edge &amp; Sizing", "Dispatch", "Verified Ledger"):
        assert step in site and step in static, step


# ==========================================================================
# Logo and favicon
# ==========================================================================
BRAND_FILES = ("evra-lockup.svg", "evra-mark.svg", "evra-favicon.svg")


def test_logo_assets_ship_with_both_interfaces_and_match() -> None:
    for name in BRAND_FILES:
        a, b = SITE / "brand" / name, STATIC / "brand" / name
        assert a.is_file() and b.is_file(), name
        assert a.read_bytes() == b.read_bytes(), f"{name} differs between site/ and static/"
    lockup = (SITE / "brand/evra-lockup.svg").read_text("utf-8")
    assert 'viewBox="0 0 256 100"' in lockup and "<text" not in lockup   # outlined: no font needed
    assert lockup.count("#2E44FF") == 2 and "#09090B" in lockup
    fav = (SITE / "brand/evra-favicon.svg").read_text("utf-8")
    left, top, w, h = (float(x) for x in re.search(r'viewBox="([^"]+)"', fav).group(1).split())
    assert w == h                                                       # square tab icon
    assert "prefers-color-scheme:dark" in fav                          # bars stay visible on dark tabs


def test_header_lockup_and_favicon_are_wired_on_both_pages() -> None:
    site, static = (SITE / "index.html").read_text("utf-8"), (STATIC / "index.html").read_text("utf-8")
    assert '<link rel="icon" href="brand/evra-favicon.svg" type="image/svg+xml">' in site
    assert '<link rel="icon" href="/static/brand/evra-favicon.svg" type="image/svg+xml">' in static
    for html, src in ((site, "brand/evra-lockup.svg"), (static, "/static/brand/evra-lockup.svg")):
        img = re.search(rf'<img [^>]*src="{re.escape(src)}"[^>]*>', html).group(0)
        assert 'alt="Evra"' in img and 'width="256"' in img and 'height="100"' in img
    assert not (SITE / "favicon.svg").exists()
    for css, cls in (((SITE / "styles.css").read_text("utf-8"), ".plate-logo"),
                     ((STATIC / "styles.css").read_text("utf-8"), ".brand-logo")):
        rule = css[css.index(cls + " {"):].split("}")[0]
        assert "width: auto" in rule and "aspect-ratio: 256 / 100" in rule   # never stretched


# ==========================================================================
# One brand system: the desk uses the site's tokens
# ==========================================================================
BRAND_TOKENS = {
    "--bg-canvas": "#F6F7F9", "--bg-card": "#FFFFFF", "--text-primary": "#09090B",
    "--text-secondary": "#525866", "--brand-accent": "#2E44FF", "--border-subtle": "#E2E5EC",
    "--fill-interactive": "#EFF1F5", "--brand-badge-premium": "#181B20",
    "--win-text": "#0F7A4D", "--win-bg": "#ECFDF3", "--loss-text": "#C81E2B", "--loss-bg": "#FEF2F2",
}


def _tokens(css: str) -> dict[str, str]:
    root = re.search(r":root\s*\{(.*?)\n\}", css, re.S).group(1)
    return {k: v.strip() for k, v in re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", root)}


@pytest.mark.parametrize("folder", [SITE, STATIC], ids=["site", "static"])
def test_both_stylesheets_load_the_evra_tokens(folder: Path) -> None:
    css = (folder / "styles.css").read_text("utf-8")
    tokens = _tokens(css)
    for name, value in BRAND_TOKENS.items():
        assert tokens.get(name, "").upper() == value, (folder.name, name, tokens.get(name))
    assert re.search(r"--radius-card:\s*8px", css)
    assert 'font-family: "Sofia Sans"' in css and 'url("fonts/sofia-sans-latin.woff2")' in css
    assert (folder / "fonts/sofia-sans-latin.woff2").is_file()
    body = re.search(r"\nbody \{(.*?)\}", css, re.S).group(1)
    assert "background: var(--bg-canvas)" in body and "color: var(--text-primary)" in body
    used, defined = set(re.findall(r"var\((--[\w-]+)", css)), set(tokens)
    assert used <= defined, used - defined
    assert defined <= used, defined - used
    assert "tabular-nums" in css


def test_desk_left_the_dark_terminal_theme() -> None:
    css = (STATIC / "styles.css").read_text("utf-8")
    html = (STATIC / "index.html").read_text("utf-8")
    for old in ("#070B0E", "#0F171E", "#131D26", "#28E070", "#16A34A", "#B9A6FF", "Barlow", "JetBrains",
                "Inter\"", "color-scheme: dark", "--accent-mint", "--border-neon"):
        assert old.lower() not in css.lower(), old
    assert "fonts.googleapis.com" not in html                          # fonts ship with the desk
    assert not re.search(r"text-shadow|glow|box-shadow:\s*0 \d+px \d{2,}px", css, re.I)   # flat
    assert not re.search(r"text-transform:\s*uppercase", css)          # sentence case


def test_desk_cards_buttons_and_results_use_their_tokens() -> None:
    css = (STATIC / "styles.css").read_text("utf-8")
    rule = lambda sel: css[css.index(sel + " {"):].split("}")[0]   # noqa: E731
    for sel in (".board", ".sport", ".hist", ".curve", ".manual", ".post", ".declined", ".empty"):
        r = rule(sel)
        assert "var(--bg-card)" in r and "var(--border-subtle)" in r and "var(--radius-card)" in r, sel
    signal = css[css.index(".btn-go, .btn-approve, .btn-save {"):].split("}")[0]
    assert "background: var(--brand-accent)" in signal and "color: #FFFFFF" in signal
    assert "background: var(--brand-badge-premium)" in rule(".btn-premium")
    assert ".b-win { color: var(--win-text); background: var(--win-bg); border-color: var(--win-text); }" in css
    assert ".b-loss, .b-declined { color: var(--loss-text); background: var(--loss-bg); border-color: var(--loss-text); }" in css
    assert ".row:hover { background: var(--fill-interactive); }" in css
    assert '.mode-btn[aria-pressed="true"] { background: var(--brand-accent); color: #FFFFFF; }' in css
    assert ".tier-premium { background: var(--brand-badge-premium); color: #FFFFFF;" in css


def test_every_desk_class_is_used_by_the_desk() -> None:
    css = re.sub(r"/\*.*?\*/", "", (STATIC / "styles.css").read_text("utf-8"), flags=re.S)
    markup = (STATIC / "index.html").read_text("utf-8") + (STATIC / "app.js").read_text("utf-8")
    classes = set(re.findall(r"\.([a-z][a-z0-9-]*)(?=[\s.,:{\[>)])", css)) - {"woff2"}
    dynamic = {"g-win", "g-loss", "g-push", "g-void"}                  # g-${key}
    unused = {c for c in classes - dynamic if not re.search(rf"[\"' ]{re.escape(c)}[\"' ]", markup)
              and f'"{c}"' not in markup and f" {c}`" not in markup and f"{c}\"" not in markup}
    assert not unused, unused


# ==========================================================================
# WCAG 2.x contrast, 4.5:1 for every text pairing the two stylesheets use
# ==========================================================================
def _lum(hex_: str) -> float:
    rgb = [int(hex_[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(fg: str, bg: str) -> float:
    a, b = sorted((_lum(fg), _lum(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


T = BRAND_TOKENS
TEXT_PAIRS = [
    ("primary on canvas", T["--text-primary"], T["--bg-canvas"]),
    ("primary on card", T["--text-primary"], T["--bg-card"]),
    ("primary on mist", T["--text-primary"], T["--fill-interactive"]),
    ("primary on mist hover", T["--text-primary"], "#E4E7EE"),
    ("slate on card", T["--text-secondary"], T["--bg-card"]),
    ("slate on canvas", T["--text-secondary"], T["--bg-canvas"]),
    ("slate on mist", T["--text-secondary"], T["--fill-interactive"]),
    ("approve button", "#FFFFFF", T["--brand-accent"]),
    ("approve button hover", "#FFFFFF", "#1F33E0"),
    ("ultramarine link on card", T["--brand-accent"], T["--bg-card"]),
    ("ultramarine eyebrow on canvas", T["--brand-accent"], T["--bg-canvas"]),
    ("ultramarine on mist", T["--brand-accent"], T["--fill-interactive"]),
    ("graphite badge", "#FFFFFF", T["--brand-badge-premium"]),
    ("win badge", T["--win-text"], T["--win-bg"]),
    ("loss badge", T["--loss-text"], T["--loss-bg"]),
    ("win net on card", T["--win-text"], T["--bg-card"]),
    ("loss net on card", T["--loss-text"], T["--bg-card"]),
    ("win net on mist row", T["--win-text"], T["--fill-interactive"]),
    ("loss net on mist row", T["--loss-text"], T["--fill-interactive"]),
    ("decline button", T["--loss-text"], T["--bg-card"]),
    ("error toast", "#FFFFFF", T["--loss-text"]),
]


@pytest.mark.parametrize("name, fg, bg", TEXT_PAIRS, ids=[p[0] for p in TEXT_PAIRS])
def test_text_contrast_meets_wcag_aa(name: str, fg: str, bg: str) -> None:
    assert contrast(fg, bg) >= 4.5, f"{name}: {contrast(fg, bg):.2f}:1"


def test_contrast_helper_matches_known_values() -> None:
    assert contrast("#000000", "#FFFFFF") == pytest.approx(21.0)
    assert contrast("#777777", "#FFFFFF") == pytest.approx(4.48, abs=0.01)


# ==========================================================================
# Desk Review: new sign-offs, and legacy rows that stay valid untouched
# ==========================================================================
@pytest.fixture
def conn(tmp_path):
    c = db.connect(tmp_path / "takeover.db")
    yield c
    c.close()


def _pick(pick_id: str, **kw) -> dict:
    p = {"pick_id": pick_id, "commence_time": db.iso(NOW + timedelta(hours=3)),
         "sport": "basketball_nba", "event_id": f"ev-{pick_id}",
         "event_name": "Boston Celtics @ Milwaukee Bucks", "market_type": "spreads",
         "selection": "Boston Celtics", "line_point": -3.5, "bookmaker": "DraftKings",
         "offered_american": 105, "fair_prob": 0.55, "ev_percent": 12.75, "kelly_units": 1.0,
         "hitl_status": HITL_PENDING, "hitl_reason": "", "origin": db.ORIGIN_LIVE}
    p.update(kw)
    return p


def test_approval_is_recorded_as_desk_review(conn) -> None:
    Ledger(conn, db.ORIGIN_LIVE).record_position(_pick("PK-e00000000001"))
    v = desk.approve(conn, "PK-e00000000001", NOW)
    row = db.get_pick(conn, "PK-e00000000001")
    assert row["signoff_by"] == "Desk Review" and "Approved by Desk Review" in row["hitl_reason"]
    assert v["signed"] and desk_review_gate(row)


def test_units_audit_line_reads_desk_review(conn) -> None:
    Ledger(conn, db.ORIGIN_LIVE).record_position(_pick("PK-e00000000002"))
    desk.approve(conn, "PK-e00000000002", NOW)
    desk.change_units(conn, "PK-e00000000002", 2.0, NOW)
    assert "Units 1.00u -> 2.00u by Desk Review" in db.get_pick(conn, "PK-e00000000002")["hitl_reason"]


def test_legacy_signoff_rows_stay_public_and_dispatchable_without_a_rewrite(conn) -> None:
    led = Ledger(conn, db.ORIGIN_LIVE)
    led.record_position(_pick("PK-e00000000003"))
    desk.approve(conn, "PK-e00000000003", NOW)
    # a row exactly as the ledger stored it before the rename
    db.update_pick(conn, "PK-e00000000003", signoff_by=LEGACY,
                   hitl_reason=f"Approved by {LEGACY} 2026-11-14T17:00:00Z; Units 1.00u -> 1.00u by {LEGACY} x")
    row = db.get_pick(conn, "PK-e00000000003")
    assert row["signoff_by"] == LEGACY                                   # stored value untouched
    assert is_desk_signoff(row["signoff_by"]) and desk_review_gate(row)
    assert pe.is_public(row)
    led.settle_position("PK-e00000000003", "WIN", NOW + timedelta(hours=6))
    doc = pe.build_public_export(conn, NOW + timedelta(hours=7))
    assert [p["id"] for p in doc["settled"]] == ["PK-e00000000003"]
    assert doc["schema_version"] == 5 and doc["brand"]["operator"] == "Desk Review"
    assert LEGACY not in json.dumps(doc)
    view = desk.pick_view(db.get_pick(conn, "PK-e00000000003"), NOW)
    assert LEGACY not in json.dumps(view) and "Approved by Desk Review" in view["hitl_reason"]


def test_display_actor_only_relabels_names() -> None:
    assert display_actor(f"Declined by {LEGACY} 2026") == "Declined by Desk Review 2026"
    assert display_actor(None) == "" and display_actor("Approved by Desk Review") == "Approved by Desk Review"
    assert not is_desk_signoff("someone else") and not is_desk_signoff(None)


def test_units_settlement_and_export_sync_end_to_end(conn, tmp_path) -> None:
    led = Ledger(conn, db.ORIGIN_LIVE)
    led.record_position(_pick("PK-e00000000004", offered_american=150))
    desk.approve(conn, "PK-e00000000004", NOW)
    desk.change_units(conn, "PK-e00000000004", 1.5, NOW)                 # before posting
    led.settle_position("PK-e00000000004", "WIN", NOW + timedelta(hours=6))
    assert db.get_pick(conn, "PK-e00000000004")["net_units"] == pytest.approx(2.25)
    cash = led.cash()
    desk.change_units(conn, "PK-e00000000004", 2.0, NOW + timedelta(days=1))   # after grading
    row = db.get_pick(conn, "PK-e00000000004")
    assert row["result"] == "WIN" and row["net_units"] == pytest.approx(3.0)
    assert led.cash() == pytest.approx(cash + 0.75)                     # bankroll journal synced
    assert led.journal("PK-e00000000004")[-1]["kind"] == "SETTLED_STAKE_RESIZED"
    path = pe.write_public_export(conn, tmp_path / "public", NOW + timedelta(days=1))
    doc = json.loads(path.read_text("utf-8"))
    (p,) = doc["settled"]
    assert p["units"] == 2.0 and p["net_units"] == 3.0 and doc["record"]["overall"]["net_units"] == 3.0
    assert doc["schema_version"] == 5 and doc["brand"]["name"] == "Evra"
    assert row["signoff_hash"] == signoff_hash(row)
