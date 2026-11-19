"""Manual picks and parlays: Captain HZ's own plays, logged on the desk.

A manual pick skips the AI pipeline (no scan, no model price, no +EV filter)
but lives in ``ledger_picks`` like any other pick, so the tracker, the Discord
cards and the public export treat it the same way:

    source    'manual'  (pipeline picks are 'pipeline')
    bet_type  'straight' or 'parlay'
    market    'manual'; the pick / legs description is the selection

Logging one is Captain HZ's sign-off: it is stored APPROVED and signed off at
the moment it's added, on the card he picks.

Backfill: a manual play whose game (a parlay's earliest leg) has already
started can still be logged, for the record of plays made before the desk
existed or logged late. It is stored ``backfilled = 1`` and can be graded in
the same step (``result``). It never goes on a Discord card or the public free
card, and it reaches the public record only when Captain HZ opts it in
(``publish_backfill = 1``), labelled BACKFILLED there instead of a pre-game
punch time. AI pipeline picks have no backfill: their sign-off closes at game
time, and the public export re-checks ``signoff_at < commence_time`` for every
pick that isn't an opted-in backfill.

A backfill is the only pick that can be deleted (``delete_backfill``), to fix
a mistaken entry, and the only one whose public-site opt-in can change after
it is logged (``set_publish_backfill``). Every pick logged before its game, AI
desk or manual, stays in the ledger for good.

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
                       result: Any = None, publish_backfill: bool = False,
                       now: datetime | None = None) -> dict[str, Any]:
    """Log and sign off one of Captain HZ's own plays; returns the ledger row.

    A start time at or before ``now`` makes it a backfilled play: ``result``
    (win / loss / push / void, optional) grades it on the spot, and
    ``publish_backfill`` opts it into the public record. Raises ValueError for a
    bad field (or a result on a game that hasn't started), and MandateViolation /
    InsufficientBankroll (both ValueErrors) for the stake.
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
    backfilled = start <= now
    shown = str(result or "").strip().upper() or None
    if shown is not None and shown not in RESULTS:
        raise ValueError("result must be win, loss, push or void")
    if shown is not None and not backfilled:
        raise ValueError("a result can only be logged for a game that has already started")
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
        "backfilled": int(backfilled), "publish_backfill": int(backfilled and bool(publish_backfill)),
    }
    if backfilled:
        row["hitl_reason"] = f"Manual {BET_LABELS[kind].lower()} backfilled by {OPERATOR} {ts}"
    row["signoff_hash"] = signoff_hash(row)
    ledger = Ledger(conn, origin)
    if not ledger.record_position(row):
        raise ValueError(f"{pick_id} already exists; try again")
    if shown is not None:
        ledger.settle_position(pick_id, RESULTS[shown], now)
    return db.get_pick(conn, pick_id)  # type: ignore[return-value]


def is_backfilled(p: dict[str, Any]) -> bool:
    return bool(p.get("backfilled"))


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


def _backfill(conn: sqlite3.Connection, pick_id: str, what: str) -> dict[str, Any]:
    p = db.get_pick(conn, pick_id)
    if p is None:
        raise KeyError(f"unknown pick {pick_id}")
    if not (is_manual(p) and is_backfilled(p)):
        raise ValueError(f"{pick_id} isn't a backfilled manual play; only backfills can be {what}")
    return p


def set_publish_backfill(conn: sqlite3.Connection, pick_id: str, publish: bool) -> dict[str, Any]:
    """Switch a backfilled manual play on or off the public site (labeled Backfilled there)."""
    _backfill(conn, pick_id, "moved on or off the public site")
    db.update_pick(conn, pick_id, publish_backfill=int(bool(publish)))
    return db.get_pick(conn, pick_id)  # type: ignore[return-value]


def delete_backfill(conn: sqlite3.Connection, pick_id: str) -> dict[str, Any]:
    """Delete a mistaken backfilled manual play; returns the row as it was.

    The bankroll is derived from the ledger rows, so removing the row removes
    its stake and result; the append-only journal gets a ``BACKFILL_DELETED``
    row that reverses its cash effect, so the audit trail still adds up.
    """
    p = _backfill(conn, pick_id, "deleted")
    ledger = Ledger(conn, p["origin"])
    settled = p["result"] != "UNSETTLED"
    committed = p["hitl_status"] == HITL_APPROVED
    reversal = (-float(p["net_units"] or 0.0) if settled
                else float(p["kelly_units"] or 0.0) if committed else 0.0)
    with conn:
        conn.execute("DELETE FROM rule_violations WHERE pick_id = ?", (pick_id,))
        conn.execute("DELETE FROM ledger_picks WHERE pick_id = ?", (pick_id,))
    ledger._journal(pick_id, "BACKFILL_DELETED", reversal)
    return p
