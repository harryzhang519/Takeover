"""Editable units, manual picks and parlays, and manual grading on the desk.

Covers: unit edits before and after sign-off, the game-time lock, re-signing,
the bankroll journal, and that Discord cards, the tracker and the public export
use the new size; manual straight bets and parlays (validation, the pre-game
rule, source / bet_type in the ledger and the public schema, kept away
from the pipeline's settler); manual Win / Loss / Push / Void grading; and the
HTTP routes. Everything lives in tmp_path; nothing touches data/takeover.db.
Run: python -m pytest tests/test_manual_and_units.py -v
"""

from __future__ import annotations

import json
import sqlite3
import sys
import threading
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import web_server  # noqa: E402
from src.core import database as db  # noqa: E402
from src.core import manual_picks as mp  # noqa: E402
from src.core.engine import HITL_APPROVED, HITL_PENDING  # noqa: E402
from src.core.ledger import Ledger  # noqa: E402
from src.core.orchestrator import captain_hz_approval_gate, signoff_hash  # noqa: E402
from src.core.schema_validator import load_schema, validate  # noqa: E402
from src.core.units import set_units  # noqa: E402
from src.data.settler import (  # noqa: E402
    grade_settled_games,
    run_mock_settlement,
    update_closing_lines,
)
from src.web import desk  # noqa: E402
from src.web import public_export as pe  # noqa: E402
from tests.test_public_export import PRIVATE_FIELDS, _keys  # noqa: E402

NOW = datetime(2026, 11, 14, 12, 0).astimezone()
LIVE, MOCK = db.ORIGIN_LIVE, db.ORIGIN_MOCK


@pytest.fixture
def conn(tmp_path):
    c = db.connect(tmp_path / "takeover.db")
    yield c
    c.close()


def _pick(pick_id: str, *, hours: float = 3.0, origin: str = LIVE, units: float = 1.0,
          **kw) -> dict:
    p = {"pick_id": pick_id, "commence_time": db.iso(NOW + timedelta(hours=hours)),
         "sport": "basketball_nba", "event_id": f"ev-{pick_id}",
         "event_name": "Boston Celtics @ Milwaukee Bucks", "market_type": "spreads",
         "selection": "Boston Celtics", "line_point": -3.5, "bookmaker": "DraftKings",
         "offered_american": 105, "fair_prob": 0.55, "ev_percent": 12.75, "kelly_units": units,
         "hitl_status": HITL_PENDING, "hitl_reason": "", "origin": origin}
    p.update(kw)
    return p


def _record(conn, *picks, origin: str = LIVE) -> Ledger:
    led = Ledger(conn, origin)
    for p in picks:
        assert led.record_position(p)
    return led


def _manual(conn, *, origin: str = LIVE, now: datetime = NOW, hours: float = 3.0, **kw):
    form = {"sport": "NBA", "bet_type": "straight", "pick": "Celtics -3.5", "book": "FanDuel",
            "odds": "-110", "units": "1.5", "starts_at": db.iso(now + timedelta(hours=hours)),
            "tier": "free", "writeup": "Boston at home, rested.", "event": None}
    form.update(kw)
    return desk.add_manual(conn, origin, form, now)


def _journal(led: Ledger, pick_id: str) -> float:
    return round(sum(j["amount_units"] for j in led.journal(pick_id)), 4)


# ==========================================================================
# Editable units
# ==========================================================================
def test_units_edit_before_approval_resizes_the_queue_pick(conn) -> None:
    led = _record(conn, _pick("PK-a00000000001"))
    v = desk.change_units(conn, "PK-a00000000001", 1.6, NOW)
    assert v["units"] == 1.6 and not v["signed"]
    row = db.get_pick(conn, "PK-a00000000001")
    assert row["kelly_units"] == 1.6 and "Units 1.00u -> 1.60u" in row["hitl_reason"]
    assert _journal(led, "PK-a00000000001") == 0.0          # a reservation moves no cash
    v = desk.approve(conn, "PK-a00000000001", NOW)
    assert v["units"] == 1.6 and _journal(led, "PK-a00000000001") == -1.6


def test_units_edit_after_approval_re_signs_and_flows_everywhere(conn, tmp_path) -> None:
    led = _record(conn, _pick("PK-a00000000002"))
    desk.approve(conn, "PK-a00000000002", NOW)
    old_hash = db.get_pick(conn, "PK-a00000000002")["signoff_hash"]
    v = desk.change_units(conn, "PK-a00000000002", 0.5, NOW)
    row = db.get_pick(conn, "PK-a00000000002")
    assert v["signed"] and v["units"] == 0.5
    assert row["signoff_hash"] != old_hash and row["signoff_hash"] == signoff_hash(row)
    assert captain_hz_approval_gate(row)                    # still a valid sign-off
    assert _journal(led, "PK-a00000000002") == -0.5         # committed 1.0, released 0.5
    assert "(0.50u)" in desk.discord_drop(conn, LIVE, NOW, "FREE")
    assert desk.tracker(conn, LIVE, NOW)["summary"]["open_units"] == 0.5
    doc = pe.build_public_export(conn, NOW)
    assert [p["units"] for p in doc["free_card"]["plays"]] == [0.5]
    Ledger(conn, LIVE).settle_position("PK-a00000000002", "LOSS", NOW + timedelta(hours=6))
    doc = pe.build_public_export(conn, NOW + timedelta(hours=7))
    assert doc["settled"][0]["units"] == 0.5 and doc["record"]["overall"]["net_units"] == -0.5


def test_units_stay_editable_after_game_time_and_dispatch(conn) -> None:
    _record(conn, _pick("PK-a00000000003"), _pick("PK-a00000000004"))
    desk.approve(conn, "PK-a00000000004", NOW)
    db.update_pick(conn, "PK-a00000000004", dispatched_at=db.iso(NOW))
    later = NOW + timedelta(hours=4)                        # the games are under way
    for pid in ("PK-a00000000003", "PK-a00000000004"):
        assert not desk.pick_view(db.get_pick(conn, pid), later)["units_locked"]
        v = desk.change_units(conn, pid, 0.5, later)
        assert v["units"] == 0.5 and db.get_pick(conn, pid)["kelly_units"] == 0.5
    row = db.get_pick(conn, "PK-a00000000004")
    assert row["signoff_hash"] == signoff_hash(row)            # re-signed on the new stake


