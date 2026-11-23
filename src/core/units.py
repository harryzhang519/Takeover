"""Desk Review edits the unit size of a pick on the desk.

Units can change on any official or queued pick, at any point in its life:

* **Open** (queued or signed off, before or after the game starts, dispatched
  or not): the stake is resized through ``Ledger.set_stake``, so the mandates,
  the per-game exposure caps and available cash still apply, and an approved
  stake journals ``STAKE_RESIZED``. This is how a fractional Kelly size like
  0.82u gets rounded, or an oversized one cut, before it is posted.
* **Graded** (WIN / LOSS / PUSH / CANCELLED): the result stays and the money is
  redone with the same settlement math the grade used, ``Ledger.resize_settled``:
  WIN pays stake * (decimal - 1) (+150 is stake * 1.5, -120 is stake / 1.2),
  LOSS is -stake, PUSH and void are 0.00u. It journals ``SETTLED_STAKE_RESIZED``
  for the change in net.

Only a declined or rejected pick can't be resized: it never had a stake.

Every change leaves an audit line on the row (``Units 1.00u -> 1.50u by Desk
Review ...``). A signed-off pick is re-signed on the new stake: its ``signoff_hash``
binds the sign-off to the exact terms (orchestrator.signoff_hash), and the reviewer
editing the stake is authorising the new terms. The Discord cards, the
tracker and public_export/data.json all read ``kelly_units`` and ``net_units``;
the web desk rewrites the public export after every LIVE change.
"""

from __future__ import annotations

import math
import sqlite3
from datetime import datetime
from typing import Any

from src.core import database as db
from src.core.engine import HITL_APPROVED, HITL_PENDING
from src.core.ledger import Ledger
from src.core.orchestrator import OPERATOR, signoff_hash

GRADED = ("WIN", "LOSS", "PUSH", "CANCELLED")


def units_locked_reason(p: dict[str, Any], now: datetime | None = None) -> str | None:
    """Why the units of ``p`` can't change, or None while they can (``now`` is unused:
    units no longer lock at game time; kept for the callers' signature)."""
    pid = p.get("pick_id")
    if p.get("hitl_status") not in (HITL_APPROVED, HITL_PENDING):
        return f"{pid} is {p.get('hitl_status')}; only queued or official picks can be resized"
    if p.get("result") != "UNSETTLED" and p.get("result") not in GRADED:
        return f"{pid} is {p.get('result')}; it was quarantined, not graded"
    return None


def parse_units(value: Any) -> float:
    """A positive, finite unit size rounded to 2 decimals; anything else is refused."""
    if isinstance(value, bool):
        raise ValueError(f"units must be a number, not {value!r}")
    try:
        units = round(float(str(value).strip()), 2)
    except (TypeError, ValueError):
        raise ValueError(f"units must be a number, not {value!r}") from None
    if not math.isfinite(units):
        raise ValueError(f"units must be a number, not {value!r}")
    if not units > 0:
        raise ValueError("units must be more than 0")
    return units


def set_units(conn: sqlite3.Connection, pick_id: str, units: Any,
              now: datetime | None = None) -> dict[str, Any]:
    """Resize a pick, open or graded (re-signing it if it was signed off)."""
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
    led = Ledger(conn, p["origin"])
    if p["result"] == "UNSETTLED":
        p = led.set_stake(pick_id, new, note)
    else:
        p = led.resize_settled(pick_id, new, note)
    if p["signoff_at"]:
        db.update_pick(conn, pick_id, signoff_hash=signoff_hash(p))
    return db.get_pick(conn, pick_id)  # type: ignore[return-value]
