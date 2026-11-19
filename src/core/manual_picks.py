"""Manual picks and parlays: Captain HZ's own plays, logged on the desk.

A manual pick skips the AI pipeline (no scan, no model price, no +EV filter)
but lives in ``ledger_picks`` like any other pick, so the tracker, the Discord
cards and the public export treat it the same way:

    source    'manual'  (pipeline picks are 'pipeline')
    bet_type  'straight' or 'parlay'
    market    'manual'; the pick / legs description is the selection

Logging one is Captain HZ's sign-off: it is stored APPROVED and signed off at
the moment it's added, on the card he picks. So the same pre-game rule holds:
a play can't be added once its game (a parlay's earliest leg) has started, and
the public export still re-checks ``signoff_at < commence_time``.

The pipeline's jobs (closing lines, auto-grading, dispatch) skip manual picks
(database.PIPELINE_SQL), so they have no CLV and Captain HZ grades them on the
desk with ``settle_manual_pick``: Win, Loss, Push or Void.
"""

from __future__ import annotations

import re
import secrets
import sqlite3
from datetime import datetime, timezone
from typing import Any

from src.core import database as db
from src.core.engine import HITL_APPROVED, american_to_decimal
from src.core.ledger import MAX_MANUAL_UNITS, Ledger
from src.core.orchestrator import OPERATOR, signoff_hash
from src.core.tiers import normalize_tier
from src.core.units import parse_units

MANUAL_MARKET = "manual"
SPORTS: tuple[str, ...] = ("NBA", "NFL", "NHL", "MLB", "NCAAF", "NCAAB", "WNBA", "Soccer",
                           "Tennis", "UFC", "Golf", "Other")
BET_TYPES: tuple[str, ...] = (db.BET_STRAIGHT, db.BET_PARLAY)
BET_LABELS = {db.BET_STRAIGHT: "Straight", db.BET_PARLAY: "Parlay"}
RESULTS = {"WIN": "WIN", "LOSS": "LOSS", "PUSH": "PUSH", "VOID": "CANCELLED"}
MAX_DESCRIPTION = 300
MAX_TEXT = 80
MAX_WRITEUP = 2000


def is_manual(p: dict[str, Any]) -> bool:
    return p.get("source") == db.SOURCE_MANUAL


def _text(value: Any, name: str, limit: int, required: bool = True) -> str | None:
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    if not text:
        if required:
            raise ValueError(f"{name} is required")
        return None
    if len(text) > limit:
        raise ValueError(f"{name} is longer than {limit} characters")
    return text


def parse_american(value: Any) -> int:
    """American odds as an int: +150, -110 ... (between -99 and +99 is not a price)."""
    try:
        odds = int(str(value).strip().replace("+", "", 1))
    except (TypeError, ValueError):
        raise ValueError(f"odds must be American odds like -110 or +150, not {value!r}") from None
    if -100 < odds < 100:
        raise ValueError("American odds are -100 or lower, or +100 or higher")
    return odds


def parse_start(value: Any) -> datetime:
    """An ISO-8601 start time with a timezone (the desk form sends UTC)."""
    try:
        start = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"start time {value!r} is not a date and time") from None
    if start.tzinfo is None:
        raise ValueError("start time needs a timezone")
    return start.astimezone(timezone.utc)


