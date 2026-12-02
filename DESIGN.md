---
name: Evra
description: Every pick signed off before the game, and every result on an open public record.
colors:
  bg-canvas: "#F6F7F9"
  bg-card: "#FFFFFF"
  text-primary: "#09090B"
  text-secondary: "#525866"
  brand-accent: "#2E44FF"
  brand-accent-hover: "#1F33E0"
  border-subtle: "#E2E5EC"
  fill-interactive: "#EFF1F5"
  fill-interactive-hover: "#E4E7EE"
  brand-badge-premium: "#181B20"
  win-text: "#0F7A4D"
  win-bg: "#ECFDF3"
  loss-text: "#C81E2B"
  loss-bg: "#FEF2F2"
typography:
  display:
    fontFamily: "Sofia Sans, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "clamp(38px, 10.4vw, 64px)"
    fontWeight: 800
    lineHeight: 1.02
    letterSpacing: "-0.035em"
    fontFeature: "tnum"
  display-wide:
    fontFamily: "Sofia Sans, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "clamp(52px, 5vw, 68px)"
    fontWeight: 800
    lineHeight: 1.02
    letterSpacing: "-0.035em"
    fontFeature: "tnum"
  headline:
    fontFamily: "Sofia Sans, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "clamp(28px, 7vw, 40px)"
    fontWeight: 800
    lineHeight: 1.08
    letterSpacing: "-0.03em"
    fontFeature: "tnum"
  headline-premium:
    fontFamily: "Sofia Sans, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "clamp(30px, 8vw, 44px)"
    fontWeight: 800
    lineHeight: 1.0
    letterSpacing: "-0.03em"
    fontFeature: "tnum"
  figure-lead:
    fontFamily: "Sofia Sans, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "34px"
    fontWeight: 800
    lineHeight: 1.05
    letterSpacing: "-0.03em"
    fontFeature: "tnum"
  figure-punch:
    fontFamily: "Sofia Sans, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "clamp(28px, 7.6vw, 34px)"
    fontWeight: 800
    lineHeight: 1.0
    letterSpacing: "-0.03em"
    fontFeature: "tnum"
  title:
    fontFamily: "Sofia Sans, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "22px"
    fontWeight: 800
    lineHeight: 1.15
    letterSpacing: "-0.02em"
    fontFeature: "tnum"
  figure:
    fontFamily: "Sofia Sans, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "20px"
    fontWeight: 800
    lineHeight: 1.1
    letterSpacing: "-0.02em"
    fontFeature: "tnum"
  body-lead:
    fontFamily: "Sofia Sans, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "18px"
    fontWeight: 400
    lineHeight: 1.45
    fontFeature: "tnum"
  body:
    fontFamily: "Sofia Sans, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "17px"
    fontWeight: 400
    lineHeight: 1.5
    fontFeature: "tnum"
  row:
    fontFamily: "Sofia Sans, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "16px"
    fontWeight: 800
    lineHeight: 1.25
    letterSpacing: "-0.01em"
    fontFeature: "tnum"
  body-small:
    fontFamily: "Sofia Sans, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.45
    fontFeature: "tnum"
  meta:
    fontFamily: "Sofia Sans, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "14px"
    fontWeight: 600
    lineHeight: 1.4
    fontFeature: "tnum"
  label:
    fontFamily: "Sofia Sans, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "13px"
    fontWeight: 600
    lineHeight: 1.3
    fontFeature: "tnum"
  badge:
    fontFamily: "Sofia Sans, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "12px"
    fontWeight: 800
    lineHeight: 1.0
    letterSpacing: "0.06em"
    fontFeature: "tnum"
rounded:
  control: "6px"
  card: "8px"
  pill: "999px"
spacing:
  gutter: "16px"
  gutter-wide: "32px"
  section: "64px"
  section-wide: "96px"
