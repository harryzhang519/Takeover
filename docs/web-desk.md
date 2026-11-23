# Evra web desk

A local browser desk over `data/takeover.db` and `run_pipeline.py`. It uses only the Python standard library, has no build step and needs no new packages.

## Start it

```powershell
cd C:\Projects\Breeze
.\venv\Scripts\python.exe web_server.py
```

Open http://localhost:8000. Options:

| Flag | What it does |
|---|---|
| `--port 8010` | Listen on another port |
| `--no-scheduler` | Don't run the 9:00 AM job while the server is up |
| `--db path\to\other.db` | Use another ledger (handy for a scratch mock desk) |
| `--daily-run [--mock\|--live]` | Run the 9:00 job once and exit (what Task Scheduler calls) |

The desk binds to `127.0.0.1` and has no login. It answers only requests addressed to localhost, and every POST must carry the `X-Breeze-Desk` header, so another website can't approve picks through your browser.

## Look and language

The desk uses the same Evra Brand System as the public site (see `DESIGN.md`): an Alabaster ground, white cards with hairline borders, Sofia Sans served from `static/fonts/`, one Ultramarine signal for Approve, Save and the active toggle, and Emerald and Crimson only for wins and losses. The header carries the Evra lockup (`static/brand/evra-lockup.svg`) and the tab shows the E emblem. A quiet workflow line (Odds Scan, Edge & Sizing, Desk Review, Dispatch, Verified Ledger) sits under the header, and each slate row shows the matchup, its book and odds, an edge pill, a fair (or model) probability pill, the editable units and the approval buttons.

**Desk Review.** Every model-generated pick needs a human approval before it is dispatched, so a black-box error or a model hallucination never reaches a card. Approvals and audit lines are recorded as `Desk Review` (`Approved by Desk Review ...`, `Units 1.00u -> 2.00u by Desk Review ...`). Rows signed off before the rename keep their stored sign-off name: they stay valid for the gate and the public export (`orchestrator.LEGACY_OPERATORS`), and the desk shows them as Desk Review. Nothing in the ledger is rewritten.

## The daily flow

1. **9:00 AM:** the desk settles finished games, then runs `--update-stats --scan` for NBA and NFL, covering game lines and player props. In mock mode it runs `--settle --mock` and then `--mock`, which make no network calls.
   - The run happens while the server is up.
   - With the server off, the run happens through Task Scheduler if you register it (see below).
   - **Run 9:00 scan now** and **Settle final scores** trigger the same jobs on demand.
2. **Desk slate:**
   - **Which picks:** every open pick for today, grouped by sport: NBA and NFL first, then any other sport a manual pick brings (NHL, MLB ...). A sport with no picks is hidden entirely.
   - **Rows:** each pick is one compact row: the pick, its price and book, its edge (EV %), its units and the sign-off buttons. The queue comes first, sorted by edge (highest first); signed-off picks sit under it, also by edge. Manual picks have no model edge, so they sort last.
   - **The reason:** under each pick is one plain-English line, such as *Desk makes it a 57% shot; the price needs 55%* or *Projects 30.1 against the 27.5 line*, plus a *Watch:* note when a key player is questionable.
   - **Details:** click a row (or press `Enter`) to expand it. The expanded view holds the technical breakdown: fair and model probability, Kalshi mid, the sharp anchor, EV, projection, the desk's divergence and EV checks, the value thesis, injuries and rest. It also shows the pick ID (`PK-…`, also on hover), the card switch and undo for a signed pick, and its Discord post.
   - **Older picks:** open picks from earlier days aren't listed. A notice tells you to settle them instead.