def test_units_refused_when_declined_or_out_of_bounds(conn) -> None:
    _record(conn, _pick("PK-a00000000006"), _pick("PK-a00000000007"))
    desk.decline(conn, "PK-a00000000006", NOW)
    with pytest.raises(desk.DeskError, match="DECLINED"):
        desk.change_units(conn, "PK-a00000000006", 0.5, NOW)
    assert desk.pick_view(db.get_pick(conn, "PK-a00000000006"), NOW)["units_locked"]
    with pytest.raises(desk.DeskError, match="2.0u per-bet cap"):        # pipeline mandate holds
        desk.change_units(conn, "PK-a00000000007", 2.5, NOW)
    for bad in (0, "0", 0.004, -1, "-0.5", "abc", "", None, True, "nan", "inf", float("inf")):
        with pytest.raises(desk.DeskError, match="must be") as exc:
            desk.change_units(conn, "PK-a00000000007", bad, NOW)
        assert exc.value.status == 400, bad
    assert db.get_pick(conn, "PK-a00000000007")["kelly_units"] == 1.0


def test_units_edit_on_a_pending_pick_is_what_gets_posted(conn) -> None:
    """Round a fractional Kelly size before sign-off; the posted card and ledger carry it."""
    led = _record(conn, _pick("PK-a0000000000b", units=1.63))
    v = desk.change_units(conn, "PK-a0000000000b", "1.5", NOW)
    assert v["units"] == 1.5 and not v["signed"] and v["hitl_status"] == HITL_PENDING
    assert "(1.50u)" not in desk.discord_drop(conn, LIVE, NOW, "FREE")   # not posted yet
    desk.approve(conn, "PK-a0000000000b", NOW)
    row = db.get_pick(conn, "PK-a0000000000b")
    assert row["kelly_units"] == 1.5 and row["signoff_hash"] == signoff_hash(row)
    assert "(1.50u)" in desk.discord_drop(conn, LIVE, NOW, "FREE")
    assert _journal(led, "PK-a0000000000b") == -1.5
    assert pe.build_public_export(conn, NOW)["free_card"]["plays"][0]["units"] == 1.5


def _american_net(american: int, result: str, stake: float) -> float:
    """The spec's formula, written out independently of the ledger's decimal math."""
    if result == "WIN":
        return stake * (american / 100) if american > 0 else stake * (100 / abs(american))
    return -stake if result == "LOSS" else 0.0


# a graded pick's net is redone from its stored odds: +150 pays 1.5x, -120 pays 1/1.2
@pytest.mark.parametrize("american, result, new_units, net", [
    (150, "WIN", 2.0, 3.0),
    (-120, "WIN", 1.8, 1.5),
    (105, "WIN", 0.82, 0.861),
    (150, "LOSS", 1.75, -1.75),
    (-120, "LOSS", 0.25, -0.25),
    (150, "PUSH", 2.0, 0.0),
    (-120, "CANCELLED", 0.5, 0.0),
])
def test_units_edit_on_a_graded_pick_redoes_its_net(conn, american, result, new_units, net) -> None:
    led = _record(conn, _pick("PK-a0000000000c", offered_american=american, fair_prob=0.6))
    desk.approve(conn, "PK-a0000000000c", NOW)
    led.settle_position("PK-a0000000000c", result, NOW + timedelta(hours=6))
    cash_before, net_before = led.cash(), db.get_pick(conn, "PK-a0000000000c")["net_units"]
    v = desk.change_units(conn, "PK-a0000000000c", new_units, NOW + timedelta(days=2))
    row = db.get_pick(conn, "PK-a0000000000c")
    assert v["result"] == row["result"] == result                   # the grade never moves
    assert row["kelly_units"] == new_units and v["units"] == new_units
    assert _american_net(american, result, new_units) == pytest.approx(net, abs=1e-9)
    assert row["net_units"] == pytest.approx(net, abs=1e-4) and v["net_units"] == row["net_units"]
    payout = new_units + net if result == "WIN" else 0.0 if result == "LOSS" else new_units
    assert row["payout_units"] == pytest.approx(payout, abs=1e-4)
    # cash moves by exactly the change in net, and the journal says so
    assert led.cash() == pytest.approx(cash_before + net - net_before, abs=1e-4)
    assert led.journal("PK-a0000000000c")[-1]["kind"] == "SETTLED_STAKE_RESIZED"
    assert _journal(led, "PK-a0000000000c") == pytest.approx(net, abs=1e-4)
    assert f"Units 1.00u -> {new_units:.2f}u" in row["hitl_reason"]
    assert row["signoff_hash"] == signoff_hash(row)
    s = desk.tracker(conn, LIVE, NOW + timedelta(days=2))["summary"]
    assert s["net_units"] == round(net, 2)
    assert s["risked_units"] == (new_units if result in ("WIN", "LOSS") else 0.0)


def test_units_edit_on_a_graded_pick_keeps_the_per_bet_cap(conn) -> None:
    led = _record(conn, _pick("PK-a0000000000d"))
    desk.approve(conn, "PK-a0000000000d", NOW)
    led.settle_position("PK-a0000000000d", "WIN", NOW + timedelta(hours=6))
    with pytest.raises(desk.DeskError, match="2.0u per-bet cap"):
        desk.change_units(conn, "PK-a0000000000d", 3, NOW + timedelta(days=1))
    assert db.get_pick(conn, "PK-a0000000000d")["net_units"] == pytest.approx(1.05)


