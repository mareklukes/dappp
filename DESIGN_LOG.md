# DESIGN_LOG – DAPPP UI redesign

## Summary

**What changed.** DAPPP went from a stock Qt form layout to an iOS-style app built on one design system
(`dappp/ui/theme.py` tokens → `style.py` style sheet → `components.py` widgets, `icons.py` line icons):

- **Today (main window):** large title with the date, a Score / Streak card, a timer card (category,
  description, big light digits, one primary Start button; Pause / Stop appear only while recording, with a red
  recording dot), a calendar-style 30-day heatmap with "See All", inset grouped lists for standing goals, tasks and
  long-term goals, and a bottom tab bar with line icons. The nav bar collapses on scroll.
- **History:** segmented control (30 Days / 90 Days / Year), GitHub-style heatmap in a card (scrolls for a year),
  and the stats as a grouped list instead of a run-on sentence.
- **Day detail:** date as the large title, a score card with breakdown rows, category bars, goal check marks
  and entries as list rows. Edit / Done sit in the nav bar.
- **Entries:** a day switcher card (‹ Yesterday ›, with a calendar popover), entries as rows (tap to edit), `+` to
  add, and an empty state with an action. Delete moved into the edit sheet, in red.
- **Goals:** a segmented Standing / Long-term control, rows with outline type icons, a "Show Archived" switch, and
  edit sheets that hold Archive and Delete.
- **Settings:** categories as rows (colour dot, Productive / Unproductive), an edit sheet with an iOS colour-swatch
  picker and switches, a streak "Minimum score" row, and a compact data path.
- **Sheets** (entry, goal, long-term goal, category, progress) all use Cancel · Title · Save/Add with grouped
  sections, iOS switches and a painted iOS slider.
