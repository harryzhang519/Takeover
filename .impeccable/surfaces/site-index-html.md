---
version: 1
slug: "site-index-html"
primary_target: "site/index.html"
related_targets: []
---

# Public site (site/)

## Scope and mode

Persuade. The static public site for Breeze Bets at `site/`, ready for Cloudflare Pages or GitHub Pages, reading `data.json` (the public export). It has one page and is built phone-first.

## Audience, job, action

- **Visitors:** bettors arriving from a social bio link, on a phone, near game time, sceptical of cappers. The audience is international or mixed.
- **Action:** Join the Discord, for free plays, and the way into premium.
- **Proof:** punched-in times before the game, the full settled record (free and premium). All of it comes from `data.json`; no claim is invented.

## Sections, in order

1. **Hero:** the clock. The office footage plays in its window, then the line, the tagline and Join the Discord.
2. **Open free plays:** time cards.
3. **The record:** the rack. A summary leading with picks, units and record; the free vs premium split; every settled pick.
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
- **Results:** PUSH and VOID have their own stamps.
- **Loading and errors:** a loading state, and a fetch failure that says so without ever showing stale or demo numbers.
- **Content:** long write-ups and prop names wrap.

## Direction contract

Replaced the Punch Clock world (2026-11-22) at Captain HZ's request: "our new high-trust fintech Brand System. We're moving from our previous heavy dark green styling to an open, high-contrast light-first layout."

THESIS: The record is a clean, open statement: every pick a white card on a light ground, every result a row of a proof table anyone can read. It refuses the dark capper template (neon on black, glowing pick cards, a win-rate banner) and the old heavy green wall.

OWN-WORLD:
- **Ground:** Ground #F6F7F9 everywhere; Pure #FFFFFF cards with a 1px Hairline #E2E5EC border and a 6px radius, lifted by the border, not by shadow.
- **Ink:** Obsidian #09090B for headings and figures, Slate #525866 for secondary text, Mist #EFF1F5 for quiet fills, inactive pills and zebra rows.
- **Signal:** Signal Ultramarine #2E44FF is the one accent: Discord buttons, the active filter, links and verifiable punch times. Graphite #181B20 marks Premium.
- **Results:** Emerald Ink #0F7A4D on #ECFDF3 for wins and gains, Crimson Ink #C81E2B on #FEF2F2 for losses, each with a 1px border in its ink.
- **Type:** Sofia Sans only, sentence case, tight display tracking, tabular figures for every number.

STORY:
- **Understand:** an AI agent team runs the desk, and Captain HZ signs off every pick before the game.
- **Believe:** every result, free and premium, stays on the public record, and the punch times can be checked.
- **Do:** Join the Discord.

FIRST VIEWPORT:
- **Phone:** a white header bar with the Breeze Bets wordmark and an ultramarine Join Discord button. Below it, the footage (or the live clock) in a white framed media card, the hook in Obsidian at 40px, the lede, and the full-width ultramarine Join button; the first free-play card starts below the fold line.
- **Desktop:** media and hook on the left, the open free-play cards on the right.
- **Primary action:** Join the Discord, in the header, under the hook and on every free-play card.

FORM: seed: none (pinned). "Set the global background to --bg-canvas", "metrics, Open Free Plays, and table rows are explicitly wrapped in card components with --bg-card, --border-subtle, and a flat border-radius", "Discord buttons and call-to-actions use the Signal Ultramarine", "alternate rows of --bg-card with --fill-interactive". Signature interaction: a free play punched in since your last visit fades its punch time up once; with reduced motion, it is simply there.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance

## Open decisions (owner: Captain HZ)

- **Placeholders:** the Discord invite URL, the footage files, the domain and the affiliate text.
- **Hosting:** Cloudflare Pages or GitHub Pages, and how `data.json` gets published (the deploy step, not built yet).
- **Legal copy:** the footer text needs a check before launch.