def test_units_edit_on_a_graded_manual_parlay(conn) -> None:
    v = _manual(conn, hours=-2, bet_type="parlay", pick="Chiefs ML + Bills -2.5", odds="+250",
                units="1.5", result="win")
    assert v["net_units"] == pytest.approx(3.75)
    g = desk.change_units(conn, v["pick_id"], 4, NOW)                # manual cap is 10u
    assert g["result"] == "WIN" and g["net_units"] == pytest.approx(10.0)
    with pytest.raises(desk.DeskError, match="10.0u per manual play"):
        desk.change_units(conn, v["pick_id"], 12, NOW)


def test_units_edit_respects_the_event_cap(conn) -> None:
    _record(conn, _pick("PK-a00000000008", event_id="ev-same"),
            _pick("PK-a00000000009", event_id="ev-same", selection="Over", market_type="totals",
                  line_point=221.5))
    with pytest.raises(desk.DeskError, match="game-line cap"):
        desk.change_units(conn, "PK-a00000000008", 1.5, NOW)


# ==========================================================================
# Manual picks and parlays
# ==========================================================================
def test_manual_straight_is_logged_signed_off_and_on_the_card(conn) -> None:
    v = _manual(conn)
    row = db.get_pick(conn, v["pick_id"])
    assert row["source"] == "manual" and row["bet_type"] == "straight"
    assert row["market_type"] == "manual" and row["hitl_status"] == HITL_APPROVED
    assert row["signoff_by"] == "Captain HZ" and row["signoff_at"] == db.iso(NOW)
    assert row["tier"] == "FREE" and row["kelly_units"] == 1.5 and row["offered_american"] == -110
    assert row["discord_writeup"] == "Boston at home, rested."
    assert v["label"] == "Celtics -3.5" and v["market_label"] == "Straight" and v["league"] == "NBA"
    assert v["gradable"] and v["reason"].startswith("Your own straight")
    card = desk.discord_drop(conn, LIVE, NOW, "FREE")
    assert "**Celtics -3.5** (1.50u)" in card and "FanDuel: -110" in card
    assert "Boston at home, rested." in card
    slate = desk.slate(conn, LIVE, NOW)
    assert [s["league"] for s in slate["sports"]] == ["NBA"] and slate["signed_count"] == 1


def test_manual_parlay_in_another_sport_shows_on_the_slate(conn) -> None:
    v = _manual(conn, sport="NHL", bet_type="parlay", pick="Leafs ML + Oilers ML", odds="+264",
                tier="premium", writeup="")
    assert v["market_label"] == "Parlay" and v["tier"] == "PREMIUM" and v["writeup"] is None
    assert "**Parlay: Leafs ML + Oilers ML**" in desk.discord_drop(conn, LIVE, NOW, "PREMIUM")
    assert [s["league"] for s in desk.slate(conn, LIVE, NOW)["sports"]] == ["NHL"]


@pytest.mark.parametrize("field,value,message", [
    ("sport", "Curling", "unknown sport"),
    ("bet_type", "teaser", "straight or parlay"),
    ("pick", "  ", "pick / legs is required"),
    ("book", "", "book is required"),
    ("odds", "-50", "American odds"),
    ("odds", "evens", "American odds"),
    ("units", "0", "more than 0"),
    ("units", "12", "at most 10"),
    ("starts_at", "tomorrow", "not a date"),
    ("starts_at", "2026-11-14T20:00:00", "needs a timezone"),
    ("tier", "vip", "unknown tier"),
])
def test_manual_validation(conn, field, value, message) -> None:
    with pytest.raises(desk.DeskError, match=message) as exc:
        _manual(conn, **{field: value})
    assert exc.value.status == 400
    assert db.count_picks(conn) == 0


# ==========================================================================
# Backfilled manual plays (logged after their start)
# ==========================================================================
def test_past_manual_pick_is_backfilled_and_graded_in_one_step(conn) -> None:
    v = _manual(conn, hours=-20, result="win", bet_type="parlay", pick="A ML + B ML", odds="+250")
    row = db.get_pick(conn, v["pick_id"])
    assert row["backfilled"] == 1 and row["publish_backfill"] == 0
    assert row["result"] == "WIN" and row["net_units"] == 3.75 and row["settled_at"] == db.iso(NOW)
    assert row["signoff_at"] == db.iso(NOW) > row["commence_time"]   # honest: logged now
    assert "backfilled by Captain HZ" in row["hitl_reason"]
    assert v["backfilled"] and not v["publish_backfill"] and "desk only" in v["reason"]
    led = Ledger(conn, LIVE)
    assert _journal(led, v["pick_id"]) == 3.75             # -1.5 committed, +5.25 paid out
    tr = desk.tracker(conn, LIVE, NOW)                       # it counts in the local stats
    assert tr["summary"]["picks"] == 1 and tr["by_bet_type"]["parlay"]["net_units"] == 3.75


def test_backfill_at_exactly_game_time_counts_as_past(conn) -> None:
    v = _manual(conn, hours=0, result="push")
    assert v["backfilled"] and v["result"] == "PUSH"


def test_backfill_without_a_result_stays_open_to_grade_later(conn) -> None:
    v = _manual(conn, hours=-1)
    assert v["result"] == "UNSETTLED" and v["gradable"] and not v["units_locked"] and v["tier_locked"]
    assert v["pick_id"] not in desk.discord_drop(conn, LIVE, NOW, "FREE")   # never a pre-game post
    assert "Celtics -3.5" not in desk.discord_drop(conn, LIVE, NOW, "FREE")
    with pytest.raises(desk.DeskError, match="has started"):
        desk.undo(conn, v["pick_id"], NOW)
    g = desk.grade(conn, v["pick_id"], "loss", NOW)
    assert g["result"] == "LOSS" and g["net_units"] == -1.5


def test_result_only_for_a_game_that_has_started(conn) -> None:
    with pytest.raises(desk.DeskError, match="already started") as exc:
        _manual(conn, hours=2, result="win")
    assert exc.value.status == 400
    with pytest.raises(desk.DeskError, match="win, loss, push or void"):
        _manual(conn, hours=-2, result="half-win")
    assert db.count_picks(conn) == 0


