---
name: Sunsettr
description: An AI setter's three views, in the Sunsettr look - cream paper, ink, one pink signature.
colors:
  ink: "#24201e"
  ink-2: "#565049"
  muted: "#6a665f"
  faint: "#8f877b"
  rule: "#ded8cc"
  panel: "#f1ece2"
  warm: "#faf4e8"
  cream: "#fffdf7"
  screen: "#ffffff"
  pink: "#f5469d"
  berry: "#b73073"
  pink-tint: "#fbe3ee"
  orange: "#f69d37"
  ember: "#b8651f"
  green: "#1a6b43"
  status-good-bg: "#e4efe7"
  status-warning: "#8a4a14"
  status-warning-bg: "#f8ead9"
  status-serious: "#972552"
typography:
  h1: { fontFamily: "DM Sans, sans-serif", fontSize: "2.25rem", fontWeight: 800, lineHeight: 1.15, letterSpacing: "-0.035em" }
  h2: { fontFamily: "DM Sans, sans-serif", fontSize: "1.625rem", fontWeight: 780, lineHeight: 1.2, letterSpacing: "-0.035em" }
  h3: { fontFamily: "DM Sans, sans-serif", fontSize: "1.25rem", fontWeight: 720, lineHeight: 1.25, letterSpacing: "-0.035em" }
  chart-takeaway: { fontFamily: "DM Sans, sans-serif", fontSize: "1.0625rem", fontWeight: 700, lineHeight: 1.3, letterSpacing: "-0.015em" }
  body: { fontFamily: "DM Sans, sans-serif", fontSize: "1rem", fontWeight: 400, lineHeight: 1.5 }
  small: { fontFamily: "DM Sans, sans-serif", fontSize: "0.875rem", fontWeight: 400, lineHeight: 1.45 }
  caption: { fontFamily: "DM Sans, sans-serif", fontSize: "0.8125rem", fontWeight: 400, lineHeight: 1.4 }
  hero-figure: { fontFamily: "DM Sans, sans-serif", fontSize: "4rem", fontWeight: 800, lineHeight: 1, letterSpacing: "-0.045em" }
  tile-figure: { fontFamily: "DM Sans, sans-serif", fontSize: "1.875rem", fontWeight: 800, lineHeight: 1, letterSpacing: "-0.03em" }
rounded:
  none: "0"
  bubble: "18px"
  card-in-phone: "14px"
  control-in-phone: "12px"
  chip: "999px"
  phone: "46px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "16px"
  lg: "24px"
  xl: "32px"
components:
  button-primary: { backgroundColor: "{colors.ink}", textColor: "{colors.cream}", rounded: "{rounded.none}" }
  button-secondary: { backgroundColor: "{colors.cream}", textColor: "{colors.ink}", rounded: "{rounded.none}" }
  stat-tile: { backgroundColor: "{colors.cream}", textColor: "{colors.ink}", rounded: "{rounded.none}", padding: "14px 16px" }
  bubble-ai: { backgroundColor: "{colors.panel}", textColor: "{colors.ink}", rounded: "{rounded.bubble}", padding: "9px 14px" }
  bubble-lead: { backgroundColor: "{colors.ink}", textColor: "{colors.cream}", rounded: "{rounded.bubble}", padding: "9px 14px" }
  reply-chip: { backgroundColor: "{colors.screen}", textColor: "{colors.ink}", rounded: "{rounded.chip}", padding: "5px 14px" }
  phone: { backgroundColor: "{colors.screen}", rounded: "{rounded.phone}", width: "390px" }
---

# Design System: Sunsettr

## Overview

Operate mode: three working views (lead simulation, closer, owner) that a class watches on a projector. The brand (plan D5) lends type, palette, density and **one signature move, the journey track**; layout and controls stay familiar Streamlit. Light only: the use scene is a lit classroom and a laptop, and the cream paper is the brand. There is no dark theme; `config.toml` sets `base = "light"`.

Sources of truth: `.streamlit/config.toml` (theme tokens Streamlit understands) and `ui.py` (`BRAND_CSS`, `PHONE_CSS`, the constants at the top). Change a colour in both.

## Colors

Restrained. Ink and cream carry every page; pink is spent on three things only.

