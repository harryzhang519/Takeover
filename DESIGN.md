---
name: Breeze Bets
description: Every pick punched in before the game. Every result stays on the rack.
colors:
  wall: "#2F5D4F"
  wall-deep: "#23473C"
  wall-floor: "#1B3A31"
  housing: "#285143"
  glass: "#0F1C17"
  steel: "#A9AFB2"
  steel-hi: "#D5D9DA"
  steel-lo: "#7D8487"
  card: "#E8DCB5"
  card-lit: "#F1E7C6"
  card-rule: "#BBA977"
  premium: "#EBC4B9"
  premium-rule: "#C99A8D"
  ink: "#2B2620"
  ink-2: "#5A5143"
  ink-2-on-premium: "#6A3B32"
  violet: "#4B3C8F"
  red: "#A62D25"
  cream: "#F1E9CF"
  mist: "#BCDCC6"
  wall-hairline: "rgba(196, 214, 203, .35)"
typography:
  display:
    fontFamily: "Sofia Sans Extra Condensed, Arial Narrow, sans-serif"
    fontSize: "clamp(40px, 11.4vw, 84px)"
    fontWeight: 850
    lineHeight: 0.9
    letterSpacing: "0.005em"
  display-wide:
    fontFamily: "Sofia Sans Extra Condensed, Arial Narrow, sans-serif"
    fontSize: "clamp(64px, 6.4vw, 92px)"
    fontWeight: 850
    lineHeight: 0.9
    letterSpacing: "0.005em"
  key-wide:
    fontFamily: "Sofia Sans Extra Condensed, Arial Narrow, sans-serif"
    fontSize: "30px"
    fontWeight: 850
    lineHeight: 1
  headline:
    fontFamily: "Sofia Sans Extra Condensed, Arial Narrow, sans-serif"
    fontSize: "clamp(32px, 8.6vw, 60px)"
    fontWeight: 850
    lineHeight: 0.92
  title:
    fontFamily: "Sofia Sans, system-ui, sans-serif"
    fontSize: "25px"
    fontWeight: 800
    lineHeight: 1.08
    letterSpacing: "-0.01em"
  body:
    fontFamily: "Sofia Sans, system-ui, sans-serif"
    fontSize: "17px"
    fontWeight: 400
    lineHeight: 1.5
  body-writeup:
    fontFamily: "Sofia Sans, system-ui, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.5
  body-note:
    fontFamily: "Sofia Sans, system-ui, sans-serif"
    fontSize: "15.5px"
    fontWeight: 400
    lineHeight: 1.5
  body-meta:
    fontFamily: "Sofia Sans, system-ui, sans-serif"
    fontSize: "14.5px"
    fontWeight: 400
    lineHeight: 1.5
  sign:
    fontFamily: "Sofia Sans Extra Condensed, Arial Narrow, sans-serif"
    fontSize: "15px"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "0.07em"
  label-chip:
    fontFamily: "Sofia Sans Extra Condensed, Arial Narrow, sans-serif"
    fontSize: "12px"
    fontWeight: 800
    lineHeight: 1
    letterSpacing: "0.1em"
  label:
    fontFamily: "Sofia Sans Extra Condensed, Arial Narrow, sans-serif"
    fontSize: "13px"
    fontWeight: 700
    lineHeight: 1
    letterSpacing: "0.14em"
  numeral-punch:
    fontFamily: "Martian Mono, ui-monospace, monospace"
    fontSize: "clamp(28px, 7.9vw, 38px)"
    fontWeight: 700
    lineHeight: 1
    letterSpacing: "-0.03em"
    fontFeature: "tnum"
  numeral:
    fontFamily: "Martian Mono, ui-monospace, monospace"
    fontSize: "19px"
    fontWeight: 700
    lineHeight: 1.1
    letterSpacing: "-0.02em"
    fontFeature: "tnum"
  numeral-small:
    fontFamily: "Martian Mono, ui-monospace, monospace"
    fontSize: "13.5px"
    fontWeight: 500
    lineHeight: 1.4
    fontFeature: "tnum"
