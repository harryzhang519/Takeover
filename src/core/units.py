"""Captain HZ edits the unit size of a pick on the desk.

Units can change while a pick is open and its game hasn't started, before
or after sign-off. They lock at game time, like the free / premium card and undo:
the public record is only honest if a stake can't move once the result is in
sight.

A signed-off pick is re-signed on the new stake: its ``signoff_hash`` binds
the sign-off to the exact terms (orchestrator.signoff_hash), and Captain HZ
editing the stake is him authorising the new terms. The Discord cards, the
tracker and public_export/data.json all read ``kelly_units``, so they pick up
the new size on their next build.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Any

from src.core import database as db
from src.core.engine import HITL_APPROVED, HITL_PENDING
from src.core.ledger import Ledger
from src.core.orchestrator import OPERATOR, signoff_hash


def units_locked_reason(p: dict[str, Any], now: datetime | None = None) -> str | None:
    """Why the units of ``p`` can no longer change, or None while they still can."""
    pid = p.get("pick_id")
    if p.get("result") != "UNSETTLED":
        return f"{pid} is already settled; its units are part of the record"
    if p.get("hitl_status") not in (HITL_APPROVED, HITL_PENDING):
        return f"{pid} is {p.get('hitl_status')}; only open picks can be resized"
    if p.get("dispatched_at"):
        return f"{pid} was already dispatched to a book"
    if db.game_started(p, now):
        return f"{pid} has started; units lock at game time"
    return None


def parse_units(value: Any) -> float:
    """A positive unit size rounded to 2 decimals; anything else is refused."""
    try:
        units = round(float(value), 2)
    except (TypeError, ValueError):
        raise ValueError(f"units must be a number, not {value!r}") from None
    if not units > 0:
        raise ValueError("units must be more than 0")
    return units


def set_units(conn: sqlite3.Connection, pick_id: str, units: Any,
              now: datetime | None = None) -> dict[str, Any]:
    """Resize an open pick before its game starts (re-signing it if it was signed off)."""
    p = db.get_pick(conn, pick_id)
    if p is None:
        raise KeyError(f"unknown pick {pick_id}")
    new = parse_units(units)
    if round(float(p["kelly_units"] or 0.0), 2) == new:
        return p
    now = now or db.utcnow()
    reason = units_locked_reason(p, now)
    if reason:
        raise ValueError(reason)
    old = float(p["kelly_units"] or 0.0)
    note = f"Units {old:.2f}u -> {new:.2f}u by {OPERATOR} {db.iso(now)}"
    p = Ledger(conn, p["origin"]).set_stake(pick_id, new, note)
    if p["signoff_at"]:
        db.update_pick(conn, pick_id, signoff_hash=signoff_hash(p))
    return db.get_pick(conn, pick_id)  # type: ignore[return-value]