components:
  button-primary:
    backgroundColor: "{colors.brand-accent}"
    textColor: "{colors.bg-card}"
    typography: "{typography.body}"
    rounded: "{rounded.control}"
    padding: "15px 20px"
  button-primary-hover:
    backgroundColor: "{colors.brand-accent-hover}"
    textColor: "{colors.bg-card}"
    rounded: "{rounded.control}"
    padding: "15px 20px"
  button-secondary:
    backgroundColor: "{colors.bg-card}"
    textColor: "{colors.text-primary}"
    rounded: "{rounded.control}"
    padding: "12px 18px"
  filter-pill:
    backgroundColor: "{colors.fill-interactive}"
    textColor: "{colors.text-secondary}"
    rounded: "{rounded.pill}"
    padding: "8px 16px"
  filter-pill-active:
    backgroundColor: "{colors.brand-accent}"
    textColor: "{colors.bg-card}"
    rounded: "{rounded.pill}"
    padding: "8px 16px"
  card:
    backgroundColor: "{colors.bg-card}"
    textColor: "{colors.text-primary}"
    rounded: "{rounded.card}"
    padding: "16px 18px 18px"
  badge-win:
    backgroundColor: "{colors.win-bg}"
    textColor: "{colors.win-text}"
    typography: "{typography.badge}"
    rounded: "{rounded.pill}"
    padding: "4px 8px"
  badge-loss:
    backgroundColor: "{colors.loss-bg}"
    textColor: "{colors.loss-text}"
    typography: "{typography.badge}"
    rounded: "{rounded.pill}"
    padding: "4px 8px"
  badge-neutral:
    backgroundColor: "{colors.fill-interactive}"
    textColor: "{colors.text-secondary}"
    typography: "{typography.badge}"
    rounded: "{rounded.pill}"
    padding: "4px 8px"
  chip-premium:
    backgroundColor: "{colors.brand-badge-premium}"
    textColor: "{colors.bg-card}"
    typography: "{typography.badge}"
    rounded: "{rounded.pill}"
    padding: "3px 8px"
  premium-card:
    backgroundColor: "{colors.brand-badge-premium}"
    textColor: "{colors.bg-card}"
    rounded: "{rounded.card}"
    padding: "32px"
---

# Design System: Evra

Scope: the public site at `site/` and the private operator desk at `static/` (served by `web_server.py`) share this one system: the same tokens, Sofia Sans and the Evra logo. The desk uses denser sizes (14-15px body, 42px lead figure) but no other colours. Logo files live in `site/brand/` and `static/brand/` (kept byte-identical by `tests/test_evra_brand.py`): `evra-lockup.svg` (header, outlined wordmark, 256x100), `evra-mark.svg` (the E emblem) and `evra-favicon.svg` (square emblem; its black bars turn white on dark browser tabs).

## Overview

**Creative North Star: "The Open Ledger"**

The record is a clean, open statement. Every pick is a white card on a light ground, and every result is a row in a proof table anyone can read. The brand is a high-trust fintech system: light-first and high-contrast, flat white cards lifted by a hairline rather than a shadow, Obsidian type, and one signal colour, Signal Ultramarine, for every action and every link. Emerald and Crimson appear only to say how a pick finished. The page turns down the dark capper template (neon on black, glowing pick cards, a win-rate banner) and the heavy green wall it replaced.

**Key Characteristics:**
- Ground #F6F7F9 under everything; Pure white cards with a 1px Hairline border and an 8px radius.
- Signal Ultramarine is the only accent: Discord buttons, the active filter, links and verifiable pre-game timestamps.
- Results speak in Emerald (win, gains) and Crimson (loss, losses), each as ink on its own wash with a 1px border in the ink.
- Graphite marks Premium: its chip, its tier badge and the premium card.
- One family, Sofia Sans, sentence case, tight display tracking, tabular figures for every number.
- One motion signature: a free play dispatched since your last visit fades its time up once.

## Colors

A light ground, white cards and near-black type, with one blue signal. Colour carries meaning (action, result, tier) and never decorates.

