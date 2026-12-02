"""Game-time sign-off gate and the public export (public_export/data.json).

Covers: approvals and undo close at game time (desk, CLI, HTTP, approve-all);
the exporter's hard filter (signed off strictly before game time); that pending,
declined, unsigned, MOCK and open premium picks can never reach the JSON (by id,
by field name, and over a randomized ledger); the schema guard; and the
automatic triggers. Everything lives in tmp_path; the real public_export/ is
never touched.
Run: python -m pytest tests/test_public_export.py -v
"""

from __future__ import annotations

import json
import random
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

import run_pipeline  # noqa: E402
import web_server  # noqa: E402
from src.core import database as db  # noqa: E402
from src.core.engine import HITL_APPROVED, HITL_DECLINED, HITL_PENDING  # noqa: E402
from src.core.ledger import Ledger  # noqa: E402
from src.core.schema_validator import load_schema, validate  # noqa: E402
from src.web import desk  # noqa: E402
from src.web import public_export as pe  # noqa: E402

NOW = datetime(2026, 11, 14, 12, 0).astimezone()
LIVE, MOCK = db.ORIGIN_LIVE, db.ORIGIN_MOCK

# Field names that must never appear anywhere in the public document.
PRIVATE_FIELDS = {"fair_prob", "model_prob", "ev_percent", "kelly_units", "hitl_status",
                  "hitl_reason", "signoff_hash", "signoff_by", "analysis", "writeup_source",
                  "dispatched_at", "dispatch_ref", "origin", "benchmark_source",
                  "benchmark_american", "kalshi_mid_prob", "closing_fair_prob", "payout_units",
                  "tier_set_at", "created_at", "event_id", "discord_writeup"}


@pytest.fixture
def conn(tmp_path):
    c = db.connect(tmp_path / "takeover.db")
    yield c
    c.close()


def _pick(pick_id: str, *, event: str | None = None, hours: float = 3.0,
          start: datetime = NOW, origin: str = LIVE, selection: str = "Boston Celtics",
          **kw) -> dict:
    p = {"pick_id": pick_id, "commence_time": db.iso(start + timedelta(hours=hours)),
         "sport": "basketball_nba", "event_id": event or f"ev-{pick_id}",
         "event_name": "Boston Celtics @ Milwaukee Bucks", "market_type": "spreads",
         "selection": selection, "line_point": -3.5, "bookmaker": "DraftKings",
         "offered_american": 105, "fair_prob": 0.55, "ev_percent": 12.75, "kelly_units": 1.0,
         "hitl_status": HITL_PENDING, "hitl_reason": "secret model note", "origin": origin}
    p.update(kw)
    return p


def _record(conn, *picks, origin: str = LIVE) -> Ledger:
    led = Ledger(conn, origin)
    for p in picks:
        assert led.record_position(p)
    return led


def _keys(node) -> set[str]:
    if isinstance(node, dict):
        return set(node) | {k for v in node.values() for k in _keys(v)}
    if isinstance(node, list):
        return {k for v in node for k in _keys(v)}
    return set()


def _ids(doc: dict) -> tuple[set[str], set[str]]:
    return ({p["id"] for p in doc["free_card"]["plays"]}, {p["id"] for p in doc["settled"]})


# ==========================================================================
# Sign-off closes at game time
# ==========================================================================
def test_approve_refused_once_the_game_starts(conn) -> None:
    _record(conn, _pick("PK-a0000000a001", hours=1), _pick("PK-a0000000a002", hours=1))
    with pytest.raises(desk.DeskError, match="game has started") as late:
        desk.approve(conn, "PK-a0000000a001", now=NOW + timedelta(hours=2))
    assert late.value.status == 409
    with pytest.raises(desk.DeskError, match="game has started"):              # now == start
        desk.approve(conn, "PK-a0000000a002", now=NOW + timedelta(hours=1))
    for pid in ("PK-a0000000a001", "PK-a0000000a002"):
        row = db.get_pick(conn, pid)
        assert (row["hitl_status"], row["signoff_at"], row["tier"]) == (HITL_PENDING, None, None)
    # One second before game time is still fine.
    v = desk.approve(conn, "PK-a0000000a002", now=NOW + timedelta(hours=1, seconds=-1))
    assert v["signed"]