rounded:
  stamp: "2px"
  slip: "3px"
  card: "4px"
  control: "5px"
  button: "6px"
  window: "10px"
  housing: "18px"
  housing-foot: "14px"
  throat: "7px"
spacing:
  gutter: "16px"
  gutter-wide: "32px"
  section: "72px"
  section-wide: "104px"
components:
  button-join:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    typography: "{typography.headline}"
    rounded: "{rounded.button}"
    padding: "14px 18px 13px"
  button-join-hover:
    backgroundColor: "{colors.card-lit}"
  button-join-ink:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.premium}"
    rounded: "{rounded.button}"
    padding: "14px 18px 13px"
  button-join-ink-hover:
    backgroundColor: "{colors.violet}"
    textColor: "{colors.cream}"
  plate-join:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.card}"
    rounded: "{rounded.card}"
    padding: "9px 12px 8px"
  plate-join-hover:
    backgroundColor: "{colors.violet}"
  card-tab:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.card}"
    padding: "14px 16px 13px"
  card-tab-hover:
    backgroundColor: "{colors.violet}"
  button-outline-wall:
    textColor: "{colors.cream}"
    rounded: "{rounded.control}"
    padding: "12px 16px 11px"
  filter-segment:
    textColor: "{colors.cream}"
    rounded: "{rounded.control}"
    padding: "9px 14px 8px"
  filter-segment-pressed:
    backgroundColor: "{colors.cream}"
    textColor: "{colors.ink}"
  time-card:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    rounded: "{rounded.card}"
    padding: "16px 16px 0"
  time-card-premium:
    backgroundColor: "{colors.premium}"
    textColor: "{colors.ink}"
    rounded: "{rounded.slip}"
    padding: "20px 18px 18px"
  tier-chip-free:
    textColor: "{colors.ink-2}"
    typography: "{typography.label-chip}"
    rounded: "{rounded.stamp}"
    padding: "2px 5px 1px"
  tier-chip-premium:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.premium}"
    rounded: "{rounded.stamp}"
    padding: "2px 5px 1px"
  result-stamp:
    rounded: "{rounded.stamp}"
    padding: "3px 5px 2px"
    width: "50px"
  steel-pocket:
    backgroundColor: "{colors.steel-lo}"
    rounded: "{rounded.card}"
    padding: "8px 8px 0"
  clock-housing:
    backgroundColor: "{colors.housing}"
    rounded: "{rounded.housing}"
    padding: "12px 12px 18px"
  clock-window:
    backgroundColor: "{colors.glass}"
    rounded: "{rounded.window}"
  plate:
    backgroundColor: "{colors.steel}"
    textColor: "{colors.ink}"
    padding: "10px 16px"
---

# Design System: Breeze Bets

Scope: this records the public site at `site/` only. The operator desk at `static/` (served by `web_server.py`) is an internal tool with an older look and is out of scope.

## Overview

**Creative North Star: "The Punch Clock"**

Every pick is an office time card. It is punched in before the game and punched out with its result, and it never leaves the rack. The page is an enamel-green office wall. A green clock housing holds the footage, or the live dial when there is none, behind a steel-bezeled glass window. Manila card stock carries every pick and every total; the result stamp and the Free / Premium chip say what each one is, and pink stock is kept for the premium sign-up card. Violet ribbon ink records punched times and wins, red ribbon ink records losses, and near-black print sets everything else. Flat brushed steel makes the name plate across the top, the slot the cards come out of, and the pocket that holds the record.

The density is that of an office form: ruled columns, printed condensed labels, machine-printed mono numerals, and one dominant element per card (the violet punched time). Materials stay physical but flat, as solid card stock with a single soft drop to lift it off the wall. Gradients, glows and neon are absent. The page turns down the capper template of a neon "lock" hero over a row of glowing pick cards and a win-rate banner.

