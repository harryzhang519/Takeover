# Evra public site

`site/` is the public website: a single static page with no build step. It reads `data.json` (the public export, see [public-export.md](public-export.md)) in the visitor's browser and never writes anything. It deploys as a folder to Cloudflare Pages or GitHub Pages.

The page shows, in order:
- **The hero:** on the left the hook, Join the Discord, View the Verified Ledger and three live stats from the record; on the right the overview video, which plays in place with sound.
- **Open free plays:** today's and upcoming free plays as time cards.
- **The record:** totals that lead with picks, units and record; the free vs premium split; and every settled pick.
- **How a pick reaches the ledger.** Odds Scan, Edge & Sizing, Desk Review, Dispatched, Verified Ledger. Every model-generated pick needs human approval before dispatch, so black-box errors and model hallucinations never reach a card. AI desk picks and the desk's own plays, parlays included, go on the same record. A play logged after its game started shows the pre-game timestamp of its original Discord post (a link to that post when one was given), or **BACKFILLED** when there's no pre-game time. The record is sorted by game start, newest first.
- **Premium.**
- **The footer:** age line, helplines, not financial advice and the affiliate disclosure.

## The look

The site uses the Evra Brand System, shared with the private desk (`static/`): light-first, white cards with a hairline border on a light ground, one Signal Ultramarine for every button and link, Emerald and Crimson only for wins and losses, and Graphite for Premium. Every colour is a token at the top of `site/styles.css`, documented in `DESIGN.md`. `tests/test_public_site.py` pins the token values and checks that every token and class the stylesheet uses is defined and used.

## Before launch: `site/config.js`

Every swappable setting is at the top of `site/config.js`:

| Setting | What it is |
|---|---|
| `DISCORD_URL` | Your Discord invite. Every Join button uses it. Must start with `https://` |
| `SITE_URL` | Your public address, used for the canonical link. No trailing slash |
| `AFFILIATE_TEXT` | The affiliate disclosure printed in the footer |
| `DATA_URL` | Where the export is served from; `data/data.json` (inside `site/`) by default |

**The overview video:**
- `site/media/evra-overview.mp4` (2:08, H.264 with an AAC stereo track) fills the 16:9 card on the right of the hero. `site/media/evra-overview-poster.jpg` is its poster, a frame from 0:12.
- Pressing play swaps the poster for the video in the same card and starts it with sound and native controls. Nothing on the page autoplays.
- Nothing of the video loads until someone presses play. Keep it H.264 MP4 with the index at the front (`ffmpeg -i in.mp4 -c copy -movflags +faststart out.mp4`).
- To swap the video, replace the file, make a new poster (`ffmpeg -ss 12 -i site/media/evra-overview.mp4 -frames:v 1 -vf scale=1280:-2 -q:v 5 site/media/evra-overview-poster.jpg`) and update the `2:08` length in `site/index.html`.

**Legal copy:** the age line and helplines in the footer of `site/index.html` are the wording you confirmed. Check them for your markets before launch.

## Where the data comes from

The site reads `site/data/data.json` (`DATA_URL` in `site/config.js`). Every time the desk writes the real `public_export/data.json` (see [public-export.md](public-export.md)), it writes the same validated file to `site/data/data.json`, so `site/` always carries the data it serves. The folder is git-ignored: the data is never committed.

To fill it by hand, for example on a fresh checkout or before the desk has written anything today:

```powershell
.\venv\Scripts\python.exe run_pipeline.py --export-public
```

With no data file, or one that fails to load, the page shows no numbers rather than stale ones: the free plays say the ledger didn't load and offer Try again, the record says it's unavailable, and the hero stats show dashes.

## Preview locally

Serve the `site/` folder as its own root, the way a host does:

```powershell
.\venv\Scripts\python.exe -m http.server 8020 --bind 127.0.0.1 --directory site
```

or `npx serve site`. Then open http://127.0.0.1:8020/.

The site previews real ledger data only; there is no mock or randomized data:

- **Your live data:** whatever the desk last wrote to `site/data/data.json`.
- **The committed snapshot:** serve the repo root instead (`python -m http.server 8020 --bind 127.0.0.1`) and open http://127.0.0.1:8020/site/?data=/tests/fixtures/public_site/ledger.json, a real export from the ledger (the 3-1 record from Nov 14–17).

`?data=` works on localhost only, so nobody can swap the data on the live site. `?data=/nope.json` shows the fetch-error state. `tests/test_public_site.py` checks that the snapshot is the only preview data and matches the schema.

## Deploy

Deploy the `site/` folder as it is on the machine that runs the desk, so `site/data/data.json` goes with it:
- **Cloudflare Pages:** `npx wrangler pages deploy site`. `site/_headers` stops anything under `/data/` from being cached, so new picks show up immediately.
- **GitHub Pages or any static host:** publish the `site` folder.

A host that builds from the git repository won't have the data, because `site/data/` is git-ignored. For one of those, upload `site/data/data.json` to the host after each sign-off and settlement; that step isn't automated yet.

The code is `site/index.html`, `site/styles.css`, `site/app.js` and `site/config.js`. The design brief and direction are in `.impeccable/surfaces/site-index-html.md`.