- **Ink `#24201e`** text, primary buttons, borders, the lead's chat bubble. **Ink-2 `#565049`** secondary text. **Muted `#6a665f`** captions and axis labels (5.6:1 on cream). **Faint `#8f877b`** outlines of journey stages not reached yet and sparklines (3.5:1, graphics only, never text).
- **Cream `#fffdf7`** the page. **Panel `#f1ece2`** inputs, quiet panels, the AI's bubble. **Warm `#faf4e8`** sidebar, Needs attention, empty states. **Rule `#ded8cc`** hairlines and empty tracks. **Screen `#ffffff`** the phone's screen, so the lead's world reads as a device, not the page.
- **Pink `#f5469d`**, the signature: (1) the journey track, (2) the one mark a chart is about (the funnel's biggest leak), (3) the lead's progress bar. Nothing else. **Berry `#b73073`** is pink's text-safe step: links and "down" changes. **Pink tint `#fbe3ee`** the selected row and the "You're booked" ending.
- **Orange `#f69d37`** appears only in the wordmark ("sun").

### Status

Status colours are reserved for status and always ship with a Material icon and a word (`ui.status_badge`, `outcome_badge`, `qualified_badge`): good = green (check_circle), warning = ochre (schedule), serious = berry (error), neutral = gray, info = ink on warm. Configured as Streamlit's green / orange (and yellow) / red / gray / blue.

## Typography

One family, DM Sans, loaded by the theme. Fixed rem scale at about 1.25 per step (h1 2.25rem, h2 1.625rem, h3 1.25rem, body 1rem, small 0.875rem, caption 0.8125rem); headings 700-800 with tracking -0.035em. Figures: hero 4rem/800, stat tile 1.875rem/800, proportional digits. Chart takeaways are 1.0625rem/700 sentences, not labels.

## Layout

- Spacing steps 4/8/16/24/32. Sections on the owner overview are separated by a 1px ink rule and 14px above, not boxed in cards.
- Owner overview, top to bottom: filter row (`overview_filters`), hero (`overview_hero`), KPI row (`overview_kpis`, wraps to two per row on a phone), funnel (2/3) beside Needs attention (1/3), the weekly pair, score bands, recent leads beside next calls.
- Closer Appointments: two columns 1:2. The list scrolls on its own at 900px and up; below that the panes stack.
- Lead simulation: the phone is centred at 390px; under 480px the bezel thins and the shadow goes, so the content keeps the width of a real phone.

## Elevation & Depth

Flat by default: hairlines, not shadows. Two soft offset shadows exist: the phone (`0 30px 50px -28px`) and the sign-in card (`0 18px 40px -24px`). The old hard `8px 8px 0` block shadow is retired (a costume outside a neo-brutalist world).

## Shapes

Square everywhere (`baseRadius = "none"`). Rounded only inside the phone, where the lead is in a device: bubbles 18px with a 6px tail corner, cards 14px, inputs and buttons 12px, reply chips and time pills fully round, the phone 46px. This is the "rounded chat card" of the brand, now the whole phone.

## Components

### The journey track (signature)

`ui.journey_track(stage, compact=False)`: seven dots, Clicked → Chatted → Finished → Qualified → Booked → Showed → Closed (`models.JOURNEY`), filled pink up to the stage, a pink ring on the current one, joined by a 2px line that turns pink between reached stages. The full track writes every stage name under its dot (only the current one under 520px); compact writes the current stage name beside 8px dots. Each has an `aria-label` ("Journey: reached Booked, step 5 of 7"). `ui.journey_label(stage)` gives the words for tables. Used on the owner's lead rows, the closer's appointment list and the lead file. Never used for anything else.

### Stat tiles and the hero

`ui.stat_tile(kpi, hero=False)`: label, value, change vs last period (arrow + "Up 6 pts" / "Down $3,000" / "No change", green when good, berry when bad), and a weekly sparkline in faint with the current week as an ember dot. Hover a point for its week and value. One hero per view: no border, a 2px ink rule above, 4rem figure, wider sparkline. `ui.kpi_row(kpis)` lays tiles out in a wrapping row.

### Charts

Altair through `ui.chart(spec, table, title, takeaway)`: the takeaway sentence is the heading, the title (what is plotted) sits under it with a "Show as table" toggle. Rules (dataviz skill):

- One axis per chart, never dual axis. Leads per week and close rate per week are two charts on the same weeks (`ui.weekly_charts`).
- One series hue, **ember `#b8651f`**; **pink** marks the single thing the chart is about. Validated on cream: `node validate_palette.js "#b8651f,#f5469d" --mode light --surface "#fffdf7"` → lightness, chroma, CVD (deutan ΔE 14.0), normal-vision floor (21.1) and contrast all PASS.
- Bars at most 22px thick with a 4px rounded data end; lines 2px; points 9px with a 2px cream ring. Gridlines and axes are solid 1px rule; labels muted; no chart frame.
- Values: bar values at the tip, columns label only the latest week, line rate on hover (nearest-point rule) and in the table.
- Every chart has hover values (Vega tooltips styled ink on cream) and the table view. Rendered as SVG so text uses DM Sans and gets aria labels.
- Funnel (`ui.funnel_chart`): ranked horizontal bars in stage order, biggest leak in pink, takeaway names it. Score bands (`ui.score_band_chart`): natural band order, lead count in each label, "no calls yet" where nothing is measured, and the takeaway says when there are too few calls to tell.

### The phone and its pieces

- `ui.phone_frame(key)`: the device. `ui.social_post(business, caption)`: a generic post (initials avatar, name, "2 h · Public", caption, link preview, one ink button, like/comment/share counts with authored SVG icons; no real platform's look). `ui.progress_bar(fraction)`: pink, with words ("A few questions in" … "Almost done"), never the signal names. `ui.show_chat`: AI bubbles left on panel, lead bubbles right in ink. `ui.suggested_replies(options, key)`: up to three round chips; returns the tapped one. `ui.booking_card(slots)`: day pills, time pills, Confirm. `ui.ending_card("booked" | "not_fit", ...)`: pink-tint "You're booked" with the confirmation receipt, or panel-grey polite ending.

### Rows, buttons, inputs

- `ui.lead_row(title, detail, stage, key, selected=False)`: name, detail line, compact journey, tertiary "Open →". Hairline below; selected row on pink tint with an ink rule.
- Buttons: Streamlit's, square, ink primary. Tertiary for row actions and "See it as a lead".
- `ui.empty_state(title, body)`: warm panel that says what will appear and when.
- `ui.eyebrow(text)`: a quiet context label (who is signed in, a day group in a list). Sentence case, muted, no dash, never above a page heading.

### Container keys styled in `ui.py`

| Key | Where | Style |
|---|---|---|
| `<phone key>` (any, via `phone_frame`) | lead simulation | the phone |
| `post_card` | in the phone | the social post |
| `bubble_ai_<n>`, `bubble_lead_<n>` | `show_chat` | chat bubbles |
| `replies_<key>` | `suggested_replies` | reply chips |
| `booking_card` | in the phone | days, times, Confirm |
| `ending_booked`, `ending_not_fit` | in the phone | the two endings |
| `sign_in` | sign-in screen | centred card, 440px |
| `demo_owner`, `demo_closer` (button keys) | sign-in | full-width buttons (pass `width="stretch"`) |
| `lead_link` (button key) | sign-in | tertiary, underlined berry link |
| `appointments_list`, `appointment_detail` | closer Appointments | left list (own scroll ≥900px), right pane with a rule |
| `row_<key>`, `row_sel_<key>` | `lead_row` | list row, selected row |
| `overview_filters` | owner overview | filter row with a rule under it |
| `overview_hero` | owner overview | holds `stat_tile(hero=True)`, a little space below it |
| `overview_kpis` | `kpi_row` | wrapping tile row |
| `brief_layout_<lead id>` | `show_brief` | brief beside its score; stacks, score first, when narrower than 820px |
| `overview_funnel`, `overview_weekly`, `overview_bands`, `overview_recent`, `overview_next_calls` | owner overview | sections with an ink rule above |
| `overview_attention` | owner overview | warm panel |
| `chart_<key>` | `chart` | chart block |

## Do's and Don'ts

### Do:
- Use pink only for the journey track, the one mark a chart is about, and the lead's progress bar.
- Pair every status colour with an icon and a word; give every chart a takeaway sentence and a table view.
- Keep dimension names out of `ui.py`: loop over `score.dimensions`.
- Use the keys above; a new styled block gets a key and a row in this table.

### Don't:
- No kicker or eyebrow above a heading; no section numbers; no cards inside cards.
- No dual-axis charts, no rainbow colours, no number on every point.
- No hard block shadows, no gradient text, no emoji as icons.
- No real social platform's logo, colours or layout in the phone.

## Streamlit compromises

- **SVG through `st.markdown`.** `st.html` strips inline SVG, so tiles, the social post and the endings go through `st.markdown(..., unsafe_allow_html=True)` (`ui._rich`), with `$` escaped so it isn't read as maths and Streamlit's -1rem markdown margin reset.
- **Sparkline hover** uses SVG `<title>` per point (the browser's native tooltip), not a Vega chart per tile, to keep six tiles light.
- **The phone is CSS on a keyed container.** There is no real status bar or scroll inside it; the page scrolls. `st.chat_input` inside the phone sits inline, not pinned to the bottom.
- **Rows are a container with an HTML block and a button**, because a Streamlit button cannot hold rich content; only the "Open" button is clickable, not the whole row.
- **Tables (`st.dataframe`) are canvas**, so the journey track appears there as words (`journey_label`) and table figures can't be set to tabular digits.
- **No dark mode** (deliberate, light only).
- **Chart fonts** depend on DM Sans having loaded; the SVG renderer re-draws text once it has, with Source Sans as the fallback.
