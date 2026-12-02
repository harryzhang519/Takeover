# Evra public export

`public_export/data.json` is the only Evra data meant for the public. The public site (evra.ai) is built on it. The desk rewrites it automatically, and it carries today's free plays and the settled record, nothing else.

## What's in it, and what never is

| In the file | Never in the file |
|---|---|
| Today's signed-off **free plays** (the same picks as the free Discord card), AI desk picks and the desk's own manual plays and parlays alike | Pending picks waiting for sign-off |
| Every **settled** signed-off pick, free and premium, by game start, newest first | Declined, rejected or rule-violation picks |
| Settled **stats**: overall, free and premium | **Open (unsettled) premium plays** |
| The brand line: *Built and run by an AI agent team. Every pick approved by human desk review before dispatch.* | Mock or seeded data: the file reads the LIVE ledger only |
| | Model internals: fair and model probabilities, EV, Kelly sizing, reasons, sign-off hashes, dispatch data, write-up sources |

A premium play shows up only after it settles, as part of the record. Members pay for it before the game; the public sees how it did afterwards.

### The before-tip-off rule

A pick is public only if desk review approved it **strictly before its game started** (`posted_at < starts_at`). Three locks back this up:

- **Sign-off closes at game time.** Desk, CLI and **Approve all qualified** all refuse to sign off a pick at or after its start time.
- **A sign-off can't be undone once the game starts.** A play posted before tip-off stays in the record however the game goes. A declined pick can still be returned to the queue, but it can't be signed off after start.
- **The free/premium card locks at game time.** Units don't: the reviewer can correct a stake on an open or graded pick, and the result stays while its `net_units` and every total are redone from the pick's odds. Each change leaves an audit line on the row and a bankroll journal entry, and the desk rewrites `data.json` as soon as it's saved.
- **A manual pick can't be logged once its game has started** (a parlay's earliest leg); logging it is the sign-off.

The exporter applies the same rule again as a hard filter. Any older row signed off after its start is left out of the free card, the settled list and every stat.

**The one exception: backfilled manual plays.** The desk can log a manual play after its game started (see [web-desk.md](web-desk.md)). Such a play is `backfilled` and is public only when the reviewer ticked **Include on public site**:
- it appears only in the settled record and its stats, never in today's free plays;
- it carries `"backfilled": true`;
- its `posted_at` is the pre-game timestamp entered for the original Discord post (always before `starts_at`), with `proof_url` linking that message when one was given. With no time entered, `posted_at` is null and the site shows **BACKFILLED**. The real logging time, after the game, is never published as a pre-game timestamp.

So every `posted_at` in the file is before its game. On AI desk picks and live manual picks the desk recorded it; on a backfill it's the reviewer's own account of when the play was posted, linked to the post when there is one.

Backfills left unticked stay on the desk. The reviewer can switch a backfill on or off the public site later, or delete a mistaken one, and either rewrites the file. AI desk picks can never be backfilled: the exception requires `source = manual`.

### The schema guard

Every pick is rebuilt field by field from a whitelist. The whole document is then validated against [`schemas/public_export_schema.json`](../schemas/public_export_schema.json) before it's written:

- Every object is closed (`additionalProperties: false`), so a new field can't slip in by accident.
- Today's plays must have `"tier": "free"`.

A document that fails validation is never written, and the last good file stays in place. Writes are atomic (a temp file, then a rename), so a static host never serves half a file.

## When it's written

The file is rewritten after every change to the LIVE ledger, and each write also puts the same file at `site/data/data.json` for the public site:

- **On the desk:** approve, card switch, units edit, manual pick, grade, decline, undo and approve-all, plus the **Settle final scores** and 9:00 AM jobs.
- **From the CLI:** `run_pipeline.py --approve / --set-tier / --decline / --undo / --settle`.
- **On demand:** `run_pipeline.py --export-public`.

Mock-desk actions don't change it.

The export only happens against the real ledger (`data/takeover.db`). A desk or CLI pointed at another `--db` writes nothing, unless you pass `--public-dir PATH`. That's how to preview the export from a scratch copy:

```powershell
.\venv\Scripts\python.exe run_pipeline.py --export-public --db path\to\copy.db --public-dir path\to\preview
```

