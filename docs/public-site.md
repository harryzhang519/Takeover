# Breeze Bets public site

`site/` is the public website: a single static page with no build step. It reads `data.json` (the public export, see [public-export.md](public-export.md)) in the visitor's browser and never writes anything. It deploys as a folder to Cloudflare Pages or GitHub Pages.

The page shows, in order:
- **The clock:** your office footage, the hook and Join the Discord.
- **Open free plays:** today's and upcoming free plays as time cards.
- **The rack:** totals that lead with picks, units, record and CLV; the free vs premium split; and every settled pick.
- **How a pick gets on the rack.**
- **Premium.**
- **The footer:** age line, helplines, not financial advice and the affiliate disclosure.

## Before launch: `site/config.js`

Every swappable setting is at the top of `site/config.js`:

| Setting | What it is |
|---|---|
| `DISCORD_URL` | Your Discord invite. Every Join button uses it. Must start with `https://` |
| `VIDEO_LANDSCAPE` | The 16:9 office recording, for example `media/office-16x9.mp4`. It plays on every screen, phones included |
| `VIDEO_PORTRAIT` | Optional 9:16 cut. When set, phones use it instead. Leave `""` to use the 16:9 everywhere |
| `VIDEO_POSTER` | Optional still frame shown while the video loads |
| `SITE_URL` | Your public address, used for the canonical link. No trailing slash |
| `AFFILIATE_TEXT` | The affiliate disclosure printed in the footer |
| `DATA_URL` | Where the export is served from; `data.json` next to `index.html` by default |

**Footage:**
- Put the files in `site/media/` and point the settings at them.
- Video plays muted, looped and inline, with a Pause button. It doesn't autoplay for visitors who ask for reduced motion.
- With no footage, or a file that fails to load, the window shows the office clock with the current time, never stock art.
- Use H.264 MP4 and keep each clip short (10–20 s) and small (under about 8 MB), since most visitors are on phones.

**Legal copy:** the age line and helplines in the footer of `site/index.html` are the wording you confirmed. Check them for your markets before launch.

## Preview locally

From the repo root:

```powershell
.\venv\Scripts\python.exe -m http.server 8020 --bind 127.0.0.1
```

Then open http://127.0.0.1:8020/site/. To preview a state, add `?data=` with a fixture. This works on localhost only, so nobody can swap the data on the live site:

| URL suffix | State |
|---|---|
| `?data=/tests/fixtures/public_site/full.json` | 3 free plays and 42 settled picks: free and premium, wins, losses, pushes, voids, missing CLV, long and missing write-ups |
| `?data=/tests/fixtures/public_site/early.json` | One free play, three results, and the early-sample note |
| `?data=/tests/fixtures/public_site/empty.json` | No free play yet, nothing settled |
| `?data=/tests/fixtures/public_site/sample.json` | A real export from the ledger |
| `?data=/nope.json` | The fetch-error state: the page shows no numbers rather than stale ones |

The fixtures except `sample.json` are synthetic test data built with the real exporter. `tests/test_public_site.py` keeps them valid against the schema.

To preview your live data, copy `public_export/data.json` to `site/data.json` (git-ignored) and open http://127.0.0.1:8020/site/.

## Deploy

The site is the `site/` folder plus a fresh `data.json` beside `index.html`:
- **Cloudflare Pages:** set the output directory to `site`. `site/_headers` stops `data.json` from being cached, so new picks show up immediately.
- **GitHub Pages:** publish the `site` folder.

Copying `public_export/data.json` to the host after each sign-off and settlement is the deploy step, not built yet; until then, copy it by hand.

The code is `site/index.html`, `site/styles.css`, `site/app.js` and `site/config.js`. The design brief and direction are in `.impeccable/surfaces/site-index-html.md`.
