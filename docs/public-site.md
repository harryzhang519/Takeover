# Evra public site

`site/` is the public website: a single static page with no build step. It reads `data.json` (the public export, see [public-export.md](public-export.md)) in the visitor's browser and never writes anything. It deploys as a folder to Cloudflare Pages or GitHub Pages.

The page shows, in order:
- **The hero:** your office footage (if you add any), the hook, Join the Discord and a **Watch how Evra works** card that opens the overview video.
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
| `VIDEO_LANDSCAPE` | The 16:9 office recording, for example `media/office-16x9.mp4`. It plays on every screen, phones included. `""` (the default) for none |
| `VIDEO_PORTRAIT` | Optional 9:16 cut. When set, phones use it instead. Leave `""` to use the 16:9 everywhere |
| `VIDEO_POSTER` | Optional still frame shown while the video loads |
| `SITE_URL` | Your public address, used for the canonical link. No trailing slash |
| `AFFILIATE_TEXT` | The affiliate disclosure printed in the footer |
| `DATA_URL` | Where the export is served from; `data.json` next to `index.html` by default |

**Footage:**
- Put the files in `site/media/` and point the settings at them.
- Video plays muted, looped and inline, with a Pause button. It doesn't autoplay for visitors who ask for reduced motion.
- With no footage, or a file that fails to load, the hero has no media frame and opens on the hook, never stock art.
- Use H.264 MP4 and keep each clip short (10–20 s) and small (under about 8 MB), since most visitors are on phones.

**The overview video:**
- `site/media/evra-overview.mp4` (2:08) is the product overview behind the **Watch how Evra works** card under the Join button.
- The card opens it in a dialog that plays it with sound and controls. Closing the dialog (✕, a click outside it or Escape) pauses it and rewinds it to the start.
- Only its header (about 150 KB) loads with the page; the rest loads when someone presses play. Keep it H.264 MP4 with the index at the front (`ffmpeg -i in.mp4 -c copy -movflags +faststart out.mp4`).
- To swap the video, replace the file and update the length shown on the card in `site/index.html` (the `watch-time` pill).

**Legal copy:** the age line and helplines in the footer of `site/index.html` are the wording you confirmed. Check them for your markets before launch.

## Preview locally

From the repo root:

```powershell
.\venv\Scripts\python.exe -m http.server 8020 --bind 127.0.0.1
```

The site previews real ledger data only; there is no mock or randomized data. Two ways to preview:

- **Your live data:** copy `public_export/data.json` to `site/data.json` (git-ignored) and open http://127.0.0.1:8020/site/.
- **The committed snapshot:** open http://127.0.0.1:8020/site/?data=/tests/fixtures/public_site/ledger.json, a real export from the ledger (the 3-1 record from Nov 14–17).

`?data=` works on localhost only, so nobody can swap the data on the live site. `?data=/nope.json` shows the fetch-error state: the page shows no numbers rather than stale ones. `tests/test_public_site.py` checks that the snapshot is the only preview data and matches the schema.

## Deploy

The site is the `site/` folder plus a fresh `data.json` beside `index.html`:
- **Cloudflare Pages:** set the output directory to `site`. `site/_headers` stops `data.json` from being cached, so new picks show up immediately.
- **GitHub Pages:** publish the `site` folder.

Copying `public_export/data.json` to the host after each sign-off and settlement is the deploy step, not built yet; until then, copy it by hand.

The code is `site/index.html`, `site/styles.css`, `site/app.js` and `site/config.js`. The design brief and direction are in `.impeccable/surfaces/site-index-html.md`.