`public_export/` is git-ignored. Publishing it is the deploy step's job, not a commit. The public site that reads it is described in [public-site.md](public-site.md).

## Schema, version 5

Version 2 added `source` and `bet_type` to every pick and lets `event` be null (a manual play logged without a game). Version 3 added `backfilled`. Version 4 added `proof_url` to settled picks, lets a backfill's `posted_at` be null, and orders `settled` by game start. Version 5 removed closing line value (`clv_percent`, `closing_odds_american` and the `clv_*` stats). The public site reads versions 1 to 5.

Times are UTC ISO-8601 with `Z`. Units are rounded to 2 decimals.

```jsonc
{
  "schema_version": 5,
  "generated_at": "2026-11-19T19:08:15Z",
  "brand": {
    "name": "Evra",
    "operator": "Desk Review",
    "tagline": "Built and run by an AI agent team. Every pick approved by human desk review before dispatch."
  },
  "free_card": {
    "date": "2026-11-19",              // the desk's local day
    "plays": [ /* free play, start-time order */ ]
  },
  "record": {
    "overall": { /* stats */ },
    "free":    { /* stats */ },
    "premium": { /* stats */ },
    "first_settled_at": "2026-11-15T21:00:06Z",   // null before the first result
    "last_settled_at":  "2026-11-18T15:08:44Z"
  },
  "settled": [ /* settled pick, by game start, newest first */ ]
}
```

**Free play:**

| Field | Example | Notes |
|---|---|---|
| `id` | `"PK-a726bbd52f33"` | Stable ledger id; the same pick keeps it when it settles |
| `tier` | `"free"` | Always `free` here |
| `league` | `"NBA"` | |
| `kind` | `"game"` | `game` or `prop` |
| `market` | `"Moneyline"` | Moneyline, Spread, Total, Moneyline (Kalshi), a prop label, or Straight / Parlay for a manual play |
| `pick` | `"Minnesota Timberwolves ML"` | Bet-slip wording; a manual play's pick or legs as the desk wrote them |
| `event` | `"New York Knicks @ Minnesota Timberwolves"` | Null for a manual play logged without a game |
| `source` | `"pipeline"` | `pipeline` (found by the AI desk) or `manual` (the desk's own play) |
| `bet_type` | `"straight"` | `straight` or `parlay` |
| `book` | `"FanDuel"` | A sportsbook or Kalshi; may be null |
| `odds_american` | `-102` | |
| `odds_decimal` | `1.98` | |
| `units` | `1.03` | Stake in units |
| `starts_at` | `"2026-11-20T01:10:00Z"` | Game time |
| `posted_at` | `"2026-11-19T16:34:05Z"` | The desk review approval time, always before `starts_at`. On a settled backfill: the pre-game Discord post time entered, or null |
| `backfilled` | `false` | `true` only on a backfilled manual play opted into the public record; always `false` in today's free plays |
| `writeup` | `"The Knicks have…"` | The Discord write-up without `@everyone`; null if none |

**Settled pick:** the same fields as a free play, without `writeup`, with `tier` set to `free` or `premium`, plus:

| Field | Example | Notes |
|---|---|---|
| `result` | `"LOSS"` | `WIN`, `LOSS`, `PUSH` or `VOID` (game off, player DNP) |
| `net_units` | `-2.0` | Units won or lost; 0 for a push or void |
| `settled_at` | `"2026-11-18T15:08:44Z"` | |
| `proof_url` | `null` | A backfill's link to its original Discord message (`https://discord.com/channels/…`); null otherwise |

**Stats** use the same math as the desk's Verified Ledger:

| Field | Meaning |
|---|---|
| `picks` | Settled picks counted |
| `wins`, `losses`, `voids`, `record` | `record` is W-L-V; V counts pushes and voids |
| `risked_units` | Stakes on wins and losses (a push or void hands the stake back) |
| `net_units` | Net units won |
| `roi_percent` | `net_units / risked_units × 100`; null until something is risked |
| `win_rate` | `W / (W + L) × 100`; null until there's a win or loss |

Any breaking change to these fields bumps `schema_version`.

The code is in `src/web/public_export.py`, and the tests are in `tests/test_public_export.py`.