**Key Characteristics:**
- Enamel-green wall as the page ground; cream text on the wall, near-black ink on card stock.
- Tier is shown in print, not stock: a Free chip, an ink PREMIUM chip or badge. Pink is never a row or slip colour, because pink-on-a-row reads as a loss at a glance.
- Violet ink is the "punched" voice (times, wins, the clock hub); red ink is used only for losses, negatives and "Started".
- Condensed uppercase grotesque for print, Martian Mono with tabular figures for every time and number, and Sofia Sans for prose.
- Rubber-stamp marks (outlined, uppercase, rotated 1.5 to 2 degrees) for punches and results.
- One motion signature: the punch stamp lands once on a card punched since your last visit.

## Colors

An enamel-green office with cream paper stock and two ribbon inks. Colour carries meaning (tier, ink, direction) and never decorates.

### Primary
- **Enamel Wall Green** (wall): the page ground and the browser theme colour. It owns every viewport.
- **Clock Housing Green** (housing): the raised clock body, one step darker than the wall.
- **Wall Shadow Green** (wall-deep): the band behind the record rack, marking it as a recessed bay in the wall.
- **Floor Green** (wall-floor): the footer base plate and the scrollbar track.

### Secondary
- **Manila Card Stock** (card): free-play time cards, the totals card, the how-it-works time card, the free tier slip, ledger rows, the primary Join button, and the skip link.
- **Lit Manila** (card-lit): the primary Join button's hover stock, one step lighter than manila.
- **Manila Rule** (card-rule): ruled columns and row dividers on manila (1.5px solid; dashed above write-ups).
- **Premium Pink Stock** (premium): the premium sign-up card only. It also serves as text on ink for the premium chip and the ink Join button.
- **Pink Rule** (premium-rule): ruled dividers on pink stock.

### Tertiary
- **Violet Ribbon Ink** (violet): punched times, the IN and OUT keys, WIN stamps, the "punched in" ledger column, the clock hub, the dial date, hover on ink buttons, text selection and the caret, and focus rings on card stock.
- **Red Ribbon Ink** (red): LOSS stamps, negative net units and ROI, and the "Started" badge. It means only that something went against the pick.

### Neutral
- **Ribbon Black** (ink): all print on card stock, ink buttons and the card tab, the premium chip, and positive values.
- **Faded Ink** (ink-2): printed labels, metadata, rules under card headers, the free chip, and PUSH and VOID stamps.
- **Faded Ink on Pink** (ink-2-on-premium): ink-2 is rescoped to a pink-tinted brown on the premium card so secondary print stays warm, not grey.
- **Cream** (cream): headlines and text on the wall, outline controls on the wall, and the focus ring on the wall.
- **Mist** (mist): ledes, section notes and footer body on the wall.
- **Wall Hairline** (wall-hairline): the 1px rule above the hero tagline, a translucent mist line on the clock housing.
- **Clock Glass** (glass): the window behind footage or the dial.
- **Steel / Steel Highlight / Steel Shadow** (steel, steel-hi, steel-lo): the name plate, window bezel, card slot and ledger row separators (steel); the record pocket, plate underline and scrollbar thumb (steel-lo). steel-hi is declared but sparsely used.

### Named Rules
**The Card Stock Rule.** Every pick and every total is manila stock: time card, tier slip, ledger row. Tier is printed, not dyed: a Free chip, and an ink PREMIUM chip on rows and an ink PREMIUM badge on the premium tier slip. Result is the stamp (violet WIN, red LOSS, faded PUSH / VOID). Pink stock is reserved for the premium sign-up card, so no row or total is ever tinted in a way that reads like a loss. A backfilled play with a pre-game time from its original Discord post shows that time in violet like any punch, dotted-underlined as a link to the post when there is one. One with no pre-game time carries a BACKFILLED label in ink-2 inside a dashed 1.5px box instead, never violet ribbon ink.