def test_started_unsigned_pick_view_and_premium_path_also_refused(conn) -> None:
    _record(conn, _pick("PK-a0000000a003", hours=1))
    after = NOW + timedelta(hours=2)
    with pytest.raises(desk.DeskError, match="game has started"):
        desk.approve(conn, "PK-a0000000a003", now=after, tier="premium")
    assert desk.pick_view(db.get_pick(conn, "PK-a0000000a003"), after)["started"]


def test_approve_all_skips_started_games(conn) -> None:
    _record(conn, _pick("PK-a0000000a004", hours=0.5), _pick("PK-a0000000a005", hours=3))
    out = desk.approve_all_qualified(conn, LIVE, NOW + timedelta(hours=1))
    assert [v["pick_id"] for v in out["approved"]] == ["PK-a0000000a005"]
    assert out["skipped"] == [{"pick_id": "PK-a0000000a004", "reason": out["skipped"][0]["reason"]}]
    assert "game has started" in out["skipped"][0]["reason"]


def test_signed_pick_cannot_be_undone_after_start_but_declined_can(conn) -> None:
    _record(conn, _pick("PK-a0000000a006", hours=1), _pick("PK-a0000000a007", hours=1))
    desk.approve(conn, "PK-a0000000a006", now=NOW)
    desk.decline(conn, "PK-a0000000a007", now=NOW)
    after = NOW + timedelta(hours=2)
    assert not desk.pick_view(db.get_pick(conn, "PK-a0000000a006"), after)["undoable"]
    with pytest.raises(desk.DeskError, match="part of the record"):
        desk.undo(conn, "PK-a0000000a006", now=after)
    assert db.get_pick(conn, "PK-a0000000a006")["hitl_status"] == HITL_APPROVED
    assert desk.undo(conn, "PK-a0000000a007", now=after)["hitl_status"] == HITL_PENDING


def test_cli_approve_and_undo_refused_after_start(conn, tmp_path, capsys) -> None:
    started = datetime.now().astimezone() - timedelta(hours=1)        # real clock: started
    _record(conn, _pick("PK-a0000000a008", start=started, hours=0))
    path = str(tmp_path / "takeover.db")
    assert run_pipeline.main(["--approve", "PK-a0000000a008", "--db", path]) == 1
    assert "game has started" in capsys.readouterr().err
    assert db.get_pick(conn, "PK-a0000000a008")["signoff_at"] is None


# ==========================================================================
# The export: contents and the hard filter
# ==========================================================================
@pytest.fixture
def ledger_mix(conn):
    """A LIVE ledger with every kind of row the export must and must not show."""
    led = _record(conn,
                  _pick("PK-f00000000001"),                              # free, open: SHOWN
                  _pick("PK-f00000000002"),                              # premium, open: hidden
                  _pick("PK-f00000000003"),                              # pending: hidden
                  _pick("PK-f00000000004"),                              # declined: hidden
                  _pick("PK-f00000000005", hitl_status=HITL_APPROVED),   # auto-approved, unsigned
                  _pick("PK-f00000000006"),                              # free, settled WIN
                  _pick("PK-f00000000007"),                              # premium, settled LOSS
                  _pick("PK-f00000000008"),                              # late sign-off, settled
                  _pick("PK-f00000000009", hours=50))                    # free, a later day
    _record(conn, _pick("PK-f0000000000a", origin=MOCK), origin=MOCK)   # MOCK free: hidden
    for pid in ("PK-f00000000001", "PK-f00000000006", "PK-f00000000008", "PK-f00000000009"):
        desk.approve(conn, pid, now=NOW)
    for pid in ("PK-f00000000002", "PK-f00000000007"):
        desk.approve(conn, pid, now=NOW, tier="premium")
    desk.approve(conn, "PK-f0000000000a", now=NOW)
    desk.decline(conn, "PK-f00000000004", now=NOW)
    db.update_pick(conn, "PK-f00000000001",
                   discord_writeup="Celtics in a bounce-back spot. @everyone")
    db.update_pick(conn, "PK-f00000000006", clv_percent=2.5, closing_american=-110)
    db.update_pick(conn, "PK-f00000000007", clv_percent=-1.25)
    # A row from before the gate: signed off after its game started.
    late = db.get_pick(conn, "PK-f00000000008")
    db.update_pick(conn, "PK-f00000000008",
                   signoff_at=db.iso(db.parse_ts(late["commence_time"]) + timedelta(minutes=10)))
    led.settle_position("PK-f00000000006", "WIN")
    led.settle_position("PK-f00000000007", "LOSS")
    led.settle_position("PK-f00000000008", "LOSS")
    return conn


