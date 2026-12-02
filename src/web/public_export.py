"""The public export: ``public_export/data.json``, the only Evra data meant for the public.

What gets in (LIVE ledger only, never MOCK or seeded data), pipeline picks and
the desk's own manual plays and parlays alike (``source``, ``bet_type``):

    free_card  today's signed-off FREE plays, the same picks as the free Discord card
    record     settled stats (picks, units, W-L-V, ROI, win rate) overall, free and premium
    settled    every settled signed-off pick, free and premium, newest first

What never gets in: pending picks, declined or rejected picks, open (unsettled)
premium plays, and model internals (fair / model probabilities, EV, Kelly,
reasons, hashes, dispatch data, write-up sources).

Hard filter: a pick is public only when Desk Review signed it off *before* its
game started (``signoff_at < commence_time``). The desk refuses sign-offs after
game time; this filter also keeps out any older row that predates that rule.

The one exception is a backfilled manual play (logged after its start) that
Desk Review opted in (``publish_backfill``). It goes into the settled record
only, never today's free card, with ``"backfilled": true`` so the site labels
it BACKFILLED instead of showing a punch time. Backfills left unchecked stay
on the desk. A backfill's ``posted_at`` is the pre-game time Desk Review entered
for the original Discord post (always before ``starts_at``), with ``proof_url``
linking that message when one was given, or null when no time was entered: its
real logging time is after the game and is never published as a punch time.

Every pick is rebuilt field by field from a whitelist, and the whole document is
validated against ``schemas/public_export_schema.json`` (every object closed,
today's plays restricted to the free tier) before it is written. A document that
fails validation is never written. Writes are atomic (temp file + rename), so a
static host never serves half a file.
"""

from __future__ import annotations

import json
import logging
import os
import re
import sqlite3
import tempfile
import threading
from datetime import datetime
from pathlib import Path
from typing import Any

from src.core import database as db
from src.core.engine import HITL_APPROVED
from src.core.orchestrator import OPERATOR, is_desk_signoff
from src.core.prop_model import is_prop_market
from src.core.schema_validator import load_schema, validate
from src.core.tiers import TIER_FREE, TIER_PREMIUM, effective_tier
from src.web import desk
from templates.discord_templates import HONEST_TAGLINE

SCHEMA_VERSION = 5              # 2: source, bet_type, null event. 3: backfilled.
                                # 4: proof_url; a backfill's posted_at is its own pre-game
                                #    punch time or null; settled is ordered by game start.
                                # 5: no closing line value (clv_*, closing_odds_american)
PUBLIC_DIR = db.ROOT / "public_export"
SITE_DATA_DIR = db.ROOT / "site" / "data"   # the public site reads its copy from here
# One export at a time, built and written under the lock, so an older snapshot can never land
# after a newer one in either file (the desk exports from several request threads).
_WRITE_LOCK = threading.Lock()
log = logging.getLogger(__name__)
EXPORT_NAME = "data.json"
SCHEMA_PATH = db.ROOT / "schemas" / "public_export_schema.json"
BRAND = "Evra"
STATS_KEYS = ("picks", "wins", "losses", "voids", "record", "risked_units", "net_units",
              "roi_percent", "win_rate")
PUBLIC_RESULT = {"WIN": "WIN", "LOSS": "LOSS", "PUSH": "PUSH", "CANCELLED": "VOID"}
_EVERYONE = re.compile(r"\s*@everyone\s*$")


class PublicExportError(RuntimeError):
    """The export failed its own schema check; nothing was written."""


# ==========================================================================
# Eligibility
# ==========================================================================
def is_public(p: dict[str, Any]) -> bool:
    """LIVE, signed off by Desk Review, and signed off strictly before its game started."""
    if p.get("origin") != db.ORIGIN_LIVE or p.get("hitl_status") != HITL_APPROVED:
        return False
    if not is_desk_signoff(p.get("signoff_by")) or not p.get("signoff_at") or not p.get("commence_time"):
        return False
    if p.get("backfilled"):
        return is_published_backfill(p)
    return db.parse_ts(p["signoff_at"]) < db.parse_ts(p["commence_time"])


def is_published_backfill(p: dict[str, Any]) -> bool:
    """A backfilled manual play Desk Review opted into the public record."""
    return (p.get("source") == db.SOURCE_MANUAL and bool(p.get("backfilled"))
            and bool(p.get("publish_backfill")))