**The Ribbon Ink Rule.** Positive values print in ink (near-black) with the sign carrying direction: "+1.95u", "−2.00u", using a true minus (U+2212). Negatives are red ribbon ink. Zero and missing values ("—") stay plain ink. Nothing is green: the wall owns green, so green never means "up".

**The Violet Punch Rule.** Violet is the colour of a recorded time and a win. It is not a general link or accent colour.

## Typography

**Display Font:** Sofia Sans Extra Condensed (with Arial Narrow, sans-serif)
**Body Font:** Sofia Sans (with system-ui, sans-serif)
**Label/Mono Font:** Martian Mono (with ui-monospace, monospace)

All three are variable WOFF2 files, self-hosted in `site/fonts/` and split into latin and latin-ext subsets. The condensed and mono latin files are preloaded.

**Character:** a condensed office-form grotesque for everything printed on the form, a machine-print mono for anything a clock or ledger would stamp, and a plain humanist sans for the sentences people actually read.

### Hierarchy
- **Display** (850, clamp(40px, 11.4vw, 84px), 0.9; 64 to 92px at 1080px and up; uppercase): the hero hook only. The premium card's heading uses the same treatment in ink.
- **Display, wide** (850, clamp(64px, 6.4vw, 92px), 0.9): the hero hook from 1080px, beside the sticky clock.
- **Key, wide** (condensed 850, 30px, uppercase): the plate name from 760px (26px below) and the how-it-works SCAN, SIZE, IN and OUT keys from 1080px (24px below).
- **Headline** (850, clamp(32px, 8.6vw, 60px), 0.92, uppercase): section heads on the wall.
- **Title** (Sofia Sans 800, 25px, 1.08, -0.01em): the pick name on a time card. Ledger picks use 16.5px.
- **Body** (Sofia Sans 400, 17px, 1.5): ledes and prose, ledes capped at 36ch. Smaller body steps: write-ups and how-it-works copy at 16px (capped at 62ch), section notes and the game line at 15.5px, and card metadata, tier lines and the early-sample note at 14.5px.
- **Sign** (condensed 700, 15px, 1.2, 0.07em, uppercase): the tagline in the hero and its footer sign-off.
- **Label** (condensed 700, 12.5 to 13px, 0.14em, uppercase): card-print headers, column heads (dt and th), and helpline keys. Button and chip labels use the same family at 800 to 850 with 0.06 to 0.1em tracking.
- **Numeral, punch** (Martian Mono 700, clamp(28px, 7.9vw, 38px), -0.03em): the punched-in time.
- **Numeral** (Martian Mono 700, 19 to 32px, -0.02 to -0.03em): odds, units, totals, tier records.
- **Numeral, small** (Martian Mono 500, 12 to 14px; 12.5px in phone rack slips): decimal odds, ledger odds, units and timestamps.

### Named Rules
**The Machine Print Rule.** Every time, odds, unit and percentage is set in Martian Mono with tabular figures. Prose numbers inside sentences are the exception.

**The Printed Label Rule.** Condensed type is always uppercase at weight 700 or more. Small labels (under 20px) are letter-spaced 0.06 to 0.14em; display sizes run tight (0 to 0.05em).

## Layout

Phone-first, single column, with a 16px gutter and 72px between sections. At 760px the gutter becomes 32px and the section gap 104px. At 1080px the front becomes a two-column grid (1.2fr / minmax(360px, .8fr), 48px gap, max 1280px): the clock sticks on the left (top 24px) and the card rack scrolls on the right. Lower sections cap at 1200px, centred. The footer base plate splits into two columns at the same width.

On phones the first free-play card overlaps the bottom of the clock (-24px) and rises out of a dark "throat" slot, so the open-plays heading is screen-reader-only there. From 760px a flat steel pocket lip (10px tall, with a steel-lo underline) replaces the throat and the heading shows. The ledger is a stacked slip per row on phones: the result stamp sits absolutely 8px from the left in a 70px margin, the cells wrap with a 4px 8px gap, the pick wraps, and inline labels name In and Game. From 1160px it becomes a real 8-column table, and the labels hide. Premium facts stack on phones and become three ruled columns from 560px. Tier slips also go to two columns from 560px.