3. **Sign-off:**
   - **Approve** runs the same sign-off as `run_pipeline.py --approve`, with the same quantitative filters, event caps and bankroll check.
   - **Sign-off closes at game time.**
     - Desk, CLI and **Approve all qualified** all refuse to sign off a pick whose game has started.
     - On the desk, such a pick shows *Game started, sign-off closed* and offers only **Decline**.
     - This is what keeps the public record a record of picks posted before the game (see [public-export.md](public-export.md)).
   - **Free or premium:** every sign-off also picks the Discord card the pick goes on.
     - **Approve free** puts it on the free card; this is the default.
     - **Approve premium** puts it on the premium card. From the CLI: `run_pipeline.py --approve PICK_ID --tier premium`.
   - **Switching cards:** a signed pick shows its card (**Free play** or **Premium**) and a **Move to … card** button. From the CLI: `run_pipeline.py --set-tier PICK_ID --tier free|premium`.
   - **The card locks at game time.** Once a game starts, or the pick is graded or dispatched, its card can't change, so the free and premium records can't be rearranged after the fact.
   - **Decline** sets `hitl_status` to `DECLINED` (also available as `run_pipeline.py --decline PICK_ID`). The pick drops out of the queue, the exposure caps, the tracker and both Discord cards.
   - **Approve all qualified** signs off only picks that pass every filter, all as free plays, and reports the rest.
   - **Undo:** every approve or decline shows an 8-second toast with an **Undo** button, and `Z` undoes your most recent one. Signed picks on the slate and in **Open official plays** keep an **Undo** button until they're settled, and **Declined today** at the bottom of the slate lists the day's passes with **Undo** on each. Undo sends the pick back to `PENDING_CAPTAIN_HZ`; it's also `run_pipeline.py --undo PICK_ID`.
   - **What undo won't do:**
     - It refuses a pick that's already graded (WIN, LOSS, PUSH or VOID) or was dispatched to a book.
     - It refuses a signed-off pick whose game has started: a play posted before tip-off stays in the record however the game goes.
     - A declined pick returns only if it still fits the event caps and available cash; once its game has started it can come back to the queue but can't be signed off.
   - **Units:** every row's units box is editable, before or after sign-off and before or after the game starts, so a fractional Kelly size like 0.82u or 1.63u can be rounded, or an oversized one cut, before it's posted. Type any size above 0 and press `Enter` (or `U` jumps to the focused row's box; `Esc` puts the old size back). 0, a negative size or anything that isn't a number is refused with the reason.
     - **Ledger rows too:** every line in **Open official plays** and **Settled** has an **Edit units** line that opens a units box, AI desk and manual plays alike. Only a declined pick has none.
     - **A graded pick keeps its result; its money is redone** from the pick's own odds with the same math the grade used: a WIN nets stake × odds / 100 at plus odds and stake × 100 / |odds| at minus odds, a LOSS is −stake, and a PUSH or VOID is 0.00u. Total net, ROI and the Free / Premium splits are recomputed from the rows, and the bankroll journal gets a `SETTLED_STAKE_RESIZED` row for the change in net.
     - **AI desk picks** keep their mandates: 2.00u per bet, 1.00u per player prop and, while open, the per-game caps and available cash. A bigger size is refused with the reason. Manual plays keep the 10.00u cap.
     - **A signed-off pick is re-signed** on the new stake, because its sign-off is bound to the exact terms. The Discord cards, the Verified Ledger and `public_export/data.json` all use the new size; the desk rewrites the public export as soon as you save.
     - **Every change is on the record.** The ledger row keeps an audit line (`Units 1.00u -> 1.50u by Desk Review …`), and an approved open stake change journals `STAKE_RESIZED`. Unlike the card and undo, units don't lock at game time.
   - **Bankroll effect:** undoing an approval releases the committed stake back to cash. The pick goes back to holding a pending reservation, the same as before you approved it. The journal is append-only, so the reversal is a new `STAKE_UNCOMMITTED` row that cancels the `STAKE_COMMITTED` row, and approving again leaves one net commitment.
   - **Undo and the card:** undo also clears the pick's card, so the next approval chooses again.
   - **Keyboard:**
     - `J`/`K` move between picks, and `Enter` opens or closes a pick's details.
     - `A` approves as a free play and `P` approves for premium.
     - `U` edits the focused pick's units.
     - `T` switches a signed pick between the free and premium cards.
     - `D` declines.
     - `Z` undoes the last approve or decline.
     - `M` opens **Add manual pick**.
4. **Manual picks and parlays:** **Add manual pick** (or `M`) logs a play of your own without the AI pipeline: a straight bet or a parlay.
   - **Fields:** sport, bet type (straight or parlay), the pick or the parlay's legs, the game (optional), book, American odds, units (up to 10.00u), the game's start time (a parlay's earliest leg), the card (free or premium) and an optional write-up. ✕ or `Esc` closes the form.
   - **It's signed off when you log it,** on the card you pick, so it goes straight onto that Discord card and, as a free play, onto the public site.
   - **Past plays (backfill):** a start time that has already passed is allowed for manual plays only. AI desk picks still can't be signed off or moved to another card once their game starts. The form then shows a **Result** picker (Grade later, Win, Loss, Push, Void) to grade the play as you log it, and an **Include on public site (labeled as Backfilled)** checkbox, off by default.
     - The ledger stores `backfilled = 1`, and `publish_backfill = 1` when you tick the box. The sign-off time is when you logged it, never a made-up pre-game time.
     - A backfilled play never goes on a Discord card or today's free plays. Its card and sign-off are locked from the start, because its game has started; its units stay editable like any other pick's.
     - It always counts in the desk's own Verified Ledger. It reaches the public record only when you ticked the box, and only once it's graded, labeled **BACKFILLED** instead of a pre-game timestamp. Left unticked, it stays on your desk.
     - **Pre-game timestamp:** if you posted the play in Discord before the game, enter that time under **Pre-game timestamp** (it must be before the game's start) and, if you have it, the **Discord message URL** (a `https://discord.com/channels/…` link). You can add or change both later from the backfill's **Pre-game timestamp** line in its expanded row or ledger line; clearing the time puts the site back to BACKFILLED. The play stays `backfilled`, and its real logging time stays in `signoff_at`.
     - **Changing your mind:** a backfill's expanded row (or its line in **Open official plays** / **Settled**) has the same **Include on public site** checkbox, and switching it rewrites `public_export/data.json`.
     - **Deleting a mistake:** **Delete backfill** (after a confirmation) removes the play from the ledger, its stats and, if it was published, the public export. Only backfills can be deleted. Every pick logged before its game, AI desk or manual, stays for good. The bankroll journal keeps a `BACKFILL_DELETED` row that reverses the play's cash effect.
   - **What's different from desk picks:** no model price, no EV, no closing price and none of the AI desk's mandates, only the 10.00u cap. The stake still counts against the bankroll. The ledger stores `source = manual` and `bet_type = straight | parlay`; desk picks are `pipeline` / `straight`.
   - **Units, card and undo** work the same as on desk picks: the card and undo lock at game time, units never do. Undo keeps your write-up.
   - **Grading:** **Settle final scores** never touches manual picks. Grade them yourself with **Win**, **Loss**, **Push** or **Void**, on the expanded row or in **Open official plays**. Win, Loss and Push open once the game has started; **Void** works any time, for a game that's called off. A graded pick is part of the record and can't be undone.
5. **Discord cards:**
   - **When they update:** every approve, card switch, decline, undo, write-up edit and pipeline job rewrites both cards in `OUTBOX/discord_briefs/`, which hold signed-off open picks only:
     - `<date>_free_card.md`: the free plays, headed `Evra - Free Plays`.
     - `<date>_premium_card.md`: the paid membership card, headed `Evra - Premium Card`.
   - **Format:** each pick is a ready-to-paste Discord post, in start-time order:
     ```text
     8:15 PM ET
     🏈 **Jaguars -9.5** (1.50u)
     BetMGM: -108 / 1.93

     <2-5 sentence write-up> @everyone
     ```
   - **Footer:** each card ends with the line *Built and run by an AI agent team. Every pick approved by human desk review before dispatch.* That describes how picks are actually made: the agents build and run the desk, and a human chooses every pick. Keep it true if the process changes.
   - **Mock mode:** a mock desk writes `<date>_free_card_mock.md` and `<date>_premium_card_mock.md`, so it never overwrites the live cards.
   - **Copying:** **Copy free card** and **Copy premium card** put a whole card on the clipboard; the ledger's **Discord cards** section shows both with their own **Copy** buttons. Each approved pick also has **Copy post**.
6. **Write-ups:** a pick gets its write-up when you approve it, through Approve, Approve all qualified or `run_pipeline.py --approve`. Pending and declined picks never get one, and Undo clears it.
   - **Where the facts come from:**
     - **The pick itself:** its ledger row and analysis, plus `live_candidates.json` / `prop_candidates.json`.
     - **Schedule spots:** back-to-backs, NFL short weeks, hangover, letdown, bounce-back, lookahead and sandwich spots.
     - **Injuries:** key players Out or Doubtful, with QBs first in the NFL.
     - **Matchup and pace:** net rating / SRS ranks, pace ranks, and the opponent's defensive allowance ranks for props.
     - **Player form:** recent games against the line.
     - **Market:** the game total and its juice, the sharp vs retail price, and sharp line movement.
     - **Only facts that support your side are used.** A sport or team with no data just gets fewer facts.
   - **Who writes it:**
     - **Ollama first:** a local Ollama (`BREEZE_OLLAMA_URL`, default `http://localhost:11434`; `BREEZE_OLLAMA_MODEL`, default `qwen2.5-coder:7b`; 4-second timeout) gets those facts plus the three voice examples.
     - **Checks on its answer:** it is rejected if it uses a number that isn't in the facts, talks about the math (models, Kelly, probabilities, percentages) or isn't 2 to 5 sentences. Em dashes become commas, and every post ends with `@everyone`.
     - **Fallback:** when Ollama is off, slow or rejected, a deterministic template writes the post in the same voice from the strongest three facts. After one failed call Ollama is skipped for 60 seconds, so a batch approve never stalls. `BREEZE_WRITEUP_LLM=off` turns Ollama off.
   - **Editing:** each approved pick shows its post with **Edit** (`Ctrl+Enter` saves, `Esc` cancels), **Regenerate** and **Copy post**. A tag shows whether the text came from Ollama, the desk template or your edit.
7. **Verified Ledger:**
   - **What counts:** only picks that are APPROVED and signed off in desk review. A scanner auto-approval is not a sign-off.
   - **Units risked:** stakes on wins and losses. A push or a void (game cancelled, player DNP or 0 snaps) hands the stake back.
   - **ROI:** net units ÷ units risked.
   - **Win rate:** W ÷ (W + L).
   - **Record:** W-L-V, where V counts pushes and voids.
   - **Sample size:** the win rate shows how many settled picks it's based on.
   - **Breakdowns:** free plays vs premium, AI desk vs manual, straight vs parlay, by sport, and game lines vs player props, each with its own record, units and ROI. A pick signed off before cards existed counts as a free play.

The **Live / Mock** toggle chooses which ledger origin the desk shows and which mode the scheduled run uses. It is saved in `data/web_desk.json`.

## Run at 9:00 AM without the server

```powershell
powershell -ExecutionPolicy Bypass -File scripts\register_breeze_9am.ps1          # follows the desk toggle
powershell -ExecutionPolicy Bypass -File scripts\register_breeze_9am.ps1 -Mock    # force mock
powershell -ExecutionPolicy Bypass -File scripts\register_breeze_9am.ps1 -Unregister
```

The task keeps its registered Windows name, `Breeze Bets 9AM Desk Run`, so re-running the script updates it instead of adding a second 9:00 run. The task runs `web_server.py --daily-run`. If the PC is asleep at 9:00, it runs as soon as the PC wakes. The task and the server share `data/.desk_run.lock`, so two pipeline runs never overlap.

## Public export

Every LIVE change (sign-off, card switch, units edit, manual pick, grade, decline, undo, settlement) also rewrites `public_export/data.json`. It holds today's free plays and the settled record, and never pending, declined or open premium picks. It's written only for the real ledger, and `run_pipeline.py --export-public` rewrites it on demand. The schema and its guarantees are in [public-export.md](public-export.md). Pass `--public-dir PATH` to `web_server.py` to export from another `--db`.

## API

| Method | Path | Does |
|---|---|---|
| GET | `/api/status` | Mode, next 9:00 run, current and last job |
| GET | `/api/slate[?origin=LIVE\|MOCK]` | Today's open picks by sport (empty sports omitted) |
| GET | `/api/tracker[?origin=]` | Unit P/L, ROI, W-L-V, curve, open and settled official picks |
| GET | `/api/discord-drop[?origin=]` | Today's signed-off free and premium cards: `{"cards": [{"tier", "label", "markdown", "path"}, ...]}` |
| POST | `/api/picks/{id}/approve` | Desk review approval; `{"tier": "free" \| "premium"}`, default free |
| POST | `/api/picks/{id}/tier` | `{"tier": "free" \| "premium"}` moves a signed-off open pick (refused once the game starts) |
| POST | `/api/picks/{id}/decline` | Mark DECLINED |
| POST | `/api/picks/{id}/undo` | APPROVED or DECLINED back to PENDING_CAPTAIN_HZ (open picks only) |
| POST | `/api/picks/{id}/units` | `{"units": 1.5}` resizes an open pick (refused once the game starts) |
| POST | `/api/picks/{id}/grade` | `{"result": "win" \| "loss" \| "push" \| "void"}` grades a manual pick (Void any time, the rest once it has started) |
| POST | `/api/picks/{id}/public` | `{"publish": true \| false}` puts a backfilled manual play on or off the public site |
| POST | `/api/picks/{id}/punch` | `{"punched_at": UTC ISO \| null, "proof_url": url \| null}` sets a backfill's pre-game timestamp (before its start) and Discord link |
| POST | `/api/picks/{id}/delete` | `{"confirm": true}` deletes a backfilled manual play (refused for every other pick) |
| POST | `/api/picks/manual` | Logs a manual pick, signed off: `{"sport", "bet_type", "pick", "book", "odds", "units", "starts_at" (UTC ISO), "tier", "writeup"?, "event"?}`. A past `starts_at` makes it a backfill and also takes `"result"` (win / loss / push / void) and `"publish"` (true to show it on the public site) |
| POST | `/api/picks/{id}/writeup` | `{"text": "..."}` saves your edit, `{"regenerate": true}` writes a fresh one (approved picks only) |
| POST | `/api/picks/approve-all` | Sign off every qualified unsigned pick (`{"tier": ...}` optional, default free) |
| POST | `/api/scan` | Background stats + scan (`{"mode": "mock"}` optional) |
| POST | `/api/settle` | Background settlement |
| POST | `/api/settings` | `{"mode": "live" \| "mock"}` |

The code lives in `web_server.py` (HTTP and routes), `src/web/desk.py` (slate, tracker and actions), `src/core/tiers.py` (free / premium cards and the game-time lock), `src/core/units.py` (unit edits and their lock), `src/core/manual_picks.py` (manual picks, parlays and grading), `src/web/public_export.py` (the public data.json), `src/web/jobs.py` (pipeline jobs, the lock and the scheduler), `templates/writeup_generator.py` (facts, Ollama and the template voice), `templates/discord_templates.py` (the post format) and `static/` (the page). The tests are in `tests/test_web_desk.py`, `tests/test_writeups.py`, `tests/test_tiers.py`, `tests/test_manual_and_units.py` and `tests/test_public_export.py`.