### Primary
- **Signal Ultramarine** (brand-accent, #2E44FF): every action and link: the header and hero Join buttons, the Get free plays tab on each card, the premium CTA, the active filter pill, footer links, and a pre-game timestamp that links to its Discord post. White on it is 6.2:1.
- **Ultramarine, Pressed** (brand-accent-hover, #1F33E0): the hover and press state of ultramarine buttons.

### Secondary
- **Graphite** (brand-badge-premium, #181B20): Premium only: the Premium chip in the record, the Premium tier badge and the premium card, with white text.

### Tertiary
- **Emerald Ink** (win-text, #0F7A4D) on **Emerald Wash** (win-bg, #ECFDF3): WIN badges (with a 1px Emerald border) and positive net units.
- **Crimson Ink** (loss-text, #C81E2B) on **Crimson Wash** (loss-bg, #FEF2F2): LOSS badges (with a 1px Crimson border) and negative net units.

### Neutral
- **Ground** (bg-canvas, #F6F7F9): the page.
- **Pure** (bg-card, #FFFFFF): every card, the header bar, the footer and odd table rows.
- **Obsidian** (text-primary, #09090B): headings, picks, figures and body text.
- **Slate** (text-secondary, #525866): labels, notes, meta lines and the BACKFILLED label (6.3:1 or better on every light surface).
- **Hairline** (border-subtle, #E2E5EC): card borders, dividers, table rules and neutral badge borders.
- **Mist** (fill-interactive, #EFF1F5): inactive filter pills, even table rows, the early-sample note, PUSH / VOID badges, the Free chip and the media frame.
- **Mist, Hover** (fill-interactive-hover, #E4E7EE): inactive pill and secondary button hover.

### Named Rules
**The One Signal Rule.** Ultramarine means "you can act on this": a button, a link, the active filter. It never colours a heading, a figure or a decoration.

**The Result Ink Rule.** Emerald and Crimson only report how a pick finished or which way units moved. A PUSH or VOID is neutral Mist and Slate. Nothing else on the page is green or red, and "Started" is neutral.

**The Graphite Rule.** Graphite is Premium's colour and nothing else's.

## Typography

**Family:** Sofia Sans (self-hosted variable WOFF2, latin and latin-ext), with system-ui fallbacks. One family for everything.

**Character:** a clear, slightly warm grotesque set tight and heavy for headings and figures and open for prose. Sentence case throughout; only result badges are uppercase.

### Hierarchy
- **Display** (800, clamp(38px, 10.4vw, 64px), 1.02, -0.035em): the hero hook only; 48 to 64px from 1080px.
- **Headline** (800, clamp(28px, 7vw, 40px), 1.08, -0.03em): section heads; the premium heading reuses it in white, up to 44px.
- **Lead Figure** (800, 34px, 28px on phones, -0.03em): the three lead totals.
- **Punched Time** (800, clamp(28px, 7.6vw, 34px), -0.03em): a free play's dispatched time, the card's anchor.
- **Title** (800, 22px, -0.02em): a pick's name on a card; the wordmark at 22px.
- **Figure** (800, 20px): odds, book and units on a card; secondary totals at 18 to 20px.
- **Body** (400, 17px, 1.5): prose; the lede at 18px; write-ups at 16px capped at 62ch.
- **Row Pick** (800, 16px): a settled pick's name.
- **Meta** (600, 14px): card headers, game lines, tier lines, table cells.
- **Label** (600, 13px): metric labels, column heads and dt keys, sentence case in Slate.
- **Badge** (800, 12px, 0.06em uppercase for results; 700 sentence case for tier chips).

The ramp is 12, 13, 14, 15, 16, 17, 18, 20, 22, 28 and 34px plus the fluid Display, Headline and Punched Time.

### Named Rules
**The Tabular Rule.** Every number (times, odds, units, records, net, percentages) uses tabular lining figures so columns line up.

**The Sentence Case Rule.** No uppercase labels or eyebrows; only result badges are capitals.

## Layout

Phone-first, one column with a 16px gutter (32px from 760px). On phones the hero is the hook, the lede, full-width Join and View the Verified Ledger buttons, three live stats and then the overview video card; the open free plays follow as their own section. From 1080px the hero splits in two inside 1264px: the copy, buttons and stats on the left, the video card on the right, centred against each other. Free plays, the record, how-it-works and premium sections centre at 1200px; free-play cards sit side by side once each has 380px. Sections are 64px apart (96px from 760px). The record is stacked rows on phones, with the result badge in an 84px left margin, and an 8-column table from 1160px.

## Elevation & Depth

Flat. Cards sit on the ground with a 1px Hairline border and no shadow. The only shadow is a soft ultramarine glow-free drop under a hovered primary button (0 6px 14px -8px rgba(46, 68, 255, .55)), which pairs with a 1px rise.

### Named Rules
**The Hairline Rule.** A border lifts a card, never a shadow; no inset, no glow, no text-shadow.

## Shapes

Controls are 6px (buttons, the early-sample note), cards 8px (cards, the table card, the premium card), the hero video card 20px (radius-showcase, the page's one large media surface), and pills fully round (filter pills, result badges, tier chips, the BACKFILLED label, the video length badge).

## Components

### Buttons
- **Primary** (ultramarine, white 700 label, 6px): Join Discord in the header, Join the Discord under the hook (full width on phones), Get free plays on each card, and Ask about premium. Hover: Ultramarine, Pressed, a 1px rise and a soft ultramarine drop; press returns.
- **Secondary** (white, Hairline border, Obsidian label): Show every pick. **Retry** uses Mist.

### Filter
Pills with a 6px gap. Inactive: Mist with Slate text; hover darkens the Mist and the text to Obsidian. Active (aria-pressed): Ultramarine with white text.

### Free-play card (signature)
A white card: a Slate header line (Free play, No.), the dispatched time as the anchor with a Mist "Dispatched" pill, the pick as a Title, a meta line, a three-cell row (odds, book, units) ruled in Hairline, the game line with a neutral Started pill once it starts, an optional write-up, and a full-width ultramarine Get free plays button.

### Totals and tiers
White cards. Three lead figures and three secondary figures divided by Hairlines; positive net units in Emerald, negative in Crimson. Tier cards carry their name as a pill: Free in Mist and Slate, Premium in Graphite and white.

### Record table
One white card holding the table, rows edge to edge. Column heads in Slate 13px over a Hairline; rows alternate Pure and Mist with Hairline rules. Result badges: WIN in Emerald on its wash with an Emerald border, LOSS in Crimson on its wash with a Crimson border, PUSH and VOID in Slate on Mist with a Hairline border. Tier chips: Free in Mist, Premium in Graphite.

### Pre-game timestamp
A recorded time is Obsidian text. A backfill's time that links to its Discord post is Ultramarine, underlined and followed by a drawn opens-elsewhere icon. A backfill with no pre-game time shows a BACKFILLED pill in Slate with a Hairline border.

### Hero stats
Three figures under the hero buttons, from the record in data.json: Record, Net units (Emerald or Crimson by sign) and Settled picks, divided by Hairlines under a Hairline rule. A dash stands in until the data loads, or when it can't.

### Video showcase
The overview video in a 16:9 Obsidian (#09090B) card with a 20px radius. Its poster is a dimmed frame from the video with the title top-left, a 76px Ultramarine play button in the centre and the length in a Graphite pill under it. Pressing play swaps the poster for the video in the same frame, playing with sound and native controls.

### Premium card
The one dark block: Graphite with white text, white-at-76% prose, ruled facts and an ultramarine CTA.

### Focus
A 2px Ultramarine outline with a 2px offset everywhere; white on the premium card.

## Do's and Don'ts

### Do:
- **Do** set every surface from the brand tokens in `site/styles.css`; tests pin their exact values.
- **Do** lift cards with the Hairline border alone.
- **Do** use Ultramarine for every action and link, and for nothing else.
- **Do** use Emerald and Crimson only for results and net units.
- **Do** set every number with tabular figures.
- **Do** keep the motion to the one fade-up on a newly dispatched free play, and remove it under reduced motion.

### Don't:
- **Don't** add heavy shadows, glows, gradients, neon or card-stock textures.
- **Don't** use uppercase eyebrows or kickers above headings.
- **Don't** colour a whole row or card by result; the badge carries it.
- **Don't** use Graphite for anything but Premium.
- **Don't** use a glyph or emoji as an icon; icons are drawn SVG.