def test_export_shows_only_free_plays_and_the_clean_record(ledger_mix) -> None:
    doc = pe.build_public_export(ledger_mix, NOW)
    free_ids, settled_ids = _ids(doc)
    assert free_ids == {"PK-f00000000001", "PK-f00000000009"}
    assert settled_ids == {"PK-f00000000006", "PK-f00000000007"}
    play = next(p for p in doc["free_card"]["plays"] if p["id"] == "PK-f00000000001")
    assert play["tier"] == "free" and play["pick"] == "Boston Celtics -3.5"
    assert play["writeup"] == "Celtics in a bounce-back spot."            # no @everyone
    assert play["posted_at"] < play["starts_at"]
    r = doc["record"]
    assert (r["overall"]["record"], r["overall"]["picks"]) == ("1-1-0", 2)
    assert (r["free"]["record"], r["premium"]["record"]) == ("1-0-0", "0-1-0")
    by_id = {p["id"]: p for p in doc["settled"]}
    assert by_id["PK-f00000000006"]["result"] == "WIN"
    # the ledger still holds a closing price and CLV on these rows; none of it is published
    assert "clv" not in json.dumps(doc).lower() and "closing" not in json.dumps(doc).lower()
    assert by_id["PK-f00000000007"]["tier"] == "premium"                 # settled premium: OK
    assert doc["brand"]["tagline"].startswith("Built and run by an AI agent team")


def test_private_and_premium_open_data_never_appears(ledger_mix) -> None:
    doc = pe.build_public_export(ledger_mix, NOW)
    text = json.dumps(doc)
    for hidden in ("PK-f00000000002", "PK-f00000000003", "PK-f00000000004", "PK-f00000000005",
                   "PK-f00000000008", "PK-f0000000000a"):
        assert hidden not in text, hidden
    assert not _keys(doc) & PRIVATE_FIELDS
    assert "secret model note" not in text and "@everyone" not in text


def test_hard_filter_requires_signoff_strictly_before_start() -> None:
    base = {"origin": LIVE, "hitl_status": HITL_APPROVED, "signoff_by": "Desk Review",
            "commence_time": "2026-11-14T20:00:00Z"}
    assert pe.is_public({**base, "signoff_at": "2026-11-14T19:59:59Z"})
    assert not pe.is_public({**base, "signoff_at": "2026-11-14T20:00:00Z"})   # at tip-off
    assert not pe.is_public({**base, "signoff_at": "2026-11-14T20:05:00Z"})
    assert not pe.is_public({**base, "signoff_at": "2026-11-14T19:00:00Z", "commence_time": None})
    assert not pe.is_public({**base, "signoff_at": "2026-11-14T19:00:00Z", "origin": MOCK})
    assert not pe.is_public({**base, "signoff_at": "2026-11-14T19:00:00Z", "signoff_by": "Bot"})
    assert not pe.is_public({**base, "signoff_at": "2026-11-14T19:00:00Z",
                             "hitl_status": HITL_DECLINED})


def test_export_matches_the_published_schema(ledger_mix) -> None:
    doc = pe.build_public_export(ledger_mix, NOW)
    errors, _ = validate(doc, load_schema(pe.SCHEMA_PATH))
    assert errors == []
    empty = pe.build_public_export(db.connect(Path(ledger_mix.execute(
        "PRAGMA database_list").fetchone()[2]).with_name("empty.db")), NOW)
    assert empty["free_card"]["plays"] == [] and empty["settled"] == []
    assert empty["record"]["overall"]["roi_percent"] is None
    assert empty["record"]["first_settled_at"] is None