def test_future_manual_pick_is_never_backfilled_even_if_publish_is_sent(conn) -> None:
    v = _manual(conn, publish="on")
    row = db.get_pick(conn, v["pick_id"])
    assert row["backfilled"] == 0 and row["publish_backfill"] == 0


def test_export_includes_only_opted_in_backfills_with_the_flag(conn) -> None:
    shown = _manual(conn, hours=-30, result="win", publish="on", pick="Shown ML")
    hidden = _manual(conn, hours=-30, result="loss", pick="Hidden ML")
    hidden_open = _manual(conn, hours=-1, pick="Hidden open ML")
    shown_open = _manual(conn, hours=-1, publish=True, pick="Shown open ML")
    live = _manual(conn, hours=3, pick="Live ML")
    doc = pe.build_public_export(conn, NOW)
    text = json.dumps(doc)
    for v in (hidden, hidden_open):
        assert v["pick_id"] not in text and "Hidden" not in text
    assert shown_open["pick_id"] not in text                 # open backfills never go on the card
    (settled,) = doc["settled"]
    assert settled["id"] == shown["pick_id"] and settled["backfilled"] is True
    assert settled["posted_at"] is None                      # no pre-game time entered: none shown
    assert settled["proof_url"] is None
    assert [p["id"] for p in doc["free_card"]["plays"]] == [live["pick_id"]]
    assert doc["free_card"]["plays"][0]["backfilled"] is False
    assert doc["record"]["overall"]["picks"] == 1 and doc["record"]["overall"]["record"] == "1-0-0"
    assert validate(doc, load_schema(pe.SCHEMA_PATH))[0] == []
    assert not _keys(doc) & (PRIVATE_FIELDS | {"publish_backfill"})
    # the desk's own stats keep everything
    assert desk.tracker(conn, LIVE, NOW)["summary"]["picks"] == 2


def test_schema_refuses_a_backfilled_free_play() -> None:
    schema = load_schema(pe.SCHEMA_PATH)["definitions"]["free_play"]["properties"]["backfilled"]
    assert schema == {"type": "boolean", "enum": [False]}


def test_only_manual_backfills_bypass_the_pre_game_filter(conn) -> None:
    """A pipeline pick signed after its start stays out even with the backfill flags forced on."""
    _record(conn, _pick("PK-e00000000001"))
    desk.approve(conn, "PK-e00000000001", NOW)
    db.update_pick(conn, "PK-e00000000001", backfilled=1, publish_backfill=1,
                   signoff_at=db.iso(NOW + timedelta(hours=4)))
    Ledger(conn, LIVE).settle_position("PK-e00000000001", "WIN", NOW + timedelta(hours=5))
    assert "PK-e00000000001" not in json.dumps(pe.build_public_export(conn, NOW + timedelta(hours=6)))
    # and a manual row signed after start without the backfill flag stays out too
    v = _manual(conn)
    db.update_pick(conn, v["pick_id"], signoff_at=db.iso(NOW + timedelta(hours=4)))
    assert v["pick_id"] not in json.dumps(pe.build_public_export(conn, NOW))


def test_manual_stake_is_committed_against_the_bankroll(conn) -> None:
    v = _manual(conn, units="2.5")
    led = Ledger(conn, LIVE)
    assert _journal(led, v["pick_id"]) == -2.5
    assert led.state().exposure == 2.5


def test_manual_plays_reach_the_public_export_with_source_and_bet_type(conn) -> None:
    straight = _manual(conn)
    parlay = _manual(conn, bet_type="parlay", pick="Celtics ML + Over 221.5", odds="+180",
                     event="")
    doc = pe.build_public_export(conn, NOW)
    plays = {p["id"]: p for p in doc["free_card"]["plays"]}
    assert plays[straight["pick_id"]]["source"] == "manual"
    assert plays[parlay["pick_id"]]["bet_type"] == "parlay"
    assert plays[parlay["pick_id"]]["market"] == "Parlay"
    assert plays[parlay["pick_id"]]["event"] is None and plays[parlay["pick_id"]]["pick"] == \
        "Celtics ML + Over 221.5"
    assert doc["schema_version"] == 5
    assert plays[parlay["pick_id"]]["backfilled"] is False
    assert validate(doc, load_schema(pe.SCHEMA_PATH))[0] == []
    assert not _keys(doc) & PRIVATE_FIELDS
    # a pipeline pick in the same export says where it came from too
    _record(conn, _pick("PK-b00000000001"))
    desk.approve(conn, "PK-b00000000001", NOW)
    doc = pe.build_public_export(conn, NOW)
    pipe = next(p for p in doc["free_card"]["plays"] if p["id"] == "PK-b00000000001")
    assert (pipe["source"], pipe["bet_type"]) == ("pipeline", "straight")


def test_manual_premium_stays_out_of_the_export_until_graded(conn) -> None:
    v = _manual(conn, tier="premium", bet_type="parlay", pick="A ML + B ML", odds="+250")
    assert v["pick_id"] not in json.dumps(pe.build_public_export(conn, NOW))
    after = NOW + timedelta(hours=4)
    desk.grade(conn, v["pick_id"], "win", after)
    doc = pe.build_public_export(conn, after)
    (row,) = doc["settled"]
    assert row["id"] == v["pick_id"] and row["tier"] == "premium" and row["result"] == "WIN"
    assert row["net_units"] == 3.75                          # 1.5u at +250
    assert doc["record"]["premium"]["picks"] == 1


def test_manual_pick_signed_after_start_never_exports(conn) -> None:
    """The exporter's own filter still applies to a manual row signed at or after its start."""
    v = _manual(conn)
    db.update_pick(conn, v["pick_id"], signoff_at=db.iso(NOW + timedelta(hours=3)))
    assert v["pick_id"] not in json.dumps(pe.build_public_export(conn, NOW))