## Elevation & Depth

Flat surfaces with one shared lift. Card stock, the housing, totals, tier slips and the Join button share a single soft drop that lifts paper off the wall. The clock window and the throat are recessed with inset shadow. Nothing glows, and no shadow is a hard offset.

### Shadow Vocabulary
- **Lift** (`box-shadow: 0 14px 28px -14px rgba(8, 20, 16, .7), 0 2px 4px -2px rgba(8, 20, 16, .5)`): every object resting on the wall (housing, time cards, totals, tier slips, how-it-works card, premium card, primary Join button).
- **Window recess** (`box-shadow: inset 0 0 0 1px #4E5558, inset 0 10px 24px rgba(0, 0, 0, .55)`): the clock window only.
- **Throat recess** (`box-shadow: inset 0 3px 5px rgba(0, 0, 0, .7)`): the card slot at the housing's bottom edge, on phones.
- **Ink bleed** (`text-shadow: .4px .25px 0 rgba(75, 60, 143, .45), 0 0 1px rgba(75, 60, 143, .35)`): violet punched times, to read as ribbon ink on paper.

### Named Rules
**The One Lift Rule.** There is one elevation. Paper on the wall gets the lift, and nothing gets more. Hover raises the Join button by 2px rather than deepening its shadow.

## Shapes

Small, near-square corners, because it is paper stock. Stamps and chips are 2px; slips and the premium card 3px; time cards 4px (2px at the top, and 0 on the first card where it leaves the slot); outline controls 5px; the Join button 6px. Only the clock is soft: a 10px window inside an 18px/18px/14px/14px housing, with a 7px-radius pill throat at its foot on phones. Ruled lines are 1.5px (2px under card-print headers and on outline controls), solid for columns and dashed for the write-up and early-sample notes. Stamps rotate -1.5 to -2 degrees, the only off-axis geometry.

## Components

### Buttons
- **Join (primary):** manila stock on the wall, ink text, condensed 850 at 21px uppercase with 0.05em tracking, 6px corners, the lift. Hover raises 2px and lightens the stock to #F1E7C6, with a 0.18s cubic-bezier(.16, 1, .3, 1) transition. Active returns to rest. It is full-width inside the housing.
- **Join, ink variant:** on pink stock, an ink button with pink text. Hover turns it violet with cream text.
- **Plate Join:** a small ink pill on the steel plate (4px corners, condensed 800 at 15px). Hover turns it violet.
- **Card tab:** the ink strip that ends every free-play card, bleeding to the card's edges with only the bottom corners rounded (0 0 4px 4px). Its text is manila. Hover turns it violet.
- **Outline on the wall:** "Show every pick". A 2px cream outline with 5px corners and cream condensed text. Hover tints it with cream at 12%. It is full width on phones and auto width from 760px.
- **Retry:** a 2px ink outline on card stock, 4px corners.

### Filter
A segmented control on the wall: a 2px cream outline with 5px corners, and segments split by 2px cream rules. The pressed segment (`aria-pressed="true"`) fills cream with ink text. Unpressed segments hover with the 12% cream tint.

### Tier chip
- **Free:** a 1.5px faded-ink outline with faded-ink text.
- **Premium:** solid ink with pink text.
- Both use condensed 800 at 12px uppercase with 0.1em tracking, 2px 5px 1px padding and 2px corners, with no outer margin. The chip repeats the stock colour; it never replaces it.

### Time card (signature)
Manila stock with the lift. Top to bottom: a card-print header (condensed labels, "Free play" and the card number, over a 2px faded-ink rule); the punch stamp; the pick in Sofia Sans 800; faded-ink metadata; a three-column ruled grid (odds, book, units), with mono numerals and the book in sans; the game time; an optional dashed-ruled write-up; and the ink tab. The how-it-works card, the totals card and the premium card reuse the card-print header and ruled rows. The empty state keeps the card's form with a blank punch.