@pytest.mark.parametrize("seed", range(5))
def test_randomized_ledgers_never_leak(tmp_path, seed) -> None:
    """Any mix of statuses, tiers, results, origins and times: only public rows get out."""
    rng = random.Random(seed)
    c = db.connect(tmp_path / f"fuzz{seed}.db")
    rows = []
    for i in range(150):
        start = NOW + timedelta(hours=rng.uniform(-72, 72))
        signed = rng.random() < 0.7
        result = rng.choice(["UNSETTLED", "UNSETTLED", "WIN", "LOSS", "PUSH", "CANCELLED",
                             "RULE_VIOLATION"])
        p = {"pick_id": f"PK-{seed:02x}{i:010x}", "created_at": db.iso(start - timedelta(days=1)),
             "commence_time": db.iso(start), "sport": "basketball_nba", "event_id": f"e{i}",
             "event_name": "A @ B", "market_type": "h2h", "selection": "Team", "bookmaker": "Book",
             "offered_american": 120, "offered_decimal": 2.2, "kelly_units": 1.0,
             "fair_prob": 0.5, "ev_percent": 10.0, "hitl_reason": "private",
             "hitl_status": rng.choice([HITL_APPROVED, HITL_APPROVED, HITL_PENDING,
                                        HITL_DECLINED, "REJECTED"]),
             "origin": rng.choice([LIVE, LIVE, MOCK, db.ORIGIN_SEED]),
             "tier": rng.choice(["FREE", "PREMIUM", None]),
             "signoff_by": "Desk Review" if signed else None,
             "signoff_at": db.iso(start + timedelta(minutes=rng.uniform(-600, 120)))
             if signed else None,
             "result": result,
             "settled_at": None if result == "UNSETTLED" else db.iso(start + timedelta(hours=3)),
             "net_units": None if result == "UNSETTLED" else rng.uniform(-1, 1.2),
             "clv_percent": rng.choice([None, rng.uniform(-5, 5)])}
        db.insert_pick(c, p)
        rows.append(p)
    doc = pe.build_public_export(c, NOW)
    c.close()
    by_id = {r["pick_id"]: r for r in rows}
    free_ids, settled_ids = _ids(doc)
    for pid in free_ids | settled_ids:
        r = by_id[pid]
        assert r["origin"] == LIVE and r["hitl_status"] == HITL_APPROVED
        assert r["signoff_at"] < r["commence_time"]
    for pid in free_ids:
        assert by_id[pid]["result"] == "UNSETTLED" and (by_id[pid]["tier"] or "FREE") == "FREE"
    for pid in settled_ids:
        assert by_id[pid]["result"] in ("WIN", "LOSS", "PUSH", "CANCELLED")
    text = json.dumps(doc)
    for r in rows:
        hidden = (r["hitl_status"] != HITL_APPROVED or r["origin"] != LIVE
                  or not r["signoff_at"]
                  or (r["result"] == "UNSETTLED" and r["tier"] == "PREMIUM"))
        if hidden:
            assert r["pick_id"] not in text
    assert not _keys(doc) & PRIVATE_FIELDS


# ==========================================================================
# The schema guard: a bad document is never written
# ==========================================================================
def test_guard_rejects_premium_in_the_free_card_and_unknown_fields(ledger_mix) -> None:
    doc = pe.build_public_export(ledger_mix, NOW)
    bad = json.loads(json.dumps(doc))
    bad["free_card"]["plays"][0]["tier"] = "premium"
    with pytest.raises(pe.PublicExportError):
        pe.check_public_export(bad)
    bad = json.loads(json.dumps(doc))
    bad["settled"][0]["ev_percent"] = 9.9
    with pytest.raises(pe.PublicExportError):
        pe.check_public_export(bad)
    bad = json.loads(json.dumps(doc))
    bad["pending"] = []
    with pytest.raises(pe.PublicExportError):
        pe.check_public_export(bad)


def test_failed_check_writes_nothing(ledger_mix, tmp_path, monkeypatch) -> None:
    out = tmp_path / "public"
    path = pe.write_public_export(ledger_mix, out, NOW)
    before = path.read_text(encoding="utf-8")
    real_base = pe._base
    monkeypatch.setattr(pe, "_base", lambda p: {**real_base(p), "fair_prob": p["fair_prob"]})
    with pytest.raises(pe.PublicExportError):
        pe.write_public_export(ledger_mix, out, NOW)
    assert path.read_text(encoding="utf-8") == before                    # last good file kept
    assert [f.name for f in out.iterdir()] == ["data.json"]               # no temp files left


def test_write_is_valid_json_on_disk(ledger_mix, tmp_path) -> None:
    path = pe.write_public_export(ledger_mix, tmp_path / "public", NOW)
    assert json.loads(path.read_text(encoding="utf-8")) == pe.build_public_export(ledger_mix, NOW)


def test_the_real_export_is_mirrored_into_the_site(ledger_mix, tmp_path, monkeypatch) -> None:
    public, site_data = tmp_path / "public_export", tmp_path / "site" / "data"
    monkeypatch.setattr(pe, "PUBLIC_DIR", public)
    monkeypatch.setattr(pe, "SITE_DATA_DIR", site_data)
    path = pe.write_public_export(ledger_mix, None, NOW)
    assert path == public / "data.json"
    assert (site_data / "data.json").read_bytes() == path.read_bytes()   # the site serves the same file
    preview = tmp_path / "preview"
    pe.write_public_export(ledger_mix, preview, NOW)                     # a preview export...
    assert [f.name for f in site_data.iterdir()] == ["data.json"]        # ...never touches the site