- Full dark mode (true black, elevated #1C1C1E / #2C2C2E surfaces) that follows the system live.
- Behaviour is unchanged. The data layer and controller weren't touched, and all 56 tests pass.

**Screenshots.** Before: `design/before/`. After: `design/final/` (light + dark, 390×844, plus `-full` images of
the whole scrollable page). States: `design/final-empty/` (fresh database) and `design/final-small/`
(375×667 with very long titles). Rounds 1–5: `design/round-N/`. Re-create any set with
`QT_QPA_PLATFORM=cocoa .venv/bin/python tools/screenshots.py design/<folder> [--empty] [--small --long]`.

**What I'd still improve.**
- Secondary screens are separate windows. A single window with a navigation stack (push History, Entries, … with a
  back button) would be the fully iOS answer, but it changes how the app works, so I left it as a decision for you.
- Qt can't blur the content behind the bars, so they use the iOS bar colour at 94 % opacity instead of a live material.
- Swipe-to-delete on rows and spring animations for list changes (rows appear and disappear instantly).
- The timer's date/time fields are typed rather than iOS wheel pickers.
- The tray (menu bar) menu stays native macOS, which is correct there.


## How screenshots are made

DAPPP is a desktop app built with PySide6 (Qt), not a web or native iOS app, so neither Playwright nor
`simctl` applies. `tools/screenshots.py` builds every window against a throw-away database
full of demo data (about 4 months) and renders it with `QWidget.grab()` on the real macOS (cocoa) platform,
once with the light and once with the dark colour scheme. Nothing appears on screen and the user's real
database is never touched. The images are 2× (Retina).

```
QT_QPA_PLATFORM=cocoa .venv/bin/python tools/screenshots.py design/round-N
```

The main window is rendered at 390×844 (iPhone viewport, as asked). Secondary windows render at
their own size.

## Before – critique (design/before/)

Overall: the app is a stock Qt/macOS form layout. There's no visual system at all: no surfaces, no grouping,
sizes scaled from the default font by random factors (×2.4, ×1.4, ×1.3, ×2.6, ×0.85, ×0.8), and spacing that comes from
whatever the layout default happens to be. It looks like a prototype, not a product, and nothing about it feels iOS.

### 01/02 Main window
- **No hierarchy between sections.** Score, timer, heatmap, goals, tasks and long-term goals are stacked on one
  grey background with sunken 3D `HLine` separators. Everything has the same weight, so the eye has nowhere to land.
- **Header is unbalanced.** "Today's score / 92" on the left, "Streak / 🔥 1 day / days with score ≥ 60" on the
  right with three different alignments. The 🔥 emoji is used as an icon.
- **Timer controls look like a settings form.** A native combo, a full-width rectangle text field with a square
  border, then three equal buttons where two are always disabled (dead grey shapes). Start is not visually primary.
- **Clock** is bold and proportional (digits jump while counting), and "Not running" is low contrast.
- **Heatmap** floats left-aligned with no container. Weekday/month labels are tiny grey text. The legend is cramped.
- **Goals and tasks** use square macOS checkboxes, rows are packed (2 px spacing), "· 25/30 min" is glued to the
  title. Delete buttons are boxed `×` glyphs with a frame.
- **"Add a task" field** is a bare rectangle.
- **Long-term goals are cut off** behind the bottom bar, and their progress bar is the native one with a "%p %" label.
- **Bottom bar**: four equal bordered push buttons with no icons. It reads as a dialog footer, not as navigation.
- **Dark mode**: grey (#2B2B2B-ish) everywhere, not true iOS black/elevated surfaces. Text fields are near-black
  rectangles on grey, and the buttons are flat grey slabs.

### 03 History
- "Period:" label + combo box instead of a segmented control.
- Stats are one long run-on sentence of `·`-separated values wrapping mid-phrase ("Best day:\n10 Sep (100)").
- No container or grouping, the hint text is lowest contrast, and the window is oversized with a large empty margin.

### 04 Day detail
- Date title and score fight for attention at the same baseline. The score has no label ("46" of what?).
- The explanation is a formula in grey ("Base = 0.7 × 33 + 0.3 × 75 = 45.8"), not a breakdown.
- Goals use ✔/✗ text glyphs. The entries table has a desktop grid, column headers, truncated "Descriptior" header and
  "Physic…" cells, and a large empty white rectangle.
- "Edit entries…" / "Close" push buttons look like a modal from 2005.

### 05 Entries
- ◀ ▶ text-glyph buttons, a date edit with a blue native stepper, and a "Today" push button with four different
  control styles in one row.
- Spreadsheet table with 6 columns, vertical grid lines and "Source: manual" (internal data exposed).
- Disabled Edit/Delete buttons always visible. Delete is not red.

### 06 Entry dialog, 09 Goal dialog, 10 Long-term goal dialog
- Classic right-aligned "Label:" forms with colons, fields of different widths (Title field shorter than the combos),
  native spin boxes, a placeholder that truncates ("e.g. Finish the DA…") and a checkbox floating between rows.
- No title in the dialog itself, Save isn't visually primary, and Cancel and Save are identical.

### 07/08 Goals
- Tab widget with native tabs, then a 4-column grid table ("Checkbox / tick off daily") and four equal buttons
  (Add goal…, Edit…, Archive, Delete) with no hierarchy. Destructive actions are not distinguished.

### 11 Settings
- QGroupBox titles, a grid table with hex colour codes as button labels (#4C8BF5), and centred checkboxes in table
  cells.
- "Streak threshold" form row is indented to the middle of the window. Long help texts in light grey run edge
  to edge.
- The raw database path is shown as body text.

### Cross-cutting
- No type scale (at least 8 sizes), no spacing grid, no surfaces, no accent colour discipline (native blue + heatmap
  green + random grey).
- Text glyphs and emoji used as icons (🔥 ✕ ◀ ▶ ✔ ✗).
- Disabled controls are shown instead of hidden or made contextual.
- Dark mode is "grey mode".

## Design system (built before round 1)

- `dappp/ui/theme.py` holds the tokens: light and dark colour sets (grouped background #F2F2F7 / #000, surfaces
  #FFF / #1C1C1E / #2C2C2E, labels, secondary labels, separators, fills, one accent #007AFF / #0A84FF, plus
  system red / orange / green for semantics), the iOS type scale (Large Title 34 … Caption 11, plus one
  "display" size for the timer digits), the 8 pt grid (16 pt margins, 44 pt rows, 28 pt section gap) and radii
  (12 cards and big buttons, 8 controls).
- `dappp/ui/style.py` generates the whole Qt style sheet and palette from those tokens and reinstalls them when
  the system switches between light and dark mode. Components choose looks only through properties such as
  `variant="filled"`, `role="headline"` and `tone="secondary"`. Values aren't hard-coded in widgets.
- `dappp/ui/icons.py` has thin-stroke line icons (24 grid, 1.75 stroke) drawn as SVG and tinted at render time,
  so there are no emoji or text glyphs as icons.
- `dappp/ui/components.py` has Screen (large title that collapses into a compact nav bar on scroll, optional bottom
  bar), Section / Card / Row (inset grouped lists), ToggleSwitch, SegmentedControl (animated pill),
  IconButton, TabBarButton, and Sheet (Cancel · Title · Save).
- Decision: **Fusion style + own style sheet on every platform** instead of the native macOS style, so the app
  looks the same and is fully controllable on macOS and Windows.
- Decision: **keep separate windows** (History, Entries, Goals, Settings) instead of turning the app into one
  navigation stack. That's how the app (and its tests) already work, and it's normal for a desktop app. Each
  window is phone-width (390 pt) and built from the same components, so they read as screens of one app.
- Decision: tables were replaced by inset grouped lists. Tap a row to edit it in a sheet, and destructive actions
  live in the sheet (red, separated), the way iOS handles it.
- Decision: the main heatmap became a **calendar month grid** (weeks as rows, day numbers in the cells). The
  GitHub-style layout stays in History, where long periods need it.
- Limitation: Qt can't blur what's behind a widget, so the bars use the iOS bar colour at 94 % opacity plus a
  hairline (the visual result of the iOS material on a plain background).

## Round 1 (design/round-1/)

Scores: H = hierarchy, S = spacing & alignment, T = typography, C = colour restraint, K = consistency,
N = native feel, D = dark mode.

| Screen | H | S | T | C | K | N | D |
|---|---|---|---|---|---|---|---|
| Main (idle / running) | 8 | 7 | 8 | 7 | 7 | 8 | 8 |
| History | 8 | 7 | 8 | 7 | 8 | 8 | 8 |
| Day detail | 7 | 8 | 8 | 8 | 8 | 8 | 8 |
| Entries | 8 | 8 | 8 | 9 | 8 | 8 | 8 |
| Entry sheet | 8 | 8 | 8 | 9 | 8 | 8 | 8 |
| Goals | 8 | 8 | 8 | 8 | 7 | 8 | 8 |
| Goal sheet | 8 | 8 | 8 | 9 | 8 | 8 | 8 |
| Long-term goal sheet | 7 | 7 | 8 | 9 | 8 | 7 | 8 |
| Settings | 8 | 7 | 8 | 9 | 8 | 8 | 8 |

What an Apple designer would call out first:
1. **Separators are too heavy.** They're 1 pt (2 device px) and one runs edge-to-edge above the clock in the timer card.
   iOS hairlines are 1 device pixel and only appear between list rows.
2. **The calendar heatmap shouts.** Large, fully saturated green tiles are the loudest thing on the screen, louder
   than the Start button. The History heatmap clips the "Dec" label and today's ring.
3. **Slider knob is clipped** in the long-term goal sheet, which looks broken.
4. **Semantic icons are mixed up.** On Goals, a filled blue check reads as "done" when it means "checkbox goal".
   The Data row shows a raw temp path in three wrapped lines with an odd tray icon.
5. **Labels that say nothing.** "today" under the score (the screen is already *Today*), "Friday, 2026" under the
   day title, and "3/4 done (75 %)" copied from the formula text.

Next: device-pixel hairlines, no separator above free content blocks, calmer heatmap (smaller cells, softer ramp,
fixed clipping), slider fix, outline icons for goal types, a compact data path, and meaningful captions.

## Round 2 (design/round-2/)

Fixed: separators are now exactly one device pixel and appear only between rows. The heatmap cells are capped
at 34 pt and centred, with a softer green ramp, and History no longer clips the month label or today's ring. Goal
types use outline icons. The data path is shortened to `~/…`. The score card says "3 of 4 goals done", the day
detail says "Friday" and "3 of 4 done", and new screenshots cover the category sheet and the progress sheet.

| Screen | H | S | T | C | K | N | D |
|---|---|---|---|---|---|---|---|
| Main (idle / running) | 9 | 8 | 9 | 8 | 8 | 9 | 9 |
| History | 9 | 9 | 9 | 8 | 9 | 9 | 8 |
| Day detail | 9 | 9 | 9 | 9 | 9 | 9 | 9 |
| Entries | 9 | 9 | 9 | 9 | 9 | 9 | 9 |
| Entry sheet | 9 | 8 | 9 | 9 | 9 | 9 | 9 |
| Goals | 9 | 7 | 9 | 9 | 9 | 8 | 8 |
| Goal sheet | 9 | 9 | 9 | 9 | 9 | 9 | 9 |
| Long-term goal sheet | 8 | 8 | 9 | 9 | 8 | 7 | 8 |
| Category sheet | 9 | 9 | 9 | 9 | 9 | 9 | 9 |
| Progress sheet | 9 | 9 | 9 | 9 | 9 | 8 | 9 |
| Settings | 9 | 9 | 9 | 9 | 9 | 9 | 9 |

What an Apple designer would call out first:
1. **The slider knob is still cut off at 0 %.** Qt's style-sheet slider positions the knob with its own metric. Use a
   painted iOS slider instead.
2. **Goals → Long-term: the "Show Archived" row is stretched** to ~90 pt tall, because the page inherits the
   height of the taller Standing page.
3. **Completed tasks look the same as open ones.** iOS Reminders greys out finished items.
4. **"TIMER" header is noise.** The card is self-explanatory, and the header pushes the most important control down.
5. **The tab bar has no pressed feedback beyond a colour change.** Acceptable, but the icons could use a subtle
   press state.

Next: painted slider, top-aligned goal pages, secondary colour for done tasks, drop the Timer header, and
press feedback for tab items.

## Round 3 (design/round-3/)

Fixed: a painted iOS slider (round knob, accent fill, steps of 5) is used in both sheets. Goal pages are top-aligned.
Finished tasks turn secondary grey. The redundant "Timer" header is gone. Tab items get a pressed fill.

| Screen | H | S | T | C | K | N | D |
|---|---|---|---|---|---|---|---|
| Main (idle / running) | 9 | 9 | 9 | 8 | 9 | 9 | 9 |
| History | 9 | 9 | 9 | 8 | 9 | 9 | 8 |
| Day detail | 9 | 9 | 9 | 9 | 9 | 9 | 9 |
| Entries | 9 | 9 | 9 | 9 | 9 | 9 | 9 |
| Entry sheet | 9 | 9 | 9 | 9 | 9 | 9 | 9 |
| Goals | 9 | 9 | 9 | 9 | 9 | 9 | 9 |
| Goal sheet | 9 | 9 | 9 | 9 | 9 | 9 | 9 |
| Long-term goal sheet | 9 | 9 | 9 | 9 | 9 | 9 | 9 |
| Category sheet | 9 | 9 | 9 | 9 | 9 | 9 | 9 |
| Progress sheet | 9 | 9 | 9 | 9 | 9 | 9 | 9 |
| Settings | 9 | 9 | 9 | 9 | 9 | 9 | 9 |

What an Apple designer would call out first:
1. **Calendar day numbers flip between black and white** from tile to tile (lightness threshold), which looks
   noisy. Tinted tiles should use one tinted text colour, and strong tiles white.
2. **The green ramp is still the most saturated element** (colour restraint 8) and is brightest in dark mode.
3. **"See All" sits higher than the section header** next to it, so the baselines don't line up.
4. **Running state has no live signal** except the word "Recording". A small accent dot would make the state
   readable at a glance, as in the iOS recording indicators.
5. Long-term goal rows on Today: the percentage is top-aligned to the title, but the bar below spans the full
   width. That's fine; no change.

Next: tinted day-number colours, a slightly calmer green, baseline-aligned "See All", and a recording dot.

## Round 4 (design/round-4/)

Fixed: calendar day numbers use one tinted text colour on light tiles. The ramp is calmer and the dark-mode bonus green
is less neon. "See All" sits on the header baseline. A red dot marks a running recording.

| Screen | H | S | T | C | K | N | D |
|---|---|---|---|---|---|---|---|
| Main (idle / running) | 9 | 9 | 9 | 8 | 9 | 9 | 9 |
| History | 9 | 9 | 9 | 9 | 9 | 9 | 9 |
| All other screens and sheets | 9 | 9 | 9 | 9 | 9 | 9 | 9 |

What an Apple designer would call out first:
1. **White numbers on mid-light tiles** (level 3 in light mode) have weak contrast. White should only appear on the two
   strongest levels.
2. **Red dot + blue "Recording"** mixes two semantic colours in one indicator. The label should be neutral and
   the dot carry the state.
3. Nothing else stands out. The remaining differences from a real iOS app come from the platform: no live blur, and
   a macOS title bar above the nav bar.

Next: those two small fixes, then the final pass (empty states, small window, long text).

## Round 5 (design/round-5/)

Fixed: white day numbers only on the two strongest levels, and the recording label is neutral with the red dot carrying
the state.

| Screen | H | S | T | C | K | N | D |
|---|---|---|---|---|---|---|---|
| Every screen and sheet | 9 | 9 | 9 | 9 | 9 | 9 | 9 |

An Apple designer's remaining notes are platform limits (no live blur, macOS title bar), not issues inside the
design. Rounds 4 → 5 changed only details, so per the stopping rule (every screen 9+ in every category) the loop
stops here.

## Final pass (design/final/, design/final-empty/, design/final-small/)

- **Long text broke the layout.** It's a real bug found here: a long task title can't wrap inside a QCheckBox, so one
  long task made the whole page wider than a 375 pt window and clipped it. Fixed with a separate wrapping title
  label next to a bare check circle (clicking the title still toggles it). Rows stay 44 pt and titles line up
  with the separators.
- **Unchecked circles rendered dashed** (a 1.5 px CSS border). Now drawn from a crisp SVG ring.
- **Empty states:** the score shows "–" with "start the timer to score" (no "of 100"), the streak flame turns grey at
  0, and Goals and Entries have "No …" messages with an Add action. History says "No data in this period yet."
- **Consistency sweep:** every list row has a minimum of 44 pt, a 16 pt inset, and separators aligned to the title
  text. Type uses only the iOS styles. One accent colour, with red / orange / green only for meaning
  (delete / stop, streak, progress). There are no hard-coded colours or sizes in components.
- Overdue long-term goals show their deadline in red. Today's ring in the heatmap uses the accent.

## Menu-bar island (design/island-1/)

At the user's request, the main way into the app is now a **Control Center style panel** that drops out of the
menu-bar icon (`dappp/ui/island.py`):

- Tiles like Control Center modules: Timer (Start/Pause, Stop and Category as round toggles, accent / red when
  on), Score and Streak tiles, a clock tile with the description field, Today's Goals with a segmented progress
  bar, a 30-day mini heatmap, four shortcut tiles (History, Entries, Goals, Settings), and "Open DAPPP…" / "Quit".
- Category and Today's Goals open a **detail page inside the panel** with a back chevron, the way Wi-Fi or Focus do.
  Goals and tasks can be ticked there, and tasks added.
- macOS sizes: 13 pt titles, 11 pt captions, 330 pt wide panel, 20 pt panel radius, 14 pt tile radius. Hover
  highlights on tiles and rows. It is a Qt popup, so a click outside closes it.
- macOS: any click on the menu-bar icon opens the island (the old menu is gone, and Quit lives in the island).
  Windows: left click = island, double click = window, right click = menu.
- At launch the island drops out of the menu bar instead of the main window opening. The main window is still
  there via "Open DAPPP…".
- Limitation: no real vibrancy blur behind the panel (Qt), so it uses a 97 % opaque material colour.

---

# Island v2: "Monocle" direction

The user found the first island "nic moc" (meh) and asked for another design loop, this time modelled on the
best-looking Mac desktop apps, **Monocle** in particular, instead of Apple's HIG.

## Research: what Monocle's UI is made of

From the computed CSS of the mock control panel on trymonocle.app (their own rendition of the app's UI):

- **Base:** near-black `#0E0E0E`. Everything floats on it, and there are no hard panel edges.
- **Tiles:** fill `rgba(236,236,234,0.07)` plus a top-down sheen (white 7 % → 2 % at 45 % → 0). **Radius 32 pt**, so a
  64 pt row is a full capsule. A 1 px inset top highlight (white 10 %), a 0.5 px dark outline (black 50 %), and three
  stacked soft shadows (1/2, 16/36, 32/64 px).
- **Type:** system font, **13 pt / 500** for labels and **13 pt / 650** for card titles, with slightly negative tracking
  (−0.3 %). Values use 80 % white, and subtitles are 10 pt in a warm grey `#73736F`. Text is a warm off-white `#ECECEA`,
  never pure white.
- **Controls:** 36 pt circular buttons in the tile fill, sliders with a dotted tick track and a white pill knob, and blue
  used only for the active part of a control.
- **Icons:** monochrome glyphs. Colour appears only when it *is* the content (an app icon, the tint rainbow).
- **Feel:** calm, dark-first, tactile depth from light and shadow rather than colour, generous radii, very few
  words.

The same traits run through the other Mac apps praised for their design (Raycast, CleanShot X, Linear-style
tools): dark-first, warm neutrals, 13 pt type, hairline edges with inner highlights, one restrained accent, and
monochrome icons.

## Brief for DAPPP's island

1. Dark-first, with a warm neutral palette and a matching light variant (warm paper, not blue-grey).
2. One glass panel holding floating tiles with Monocle's sheen, edges and shadows. Capsules for single-line tiles,
   32 pt cards for multi-line content.
3. **The timer is the hero:** big light tabular digits and one white circular play button, the only high-contrast
   control in the panel.
4. Colour only where it's data: the category dot, plus the accent for "on" states and progress. The streak flame,
   score target and so on stay monochrome.
5. The 30-day history becomes a monochrome bar sparkline (bar height = score), with today in the accent, instead
   of a green heatmap.
6. Fewer words: subtitles in 10–11 pt grey, no explanatory sentences.
7. Icon-only footer of 36 pt circle buttons (History, Entries, Goals, Settings · Open window, Quit), with tooltips.

## Island v2: round 1 (design/island-v2/round-1/)

| Screen | H | S | T | C | K | N | D |
|---|---|---|---|---|---|---|---|
| Island idle / running | 8 | 8 | 9 | 9 | 8 | 8 | 9 |

What a Monocle-level designer would call out:
1. **The shadows band.** In light mode, the stacked solid rectangles read as a hard grey ledge under every tile.
2. **Tiles sit 26 pt apart** because space is reserved for the fake shadow, so the panel feels loose.
3. **Capsules are taller than they need to be** (54 pt) for one line.
4. **List rows are a touch airy** for a 13 pt menu-bar panel.
5. The light panel and the white tiles are almost the same value, so the tiles don't float.

## Island v2: round 2 (design/island-v2/round-2/)

Real blurred drop shadows (Qt drop-shadow effect, 26 / 22 pt blur), a 10 pt gap, 48 pt capsules, tighter rows,
and a slightly darker warm panel in light mode.

| Screen | H | S | T | C | K | N | D |
|---|---|---|---|---|---|---|---|
| Island idle / running | 9 | 9 | 9 | 9 | 9 | 8 | 9 |

Call-outs:
1. **Corners aren't concentric.** The panel radius (34) should equal the tile radius plus the padding (26 + 12), so
   the curves run parallel.
2. **An idle "0:00" is the loudest thing in the panel**, even though nothing is happening. Dim it until the timer runs.
3. **"Streak 1" has no unit.**
4. **The sparkline can't be read.** There's no way to see which bar is which day.
5. **The list can grow without bound** if someone adds many tasks.

## Island v2: round 3 (design/island-v2/round-3/)

Concentric corners (panel 38 = tile 26 + padding 12). The idle clock is dimmed to the caption grey, streak got a unit,
the sparkline shows "Fri 4 Dec · score 81" on hover, and the list caps at 7 rows with "N more in the DAPPP window".

| Screen | H | S | T | C | K | N | D |
|---|---|---|---|---|---|---|---|
| Island idle / running | 9 | 9 | 9 | 9 | 9 | 9 | 8 |

Call-out: **dark-mode text has a blurry halo.** The drop shadow is cast from the tile's alpha, and a 7 % tile lets the
text itself cast a shadow.

## Island v2: round 4 (design/island-v2/round-4/)

Tiles get an opaque base under the translucent fill, so only the tile shape casts the shadow. The text is crisp.

| Screen | H | S | T | C | K | N | D |
|---|---|---|---|---|---|---|---|
| Island idle / running | 9 | 9 | 9 | 9 | 9 | 9 | 9 |

Call-outs from the edge-case check (empty database, very long task titles):
1. **A long task title runs out of its card** without an ellipsis.
2. **"Streak 14 days" truncates to "Strea"**, and capsules size to their content, so the two widths differ.

## Island v2: round 5 (design/island-v2/round-5/, final: design/island-v2/final/)

Long titles end in "…" with the full text in a tooltip. The capsules are equal-width and read as phrases
("◎ 92 score ›", "🔥 14 days ›") instead of label + value, which also removes the truncation.

| Screen | H | S | T | C | K | N | D |
|---|---|---|---|---|---|---|---|
| Island idle / running / empty / long text | 9 | 9 | 9 | 9 | 9 | 9 | 9 |

Every category is at 9, and the last two rounds only fixed edge cases, so the loop stops here. What I'd still do:
real vibrancy (needs native AppKit through PyObjC), a slide-down plus fade animation when the island opens, and
bringing the separate windows (History, Entries, …) into the same Monocle language. They still use the earlier
iOS-style design.
