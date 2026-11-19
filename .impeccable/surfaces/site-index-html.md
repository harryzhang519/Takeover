---
version: 1
slug: "site-index-html"
primary_target: "site/index.html"
related_targets: []
---

# Public site (site/)

## Scope and mode

Persuade. The static public site for Breeze Bets at `site/`, ready for Cloudflare Pages or GitHub Pages, reading `data.json` (the public export, schema v1). It has one page and is built phone-first.

## Audience, job, action

- **Visitors:** bettors arriving from a social bio link, on a phone, near game time, sceptical of cappers. The audience is international or mixed.
- **Action:** Join the Discord, for free plays, and the way into premium.
- **Proof:** punched-in times before the game, the full settled record (free and premium) and CLV. All of it comes from `data.json`; no claim is invented.

## Sections, in order

1. **Hero:** the clock. The office footage plays in its window, then the line, the tagline and Join the Discord.
2. **Open free plays:** time cards.
3. **The record:** the rack. A summary leading with picks, units, record and CLV; the free vs premium split; every settled pick.
4. **How it works:** the four punches. Built and run by an AI agent team, every pick signed off by Captain HZ; straight bets only, no parlays.
5. **Premium:** pricing and delivery are still to be decided, so no invented price.
6. **Footer:** age line, helplines, not financial advice, affiliate placeholder.

## Confirmed tweaks

- **Video:** the 9:16 clip is optional. With only the 16:9 recording, phones play it cleanly in a 16:9 window. With no footage, the window shows the clock itself.
- **Cards:** the punched-in time stays prominent. The pick, book and odds, and units must scan at a glance on a phone.
- **Footer age line:** "Must be of legal gambling age in your jurisdiction (19+ in Ontario and most of Canada, 21+ in the US, 18+ where permitted)".
- **Helplines:** 1-800-GAMBLER (US), ConnexOntario 1-866-531-2600 (Canada), GamCare 0808 8020 133 (UK) and gamblingtherapy.org.
- **Config:** constants in `site/config.js` for the Discord URL, video paths, domain, affiliate text and data URL.

## States

- **Free plays:** 0–3 a day, plus upcoming days. With none, "No free play punched in yet" points to the Discord.
- **The rack:** empty until the first result, then grows to hundreds of picks. Under 30 picks it carries an early-sample note.
- **Results:** PUSH and VOID have their own stamps. Missing CLV shows "—".
- **Loading and errors:** a loading state, and a fetch failure that says so without ever showing stale or demo numbers.
- **Content:** long write-ups and prop names wrap.

## Direction contract

THESIS: Every pick is an office time card: punched in before the game, punched out with its result, never pulled from the rack. The page refuses the capper template of a neon "lock" hero over a row of glowing pick cards and a win-rate banner.

OWN-WORLD:
- **Ground:** enamel time-clock green owns the page, as the wall and clock housing.
- **Cards:** manila card stock for free plays and pink card stock for premium, with printed ruled columns.
- **Ink:** violet ribbon ink for punched times, red ribbon ink for losses, near-black print for everything set.
- **Rack:** steel rack slots hold the record.
- **Type:** condensed office-form grotesque for printed labels, a machine-print mono for times and numbers, and a plain humanist sans for write-ups.

STORY:
- **Understand:** an AI agent team runs the desk, and Captain HZ punches in every straight bet before the game.
- **Believe:** the rack keeps every result, free and premium, with CLV.
- **Do:** Join the Discord.

FIRST VIEWPORT:
- **Phone:** a compact plate across the top holds BREEZE BETS and a small Join button. Below it, the clock housing spans the width, with the footage (or the live clock) in its window. Under the window sit the one-line hook and the tagline. At the bottom, the first free-play card rises out of the clock's slot, its violet punch and pick visible, with its Join the Discord tab.
- **Desktop:** the clock on the left and the card rack on the right.
- **Primary action:** Join the Discord, on the plate and on the card's tab.

FORM: Punch Clock, candidate 6 of my ordered list (bet slip, trading card, racing form, broadcast ticker, split-flap board, punch-clock time cards, coach's chalkboard). seed:85d4d427227d5e5f. Raises: one element outranks each card (from Illuminated Initial); settled cards never leave the rack (from Matchbook Drawer); time is the page's axis (from Daylight Section); new punches land as one stamp, once (from ANSI Nightboard). Signature interaction: a card punched since your last visit gets the stamp landing once; with reduced motion, it is simply there.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance

## Open decisions (owner: Captain HZ)

- **Placeholders:** the Discord invite URL, the footage files, the domain and the affiliate text.
- **Hosting:** Cloudflare Pages or GitHub Pages, and how `data.json` gets published (the deploy step, not built yet).
- **Legal copy:** the footer text needs a check before launch.