def test_a_failed_site_copy_is_logged_and_the_export_still_lands(ledger_mix, tmp_path, monkeypatch,
                                                                  caplog) -> None:
    public = tmp_path / "public_export"
    blocked = tmp_path / "site-data-is-a-file"
    blocked.write_text("not a folder", encoding="utf-8")                  # mkdir there fails
    monkeypatch.setattr(pe, "PUBLIC_DIR", public)
    monkeypatch.setattr(pe, "SITE_DATA_DIR", blocked)
    path = pe.write_public_export(ledger_mix, None, NOW)
    assert json.loads(path.read_text(encoding="utf-8")) == pe.build_public_export(ledger_mix, NOW)
    assert "site copy of the public export not written" in caplog.text


# ==========================================================================
# Triggers: desk actions, jobs and the CLI
# ==========================================================================
@pytest.fixture
def live_server(tmp_path):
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


def test_desk_actions_rewrite_the_export(live_server, tmp_path) -> None:
    app, base = live_server
    soon = datetime.now().astimezone()
    conn = app.connect()
    _record(conn, _pick("PK-c00000000001", start=soon, hours=2),
            _pick("PK-c00000000002", start=soon, hours=2),
            _pick("PK-c00000000003", start=soon, hours=-1))                # already started
    _record(conn, _pick("PK-c00000000004", start=soon, hours=2, origin=MOCK), origin=MOCK)
    conn.close()
    data = tmp_path / "public" / "data.json"
    read = lambda: json.loads(data.read_text(encoding="utf-8"))  # noqa: E731

    assert _post(f"{base}/api/picks/PK-c00000000001/approve")[0] == 200
    assert _ids(read())[0] == {"PK-c00000000001"}
    assert _post(f"{base}/api/picks/PK-c00000000002/approve", {"tier": "premium"})[0] == 200
    assert "PK-c00000000002" not in data.read_text(encoding="utf-8")
    status, err = _post(f"{base}/api/picks/PK-c00000000003/approve")
    assert status == 409 and "game has started" in err["error"]
    assert _post(f"{base}/api/picks/PK-c00000000001/tier", {"tier": "premium"})[0] == 200
    assert _ids(read())[0] == set()                                      # moved off the free card
    assert _post(f"{base}/api/picks/PK-c00000000002/undo")[0] == 200
    assert _post(f"{base}/api/picks/PK-c00000000004/approve")[0] == 200  # MOCK: no change
    assert "PK-c00000000004" not in data.read_text(encoding="utf-8")


def test_settle_job_rewrites_the_export(live_server, tmp_path) -> None:
    app, _ = live_server
    app.jobs.run("settle", "live", trigger="test")
    assert (tmp_path / "public" / "data.json").is_file()


def test_no_public_dir_means_no_export(tmp_path) -> None:
    app = web_server.DeskApp(db_path=tmp_path / "takeover.db",
                             settings_path=tmp_path / "web_desk.json",
                             lock_path=tmp_path / ".lock", discord_dir=tmp_path / "drops",
                             runner=lambda a: (0, "ok"))
    app.refresh_drop(LIVE)
    assert app.public_dir is None and not (tmp_path / "public").exists()


def test_cli_export_and_auto_export_after_approve(conn, tmp_path, capsys) -> None:
    soon = datetime.now().astimezone()
    _record(conn, _pick("PK-e00000000001", start=soon, hours=3))
    path, public = str(tmp_path / "takeover.db"), tmp_path / "public"
    assert run_pipeline.main(["--export-public", "--db", path]) == 1     # scratch db, no target
    assert "needs --public-dir" in capsys.readouterr().err
    assert run_pipeline.main(["--approve", "PK-e00000000001", "--db", path]) == 0
    assert not public.exists()                                           # scratch db: no export
    assert run_pipeline.main(["--decline", "PK-ffffffffffff", "--db", path,
                              "--public-dir", str(public)]) == 1         # still exports
    assert _ids(json.loads((public / "data.json").read_text(encoding="utf-8")))[0] == {
        "PK-e00000000001"}
    (public / "data.json").unlink()
    assert run_pipeline.main(["--export-public", "--db", path, "--public-dir", str(public)]) == 0
    assert (public / "data.json").is_file()