def create_manual_pick(conn: sqlite3.Connection, *, origin: str, sport: Any, bet_type: Any,
                       description: Any, book: Any, american: Any, units: Any, starts_at: Any,
                       tier: Any = None, writeup: Any = None, event: Any = None,
                       now: datetime | None = None) -> dict[str, Any]:
    """Log and sign off one of Captain HZ's own plays; returns the ledger row.

    Raises ValueError for a bad field or a game that has already started, and
    MandateViolation / InsufficientBankroll (both ValueErrors) for the stake.
    """
    now = now or db.utcnow()
    sport = _text(sport, "sport", 12)
    if sport not in SPORTS:
        raise ValueError(f"unknown sport {sport!r}; use one of {', '.join(SPORTS)}")
    kind = str(bet_type or "").strip().lower()
    if kind not in BET_TYPES:
        raise ValueError("bet type must be straight or parlay")
    pick_text = _text(description, "pick / legs", MAX_DESCRIPTION)
    book_name = _text(book, "book", MAX_TEXT)
    event_name = _text(event, "game", MAX_TEXT * 2, required=False)
    odds = parse_american(american)
    stake = parse_units(units)
    if stake > MAX_MANUAL_UNITS:
        raise ValueError(f"units can be at most {MAX_MANUAL_UNITS:.0f} on a manual play")
    start = parse_start(starts_at)
    if start <= now:
        raise ValueError("that game has already started; a play can't be signed off once its "
                         "game (a parlay's earliest leg) has started")
    card = normalize_tier(tier)
    note = (writeup or "").strip() if isinstance(writeup, str) else ""
    if len(note) > MAX_WRITEUP:
        raise ValueError(f"write-up is longer than {MAX_WRITEUP} characters")
    ts = db.iso(now)
    pick_id = f"PK-{secrets.token_hex(6)}"
    row: dict[str, Any] = {
        "pick_id": pick_id, "created_at": ts, "commence_time": db.iso(start), "sport": sport,
        "event_id": f"manual-{pick_id}", "event_name": event_name,
        "market_type": MANUAL_MARKET, "selection": pick_text, "line_point": None,
        "bookmaker": book_name, "offered_american": odds,
        "offered_decimal": round(american_to_decimal(odds), 6), "kelly_units": stake,
        "hitl_status": HITL_APPROVED, "result": "UNSETTLED", "origin": origin,
        "hitl_reason": f"Manual {BET_LABELS[kind].lower()} logged by {OPERATOR} {ts}",
        "source": db.SOURCE_MANUAL, "bet_type": kind,
        "signoff_by": OPERATOR, "signoff_at": ts, "tier": card, "tier_set_at": ts,
        "discord_writeup": note or None, "writeup_source": "edited" if note else None,
    }
    row["signoff_hash"] = signoff_hash(row)
    if not Ledger(conn, origin).record_position(row):
        raise ValueError(f"{pick_id} already exists; try again")
    return db.get_pick(conn, pick_id)  # type: ignore[return-value]


def settle_reason(p: dict[str, Any], result: str, now: datetime | None = None) -> str | None:
    """Why ``p`` can't be graded ``result`` on the desk right now, or None when it can."""
    pid = p.get("pick_id")
    if not is_manual(p):
        return f"{pid} is a pipeline pick; Settle final scores grades it"
    if p.get("result") != "UNSETTLED":
        return f"{pid} is already settled"
    if p.get("hitl_status") != HITL_APPROVED or not p.get("signoff_at"):
        return f"{pid} isn't signed off; only official plays are graded"
    if result != "VOID" and not db.game_started(p, now):
        return f"{pid} hasn't started yet; only Void is possible before game time"
    return None


def settle_manual_pick(conn: sqlite3.Connection, pick_id: str, result: Any,
                       now: datetime | None = None) -> dict[str, Any]:
    """Grade a manual pick WIN / LOSS / PUSH / VOID (VOID any time, the rest once it has started)."""
    p = db.get_pick(conn, pick_id)
    if p is None:
        raise KeyError(f"unknown pick {pick_id}")
    shown = str(result or "").strip().upper()
    if shown not in RESULTS:
        raise ValueError("result must be win, loss, push or void")
    now = now or db.utcnow()
    reason = settle_reason(p, shown, now)
    if reason:
        raise ValueError(reason)
    Ledger(conn, p["origin"]).settle_position(pick_id, RESULTS[shown], now)
    return db.get_pick(conn, pick_id)  # type: ignore[return-value]