def test_settler_never_touches_manual_picks(conn) -> None:
    v = _manual(conn, origin=MOCK, hours=1)
    run_mock_settlement(conn)
    after = NOW + timedelta(hours=5)                         # started, still ungraded
    closing = update_closing_lines(conn, after, mock=True)
    grading = grade_settled_games(conn, after, mock=True, mock_scores=[])
    assert closing["no_snapshot"] == 0 and closing["closes_recorded"] == 0
    assert not any(grading.values())                         # not even counted as unmatched
    row = db.get_pick(conn, v["pick_id"])
    assert row["result"] == "UNSETTLED" and row["closing_american"] is None


def test_undo_and_reapprove_a_manual_pick_keeps_its_writeup(conn) -> None:
    v = _manual(conn)
    pid = v["pick_id"]
    u = desk.undo(conn, pid, NOW)
    assert u["hitl_status"] == HITL_PENDING and u["writeup"] == "Boston at home, rested."
    a = desk.approve(conn, pid, NOW, tier="premium")        # no +EV filter for his own play
    assert a["signed"] and a["tier"] == "PREMIUM" and a["writeup"] == "Boston at home, rested."
    desk.change_units(conn, pid, 4, NOW)                     # manual cap is 10u, not 2u
    assert db.get_pick(conn, pid)["kelly_units"] == 4.0


# ==========================================================================
# Manual grading
# ==========================================================================
def test_grade_only_void_before_the_game(conn) -> None:
    v = _manual(conn)
    pid = v["pick_id"]
    for result in ("win", "loss", "push"):
        with pytest.raises(desk.DeskError, match="only Void"):
            desk.grade(conn, pid, result, NOW)
    g = desk.grade(conn, pid, "void", NOW)
    assert g["result"] == "CANCELLED" and g["net_units"] == 0.0
    with pytest.raises(desk.DeskError, match="already settled"):
        desk.grade(conn, pid, "win", NOW + timedelta(hours=4))


@pytest.mark.parametrize("result,stored,net", [
    ("win", "WIN", 1.3636), ("loss", "LOSS", -1.5), ("push", "PUSH", 0.0), ("VOID", "CANCELLED", 0.0)])
def test_grade_after_start_sets_result_and_units(conn, result, stored, net) -> None:
    v = _manual(conn)
    after = NOW + timedelta(hours=5)
    g = desk.grade(conn, v["pick_id"], result, after)
    assert g["result"] == stored and g["net_units"] == pytest.approx(net, abs=1e-3)
    assert g["settled_at"] == db.iso(after)
    tr = desk.tracker(conn, LIVE, after)
    assert tr["by_source"]["manual"]["picks"] == 1 and tr["by_source"]["pipeline"]["picks"] == 0
    assert tr["by_bet_type"]["straight"]["picks"] == 1


def test_grade_refused_for_pipeline_unsigned_and_bad_results(conn) -> None:
    _record(conn, _pick("PK-c00000000001"))
    desk.approve(conn, "PK-c00000000001", NOW)
    with pytest.raises(desk.DeskError, match="pipeline pick"):
        desk.grade(conn, "PK-c00000000001", "win", NOW + timedelta(hours=5))
    v = _manual(conn)
    with pytest.raises(desk.DeskError, match="win, loss, push or void") as exc:
        desk.grade(conn, v["pick_id"], "half-win", NOW + timedelta(hours=5))
    assert exc.value.status == 400
    desk.undo(conn, v["pick_id"], NOW)
    with pytest.raises(desk.DeskError, match="isn't signed off"):
        desk.grade(conn, v["pick_id"], "win", NOW + timedelta(hours=5))


# ==========================================================================
# Schema migration
# ==========================================================================
def test_ledger_without_manual_market_is_rebuilt(tmp_path) -> None:
    path = tmp_path / "old.db"
    old = sqlite3.connect(path)
    old.executescript(db._ledger_ddl().replace(", 'manual'", ""))
    old.execute("INSERT INTO ledger_picks (pick_id, created_at, event_id, market_type, selection,"
                " offered_american, offered_decimal, origin) VALUES ('PK-d00000000001',"
                " '2026-11-01T00:00:00Z', 'ev', 'h2h', 'Celtics', 110, 2.1, 'LIVE')")
    old.commit()
    old.close()
    conn = db.connect(path)
    try:
        row = db.get_pick(conn, "PK-d00000000001")
        assert row["source"] == "pipeline" and row["bet_type"] == "straight"
        v = _manual(conn)
        assert db.get_pick(conn, v["pick_id"])["market_type"] == "manual"
    finally:
        conn.close()