### Punch stamp
An outlined IN key (2px currentColor, 2px corners, condensed 850) beside the time in Martian Mono and the date in small mono uppercase. It is all violet, rotated -1.5 degrees, with the ink-bleed text shadow. When blank (no play), it is faded ink at 70% opacity with "--:--". On a card punched since the viewer's last visit (tracked in localStorage), it lands once: scale 1.35 to 1 with blur 2px to 0, over 0.46s on cubic-bezier(.16, 1, .3, 1) after a 0.35s delay. With reduced motion it simply appears.

### Result stamp
WIN, LOSS, PUSH or VOID in a 2px currentColor box at least 50px wide, rotated -2 degrees, condensed 850 at 15px. WIN is violet, LOSS is red, and PUSH and VOID are faded ink. The "Started" badge on a live card uses the same form at 1.5px in red.

### Rack slip and table
Each settled pick is a slip in its tier's stock. On phones it is a flex-wrapped, square-cornered slip with a 4px steel top lip (the rack slot) and no radius, the stamp in a 70px left margin, the net right-aligned in mono, and odds, units, punched-in and game time at 12.5px. From 1160px it becomes a table on manila: condensed faded-ink column heads over a 2px rule, and 3px steel rules between rows. Every row is manila; the chip names the tier. Numbers are right-aligned mono. "Punched in" is violet.

### Steel pocket
The rack holder: a flat steel-lo frame with 4px corners and an 8px inset (10px from 760px) that frames the ledger like a wall rack.

### Clock housing and window
A housing-green body with soft corners and only the lift (no bevel). It holds the window, the hook, the lede, the tagline and Join, and on phones a recessed throat at its foot. The window is clock glass inside a 5px steel bezel, with 10px corners and a 16:9 aspect (9:16 for portrait footage, capped at 60svh tall). Without footage it shows an SVG dial: a cream face with a steel rim, ink ticks and hands, the brand in condensed type, the date in violet mono, and a violet hub. A small translucent glass Pause toggle sits bottom-right when footage plays.

### Plate and base plate
The header is a flat steel field with no gradient: the uppercase condensed name in ink, a 1px steel-lo underline, and the Join pill. The footer is a floor-green base plate with mist body text, a cream age line, cream condensed help keys and links, and the tagline repeated as the footer sign-off.

### Focus
A 3px cream outline offset by 3px on the wall. It switches to violet on card stock (cards, totals and the premium card).

## Do's and Don'ts

### Do:
- **Do** show tier by card-stock colour: manila (card) for free and pink (premium) for premium, on every card, slip and row.
- **Do** print positive values in ink with an explicit "+" and negatives in red ink with a true minus (U+2212); leave zero and "—" in plain ink.
- **Do** set every time, odds, unit and percentage in Martian Mono with tabular figures.
- **Do** keep the punched time the one dominant element on a time card.
- **Do** use the single lift shadow for paper on the wall, and inset shadow only for the clock window and throat.
- **Do** keep the tagline to once per place: once in the hero and once as the footer sign-off.
- **Do** rescope faded ink to the pink-tinted brown (ink-2-on-premium) on pink stock.

### Don't:
- **Don't** use green to mean "up" or "win". Green is the wall.
- **Don't** put a one-sided accent bar (border-left or border-top stripe) on a rounded box. The steel top edge on phone ledger rows is a square-cornered rack slot, not an accent stripe.
- **Don't** add glows, neon, gradients or hard offset shadows; the page refuses the neon "lock" capper template.
- **Don't** use violet as a generic link or accent colour. It means punched or won.
- **Don't** repeat the tagline within one place, or add kickers or eyebrows above section headlines. Card-print headers belong on card stock only, as the form's printed heading.
- **Don't** animate anything but the one stamp landing. Honour reduced motion by removing it.