def _official_live(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = db.fetch_picks(conn, f"origin = ? AND {desk.OFFICIAL_SQL}", (db.ORIGIN_LIVE,))
    return [r for r in rows if is_public(r)]


# ==========================================================================
# Whitelisted views
# ==========================================================================
def _base(p: dict[str, Any]) -> dict[str, Any]:
    prop = is_prop_market(p.get("market_type"))
    return {
        "id": p["pick_id"],
        "tier": (effective_tier(p) or TIER_FREE).lower(),
        "league": desk.league_of(p),
        "kind": "prop" if prop else "game",
        "market": desk.market_label(p),
        "pick": desk.pick_label(p),
        "event": (p.get("event_name") or None) if p.get("source") == db.SOURCE_MANUAL
                 else p.get("event_name") or p.get("event_id"),
        "source": p.get("source") or db.SOURCE_PIPELINE,
        "bet_type": p.get("bet_type") or db.BET_STRAIGHT,
        "book": p.get("bookmaker"),
        "odds_american": int(p["offered_american"]),
        "odds_decimal": round(float(p["offered_decimal"]), 3),
        "units": round(float(p.get("kelly_units") or 0.0), 2),
        "starts_at": db.iso(db.parse_ts(p["commence_time"])),
        "posted_at": _posted_at(p),
        "backfilled": bool(p.get("backfilled")),
    }


def _posted_at(p: dict[str, Any]) -> str | None:
    """The punch time: the sign-off, or for a backfill its entered pre-game time (else None)."""
    if p.get("backfilled"):
        return db.iso(db.parse_ts(p["punched_at"])) if p.get("punched_at") else None
    return db.iso(db.parse_ts(p["signoff_at"]))


def free_play(p: dict[str, Any]) -> dict[str, Any]:
    """Today's free play: the pick and its write-up, minus the Discord @everyone."""
    v = _base(p)
    text = (p.get("discord_writeup") or "").strip()
    v["writeup"] = _EVERYONE.sub("", text) or None
    return v


def settled_pick(p: dict[str, Any]) -> dict[str, Any]:
    v = _base(p)
    v.update({
        "result": PUBLIC_RESULT[p["result"]],
        "net_units": round(float(p.get("net_units") or 0.0), 2),
        "settled_at": db.iso(db.parse_ts(p["settled_at"])),
        "proof_url": p.get("proof_url") if p.get("backfilled") else None,
    })
    return v


def _stats(rows: list[dict[str, Any]]) -> dict[str, Any]:
    full = desk.record_stats(rows)
    return {k: full[k] for k in STATS_KEYS}


# ==========================================================================
# Build, check, write
# ==========================================================================
def build_public_export(conn: sqlite3.Connection, now: datetime | None = None) -> dict[str, Any]:
    """The public document for ``now`` (validated; raises PublicExportError if it is not clean)."""
    now = now or db.utcnow()
    rows = _official_live(conn)
    day_start = desk.local_day_start(now)
    since = db.iso(day_start)
    today = [r for r in rows if r["result"] == "UNSETTLED" and effective_tier(r) == TIER_FREE
             and r["commence_time"] >= since and not r.get("backfilled")]
    # by game start, newest first: a backfill logged today lands on its own date
    settled = sorted((r for r in rows if r["result"] in PUBLIC_RESULT and r.get("settled_at")),
                     key=lambda r: (r["commence_time"], r["settled_at"], r["pick_id"]),
                     reverse=True)
    settled_times = sorted(r["settled_at"] for r in settled)
    doc = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": db.iso(now),
        "brand": {"name": BRAND, "operator": OPERATOR, "tagline": HONEST_TAGLINE},
        "free_card": {
            "date": day_start.strftime("%Y-%m-%d"),
            "plays": [free_play(r) for r in sorted(
                today, key=lambda r: (r["commence_time"], r["pick_id"]))],
        },
        "record": {
            "overall": _stats(settled),
            "free": _stats([r for r in settled if effective_tier(r) == TIER_FREE]),
            "premium": _stats([r for r in settled if effective_tier(r) == TIER_PREMIUM]),
            "first_settled_at": settled_times[0] if settled_times else None,
            "last_settled_at": settled_times[-1] if settled_times else None,
        },
        "settled": [settled_pick(r) for r in settled],
    }
    check_public_export(doc)
    return doc


def check_public_export(doc: dict[str, Any]) -> None:
    """Raise PublicExportError unless ``doc`` matches the closed public schema."""
    errors, _backend = validate(doc, load_schema(SCHEMA_PATH))
    if errors:
        raise PublicExportError("public export failed its schema check: " + "; ".join(errors[:5]))


def write_public_export(conn: sqlite3.Connection, out_dir: Path | None = None,
                        now: datetime | None = None) -> Path:
    """Build, validate and atomically write ``<out_dir>/data.json``; returns its path.

    The real export (``public_export/``) is mirrored to ``site/data/data.json`` as well, so the
    ``site/`` folder always carries the data it serves. Other out_dirs (previews, tests) are
    written alone. The export is the record of truth: if only the site copy can't be written,
    that is logged and the site keeps its last good copy until the next export.
    """
    out_dir = PUBLIC_DIR if out_dir is None else out_dir
    with _WRITE_LOCK:
        doc = build_public_export(conn, now)
        target = _write_atomic(doc, out_dir)
        if out_dir.resolve() == PUBLIC_DIR.resolve():
            try:
                _write_atomic(doc, SITE_DATA_DIR)
            except OSError as exc:
                log.error("site copy of the public export not written (%s): %s", SITE_DATA_DIR, exc)
    return target


def _write_atomic(doc: dict[str, Any], out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / EXPORT_NAME
    fd, tmp = tempfile.mkstemp(prefix=".data-", suffix=".json", dir=out_dir)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(doc, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        os.replace(tmp, target)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return target