# ==========================================================================
# HTTP
# ==========================================================================
@pytest.fixture
def server(tmp_path):
    app = web_server.DeskApp(db_path=tmp_path / "takeover.db",
                             settings_path=tmp_path / "web_desk.json",
                             lock_path=tmp_path / ".lock", discord_dir=tmp_path / "drops",
                             runner=lambda a: (0, "ok"), public_dir=tmp_path / "public")
    web_server.save_settings(app.settings_path, {"mode": "live"})
    srv = web_server.make_server(app, "127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield app, f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


def _post(url: str, body: dict | None = None) -> tuple[int, dict]:
    req = urllib.request.Request(url, data=json.dumps(body or {}).encode(), method="POST",
                                 headers={"X-Breeze-Desk": "1"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


def test_http_manual_units_and_grade(server, tmp_path) -> None:
    app, base = server
    start = db.iso(db.utcnow() + timedelta(hours=2))
    form = {"sport": "NFL", "bet_type": "parlay", "pick": "Chiefs ML + Bills -2.5",
            "book": "DraftKings", "odds": "+260", "units": 1, "starts_at": start, "tier": "free"}
    status, out = _post(f"{base}/api/picks/manual", form)
    assert status == 200 and out["pick"]["bet_type"] == "parlay"
    pid = out["pick"]["pick_id"]
    public = json.loads((tmp_path / "public" / "data.json").read_text(encoding="utf-8"))
    assert [p["id"] for p in public["free_card"]["plays"]] == [pid]

    status, out = _post(f"{base}/api/picks/{pid}/units", {"units": 0.75})
    assert status == 200 and out["pick"]["units"] == 0.75
    public = json.loads((tmp_path / "public" / "data.json").read_text(encoding="utf-8"))
    assert public["free_card"]["plays"][0]["units"] == 0.75
    assert "(0.75u)" in Path(out["drop_paths"]["FREE"]).read_text(encoding="utf-8")

    status, out = _post(f"{base}/api/picks/{pid}/grade", {"result": "win"})
    assert status == 409 and "only Void" in out["error"]
    status, out = _post(f"{base}/api/picks/{pid}/grade", {"result": "void"})
    assert status == 200 and out["pick"]["result"] == "CANCELLED"

    past = db.iso(db.utcnow() - timedelta(days=2))
    status, out = _post(f"{base}/api/picks/manual",
                        {**form, "starts_at": past, "result": "loss", "publish": "on"})
    assert status == 200 and out["pick"]["backfilled"] and out["pick"]["result"] == "LOSS"
    public = json.loads((tmp_path / "public" / "data.json").read_text(encoding="utf-8"))
    # both settle within the same second, so compare without relying on the tie order
    assert {p["id"]: p["backfilled"] for p in public["settled"]} == {
        out["pick"]["pick_id"]: True, pid: False}
    status, out = _post(f"{base}/api/picks/manual", {**form, "starts_at": past, "result": "win"})
    assert status == 200 and not out["pick"]["publish_backfill"]
    public = json.loads((tmp_path / "public" / "data.json").read_text(encoding="utf-8"))
    assert out["pick"]["pick_id"] not in json.dumps(public)
    status, out = _post(f"{base}/api/picks/{pid}/units", {"units": "lots"})
    assert status == 400 and "must be a number" in out["error"]


def test_http_units_on_graded_picks_rewrite_the_public_export(server, tmp_path) -> None:
    """Saving units on a graded pick redoes its net and every total the public site shows."""
    app, base = server
    start = db.utcnow() - timedelta(days=1)
    c = app.connect()
    try:
        led = Ledger(c, LIVE)
        for pid, american in (("PK-a0000000001a", 150), ("PK-a0000000001b", -120)):
            assert led.record_position(_pick(pid, offered_american=american, fair_prob=0.6,
                                             commence_time=db.iso(start)))
        desk.approve(c, "PK-a0000000001a", start - timedelta(hours=2), tier="free")
        desk.approve(c, "PK-a0000000001b", start - timedelta(hours=2), tier="premium")
        led.settle_position("PK-a0000000001a", "WIN", start + timedelta(hours=3))
        led.settle_position("PK-a0000000001b", "LOSS", start + timedelta(hours=3))
    finally:
        c.close()

    def public() -> dict:
        return json.loads((tmp_path / "public" / "data.json").read_text(encoding="utf-8"))

    status, out = _post(f"{base}/api/picks/PK-a0000000001a/units", {"units": 2})
    assert status == 200 and out["pick"]["net_units"] == pytest.approx(3.0)
    status, out = _post(f"{base}/api/picks/PK-a0000000001b/units", {"units": 0.5})
    assert status == 200 and out["pick"]["net_units"] == pytest.approx(-0.5)
    doc = public()
    assert validate(doc, load_schema(pe.SCHEMA_PATH))[0] == []
    assert doc["schema_version"] == pe.SCHEMA_VERSION == 5         # no schema bump needed
    rows = {p["id"]: p for p in doc["settled"]}
    assert (rows["PK-a0000000001a"]["units"], rows["PK-a0000000001a"]["net_units"]) == (2.0, 3.0)
    assert (rows["PK-a0000000001b"]["units"], rows["PK-a0000000001b"]["net_units"]) == (0.5, -0.5)
    rec = doc["record"]
    assert (rec["overall"]["net_units"], rec["overall"]["risked_units"],
            rec["overall"]["roi_percent"]) == (2.5, 2.5, 100.0)
    assert (rec["free"]["net_units"], rec["free"]["roi_percent"]) == (3.0, 150.0)
    assert (rec["premium"]["net_units"], rec["premium"]["roi_percent"]) == (-0.5, -100.0)

    for bad in (0, -1, "two"):
        status, out = _post(f"{base}/api/picks/PK-a0000000001a/units", {"units": bad})
        assert status == 400 and "must be" in out["error"]
    assert public()["record"] == rec                             # a refused edit changes nothing


# ==========================================================================
# Deleting a backfill and switching it on / off the public site
# ==========================================================================
def test_delete_settled_backfill_restores_the_bankroll_and_stats(conn) -> None:
    led = Ledger(conn, LIVE)
    before = led.state()
    v = _manual(conn, hours=-20, result="win", publish="on")
    assert led.state().cash != before.cash
    gone = desk.delete_backfill(conn, v["pick_id"], NOW)
    assert gone["deleted"] and gone["pick_id"] == v["pick_id"]
    assert db.get_pick(conn, v["pick_id"]) is None
    after = led.state()
    assert (after.cash, after.realized_pnl, after.exposure) == (before.cash, before.realized_pnl,
                                                                before.exposure)
    assert _journal(led, v["pick_id"]) == 0.0                # committed, paid out, reversed
    assert [j["kind"] for j in led.journal(v["pick_id"])][-1] == "BACKFILL_DELETED"
    assert desk.tracker(conn, LIVE, NOW)["summary"]["picks"] == 0
    assert v["pick_id"] not in json.dumps(pe.build_public_export(conn, NOW))


def test_delete_open_backfill_releases_its_stake(conn) -> None:
    led = Ledger(conn, LIVE)
    v = _manual(conn, hours=-1)
    assert led.state().exposure == 1.5
    desk.delete_backfill(conn, v["pick_id"], NOW)
    assert led.state().exposure == 0.0 and _journal(led, v["pick_id"]) == 0.0


def test_delete_refused_for_every_pick_that_is_not_a_backfill(conn) -> None:
    _record(conn, _pick("PK-f00000000001"), _pick("PK-f00000000002"))
    desk.approve(conn, "PK-f00000000001", NOW)
    live_manual = _manual(conn)                               # logged before its game
    Ledger(conn, LIVE).settle_position("PK-f00000000002", "WIN", NOW + timedelta(hours=5))
    graded_live = _manual(conn, pick="Graded live")
    desk.grade(conn, graded_live["pick_id"], "loss", NOW + timedelta(hours=5))
    later = NOW + timedelta(hours=6)                          # every game has started
    for pid in ("PK-f00000000001", "PK-f00000000002", live_manual["pick_id"],
                graded_live["pick_id"]):
        with pytest.raises(desk.DeskError, match="only backfills can be deleted") as exc:
            desk.delete_backfill(conn, pid, later)
        assert exc.value.status == 409
        assert db.get_pick(conn, pid) is not None
    with pytest.raises(desk.DeskError) as exc:
        desk.delete_backfill(conn, "PK-ffffffffffff", NOW)
    assert exc.value.status == 404


def test_toggle_backfill_on_and_off_the_public_site(conn) -> None:
    v = _manual(conn, hours=-20, result="loss")
    pid = v["pick_id"]
    assert pid not in json.dumps(pe.build_public_export(conn, NOW))
    on = desk.set_public(conn, pid, True, NOW)
    assert on["publish_backfill"] and "public site as Backfilled" in on["reason"]
    doc = pe.build_public_export(conn, NOW)
    assert [(p["id"], p["backfilled"]) for p in doc["settled"]] == [(pid, True)]
    assert doc["record"]["overall"]["record"] == "0-1-0"
    off = desk.set_public(conn, pid, "false", NOW)
    assert not off["publish_backfill"]
    doc = pe.build_public_export(conn, NOW)
    assert pid not in json.dumps(doc) and doc["record"]["overall"]["picks"] == 0
    assert desk.tracker(conn, LIVE, NOW)["summary"]["picks"] == 1      # the desk keeps it


def test_toggle_refused_for_picks_that_are_not_backfills(conn) -> None:
    _record(conn, _pick("PK-f00000000003"))
    desk.approve(conn, "PK-f00000000003", NOW)
    live_manual = _manual(conn)
    for pid in ("PK-f00000000003", live_manual["pick_id"]):
        with pytest.raises(desk.DeskError, match="only backfills can be moved"):
            desk.set_public(conn, pid, True, NOW)
        assert db.get_pick(conn, pid)["publish_backfill"] == 0


def test_http_backfill_toggle_and_delete_refresh_the_public_export(server, tmp_path) -> None:
    app, base = server
    past = db.iso(db.utcnow() - timedelta(days=3))
    form = {"sport": "NBA", "bet_type": "straight", "pick": "Knicks -3.5", "book": "FanDuel",
            "odds": "-110", "units": 1, "starts_at": past, "tier": "free", "result": "win"}
    status, out = _post(f"{base}/api/picks/manual", form)
    assert status == 200 and not out["pick"]["publish_backfill"]
    pid = out["pick"]["pick_id"]
    public = tmp_path / "public" / "data.json"
    assert pid not in public.read_text(encoding="utf-8")

    status, out = _post(f"{base}/api/picks/{pid}/public", {"publish": True})
    assert status == 200 and out["pick"]["publish_backfill"]
    assert json.loads(public.read_text(encoding="utf-8"))["settled"][0]["id"] == pid

    status, out = _post(f"{base}/api/picks/{pid}/delete", {})
    assert status == 400 and "confirm" in out["error"]
    assert pid in public.read_text(encoding="utf-8")
    status, out = _post(f"{base}/api/picks/{pid}/delete", {"confirm": True})
    assert status == 200 and out["pick"]["deleted"]
    assert pid not in public.read_text(encoding="utf-8")
    status, out = _post(f"{base}/api/picks/{pid}/delete", {"confirm": True})
    assert status == 404

    live = {**form, "starts_at": db.iso(db.utcnow() + timedelta(hours=2))}
    live.pop("result")
    status, out = _post(f"{base}/api/picks/manual", live)
    status, out = _post(f"{base}/api/picks/{out['pick']['pick_id']}/delete", {"confirm": True})
    assert status == 409 and "only backfills" in out["error"]


# ==========================================================================
# A backfill's pre-game punched-in time, and the record's order
# ==========================================================================
PROOF = "https://discord.com/channels/111/222/333"


def test_backfill_with_a_pre_game_punch_time_and_proof(conn) -> None:
    start = NOW - timedelta(hours=20)
    punched = db.iso(start - timedelta(hours=2))
    v = _manual(conn, hours=-20, result="win", publish="on", punched_at=punched, proof_url=PROOF)
    row = db.get_pick(conn, v["pick_id"])
    assert row["backfilled"] == 1 and row["punched_at"] == punched and row["proof_url"] == PROOF
    assert row["signoff_at"] == db.iso(NOW)                  # the real logging time is kept
    assert v["punched_at"] == punched and v["proof_url"] == PROOF
    (s,) = pe.build_public_export(conn, NOW)["settled"]
    assert s["backfilled"] is True and s["posted_at"] == punched and s["proof_url"] == PROOF
    assert s["posted_at"] < s["starts_at"]
    assert validate(pe.build_public_export(conn, NOW), load_schema(pe.SCHEMA_PATH))[0] == []


@pytest.mark.parametrize("offset", [timedelta(0), timedelta(minutes=1), timedelta(hours=30)])
def test_punch_time_must_be_before_the_game(conn, offset) -> None:
    start = NOW - timedelta(hours=20)
    with pytest.raises(desk.DeskError, match="before the game started") as exc:
        _manual(conn, hours=-20, punched_at=db.iso(start + offset))
    assert exc.value.status == 400 and db.count_picks(conn) == 0


@pytest.mark.parametrize("url", ["http://discord.com/channels/1/2/3",
                                 "https://evil.com/channels/1/2/3",
                                 "https://discord.com.evil.com/channels/1",
                                 "javascript:alert(1)",
                                 "https://discord.com/invite/abc",
                                 "https://u:p@discord.com/channels/1"])
def test_proof_url_must_be_a_discord_message_link(conn, url) -> None:
    with pytest.raises(desk.DeskError, match="Discord URL must be") as exc:
        _manual(conn, hours=-20, proof_url=url)
    assert exc.value.status == 400


def test_punch_time_refused_on_a_play_logged_before_its_game(conn) -> None:
    with pytest.raises(desk.DeskError, match="only for a play logged after"):
        _manual(conn, punched_at=db.iso(NOW + timedelta(hours=1)))
    with pytest.raises(desk.DeskError, match="only for a play logged after"):
        _manual(conn, proof_url=PROOF)
    assert db.count_picks(conn) == 0


def test_edit_an_existing_backfills_punch_time(conn) -> None:
    v = _manual(conn, hours=-20, result="loss", publish="on")
    pid, start = v["pick_id"], NOW - timedelta(hours=20)
    assert pe.build_public_export(conn, NOW)["settled"][0]["posted_at"] is None
    first = db.iso(start - timedelta(hours=3))
    e = desk.set_punch(conn, pid, first, PROOF, NOW)
    assert e["punched_at"] == first and e["proof_url"] == PROOF and e["backfilled"]
    s = pe.build_public_export(conn, NOW)["settled"][0]
    assert (s["posted_at"], s["proof_url"], s["backfilled"]) == (first, PROOF, True)
    with pytest.raises(desk.DeskError, match="before the game started"):
        desk.set_punch(conn, pid, db.iso(start), None, NOW)
    assert db.get_pick(conn, pid)["punched_at"] == first      # a refused edit changes nothing
    second = db.iso(start - timedelta(minutes=5))
    desk.set_punch(conn, pid, second, None, NOW)
    s = pe.build_public_export(conn, NOW)["settled"][0]
    assert s["posted_at"] == second and s["proof_url"] is None
    desk.set_punch(conn, pid, None, None, NOW)                 # cleared: back to BACKFILLED
    assert pe.build_public_export(conn, NOW)["settled"][0]["posted_at"] is None
    desk.set_public(conn, pid, False, NOW)                     # toggle and delete still work
    assert pid not in json.dumps(pe.build_public_export(conn, NOW))
    desk.delete_backfill(conn, pid, NOW)
    assert db.get_pick(conn, pid) is None


def test_punch_edit_refused_for_picks_that_are_not_backfills(conn) -> None:
    _record(conn, _pick("PK-g00000000001"))
    desk.approve(conn, "PK-g00000000001", NOW)
    live = _manual(conn)
    for pid in ("PK-g00000000001", live["pick_id"]):
        with pytest.raises(desk.DeskError, match="only backfills") as exc:
            desk.set_punch(conn, pid, db.iso(NOW - timedelta(days=1)), None, NOW)
        assert exc.value.status == 409
        assert db.get_pick(conn, pid)["punched_at"] is None


def test_every_public_posted_at_is_before_its_game(conn) -> None:
    _manual(conn, hours=-30, result="win", publish="on")
    _manual(conn, hours=-40, result="loss", publish="on",
            punched_at=db.iso(NOW - timedelta(hours=41)))
    live = _manual(conn, hours=1)
    desk.grade(conn, live["pick_id"], "win", NOW + timedelta(hours=3))
    doc = pe.build_public_export(conn, NOW + timedelta(hours=3))
    assert len(doc["settled"]) == 3
    for s in doc["settled"]:
        assert s["posted_at"] is None or s["posted_at"] < s["starts_at"]


def test_settled_record_is_ordered_by_game_start(conn) -> None:
    """A backfill logged today for last week lands at last week, not at the top."""
    _record(conn, _pick("PK-ab0000000001", hours=-50), _pick("PK-ab0000000002", hours=-26))
    for pid, hours in (("PK-ab0000000001", -50), ("PK-ab0000000002", -26)):
        db.update_pick(conn, pid, hitl_status=HITL_APPROVED, signoff_by="Captain HZ",
                       signoff_at=db.iso(NOW + timedelta(hours=hours - 1)), tier="FREE")
        Ledger(conn, LIVE).settle_position(pid, "WIN", NOW + timedelta(hours=hours + 3))
    old = _manual(conn, hours=-24 * 7, result="win", publish="on", pick="Last week ML")
    recent = _manual(conn, hours=-2, result="loss", publish="on", pick="Two hours ago ML")
    doc = pe.build_public_export(conn, NOW)
    order = [s["id"] for s in doc["settled"]]
    assert order == [recent["pick_id"], "PK-ab0000000002", "PK-ab0000000001", old["pick_id"]]
    rec = doc["record"]
    assert rec["first_settled_at"] == min(s["settled_at"] for s in doc["settled"])
    assert rec["last_settled_at"] == max(s["settled_at"] for s in doc["settled"])
    tr = desk.tracker(conn, LIVE, NOW)
    assert [v["pick_id"] for v in tr["settled"]] == order      # the desk's list matches
    curve = [c["pick_id"] for c in tr["curve"]]                 # the curve keeps settlement order
    assert curve.index("PK-ab0000000001") < curve.index(old["pick_id"])


def test_http_punch_route(server, tmp_path) -> None:
    app, base = server
    start = db.utcnow() - timedelta(days=2)
    form = {"sport": "NBA", "bet_type": "straight", "pick": "Knicks -3.5", "book": "FanDuel",
            "odds": "-110", "units": 1, "starts_at": db.iso(start), "tier": "free",
            "result": "win", "publish": True}
    status, out = _post(f"{base}/api/picks/manual", form)
    pid = out["pick"]["pick_id"]
    punched = db.iso(start - timedelta(hours=1))
    status, out = _post(f"{base}/api/picks/{pid}/punch", {"punched_at": punched, "proof_url": PROOF})
    assert status == 200 and out["pick"]["punched_at"] == punched
    public = json.loads((tmp_path / "public" / "data.json").read_text(encoding="utf-8"))
    assert (public["settled"][0]["posted_at"], public["settled"][0]["proof_url"]) == (punched, PROOF)
    status, out = _post(f"{base}/api/picks/{pid}/punch", {"punched_at": db.iso(start)})
    assert status == 400 and "before the game" in out["error"]
