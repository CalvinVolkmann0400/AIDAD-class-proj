# Build contract

Every name, field, function and format that more than one file touches. Builders code against this file, not against each other. A change here is made here first, then in the code. The stack rule in [AGENTS.md](../../AGENTS.md) applies to all of it.

## 1. Data shapes (`models.py`)

```python
# The six scored items (D2). The first five are the signals the chat must cover before it ends.
DIMENSIONS = ["financial readiness", "decision-making ability", "intent", "timing", "urgency",
              "fit with the offer"]
SIGNALS = DIMENSIONS[:5]

# The journey track (D12): the stages a lead can reach, in order.
JOURNEY = ["Clicked", "Chatted", "Finished", "Qualified", "Booked", "Showed", "Closed"]

class Offer(BaseModel):            # unchanged fields, plus:
    price_amount: int = 0          # the full price in whole dollars, for "revenue closed" (offer.json: 3000)
    social_post: str = ""          # the caption of the simulated social post

class ChatTurn(BaseModel):
    reply: str
    suggested_replies: list[str] = []   # 0-3 short answers the lead might give, in the lead's voice, <= 8 words each
    signals_known: list[str] = []       # names from SIGNALS the conversation has now covered (cumulative)
    done: bool

class Lead(BaseModel):             # existing fields, plus:
    email: str = ""                # collected on the welcome step; Calvin's Gmail confirmation goes here
    signals_known: list[str] = []  # last ChatTurn.signals_known, saved so the progress bar survives a refresh
    qualified: bool | None = None  # None until scored; set by engine.qualifies, never by the AI
    booking_ref: str = ""          # id returned by booking.book ("sim-<token>" when simulated)
```

Unchanged: `Message`, `DimensionScore`, `ScoreResult`, `Brief`, `Lead.outcome` values, `Lead.call_time` format `"YYYY-MM-DD HH:MM"` in `storage.CALL_TIMEZONE` (real time zones are on Calvin's list).

## 2. The AI tasks (`engine.py`)

| Function | Contract |
|---|---|
| `next_chat_turn(offer, messages, client=None) -> ChatTurn` | The prompt asks the AI to cover all five SIGNALS, financial readiness only indirectly (budget set aside, invested before, what would make it worth it; never income, savings or debt), to offer `suggested_replies`, to report `signals_known`, and to set `done` only when all five are known. Code keeps only valid names in `signals_known`, caps `suggested_replies` at 3, and forces `done` at `MAX_QUESTIONS` (8). The final reply is a short thank-you that says nothing about booking or fit: the gate decides what comes next. |
| `score_conversation(...) -> ScoreResult` | Scores the six DIMENSIONS. Quote check, `tidy_dimensions`, `lead_said_enough` unchanged. |
| `qualifies(score: ScoreResult, threshold: int) -> bool` | **New, plain code.** `score.enough_information and total_score(score) >= threshold`. |
| `chat_progress(signals_known: list[str]) -> float` | **New.** Share of SIGNALS known, 0 to 1. Drives the lead's progress bar (D15). |
| `write_brief(...)` | Unchanged, and runs for **every** finished lead (D14). |
| `total_score`, `band`, `quote_is_real` | Unchanged. |

Calvin owns improving the chat prompt and the ending. These signatures are what he keeps.

Added during the build: `engine.FINAL_REPLY` (the fixed thank-you used when code forces the ending) and `engine.OPENING_SUGGESTIONS` (suggested replies for the code-written opening message, which has none from the AI).

## 3. Booking and confirmation (`booking.py`, new)

The seam Calvin's Google Calendar and Gmail code plugs into. The pages call only these.

```python
class SlotTaken(Exception): ...          # raised by book() when the time was taken a moment ago

class BookingProvider(Protocol):
    name: str                                                      # "Simulated" or "Google Calendar"
    def free_slots(self, today: date, days: int = 5) -> dict[str, list[str]]: ...   # {"2026-12-03": ["10:00", ...]}
    def book(self, lead: Lead, call_time: str) -> str: ...         # returns booking_ref; may raise SlotTaken
    def send_confirmation(self, lead: Lead, offer: Offer) -> str: ...  # returns a one-line receipt for the screen

class SimulatedBooking:      # the demo version: slots from storage, saves the lead, no email sent
    ...

def get_provider() -> BookingProvider:   # SimulatedBooking unless Calvin's provider is configured
```

`SimulatedBooking.send_confirmation` returns `"Confirmation email to {email} (simulated)"`, or says "no email given" when the lead left it blank. The lead's screen shows the receipt.

## 4. Storage (`storage.py`)

- New `leads` columns, added with the existing "add column if missing" pattern: `email TEXT`, `signals_json TEXT`, `qualified INTEGER` (NULL = not scored), `booking_ref TEXT`.
- New setting: `qualify_threshold`, default `"60"`, edited on the Settings page.
- `free_slots` stays in storage; only `booking.SimulatedBooking` calls it.

## 5. Numbers (`metrics.py`)

- `funnel(leads, clicks)` gains a **Qualified** level between Finished and Booked (7 levels, same names as JOURNEY plus "Clicked the link" wording kept).
- `PERIODS = {"This week": 7, "Last 4 weeks": 28, "All time": None}`; `in_period(leads, today, period) -> list[Lead]` and the previous equal-length window for "change vs last period".
- `clicks_in_period(click_dates, today, period) -> list[str]`: the click dates inside the period (the Overview's funnel top).
- `kpis(leads, today, period, offer) -> list[Kpi]` with `Kpi(label, value: float | None, previous: float | None, kind: "rate" | "count" | "money", history: list[float])` for: chat finish rate, qualified rate, show rate, close rate, revenue closed.
- `hero(leads, today, period) -> Kpi`: qualified calls booked (D11), history = last 4 weeks.
- `journey_stage(lead) -> int`: how many JOURNEY stages the lead reached (1 to 7).
- `owner_attention(leads, now) -> list[tuple[Lead, str]]`: chats abandoned in the last 48 h, past calls with no result, finished leads missing a score or brief.
- `rates_by_band` returns the lead count per band too.
- Added during the build: funnel level names follow JOURNEY ("Chatted", not "Started the chat"); `weekly` rows carry a `"qualified"` key; `metrics.in_previous_period`; `Kpi.change`; `storage.qualify_threshold(db)` reads the setting as an int.

## 6. Shared screen pieces (`ui.py`)

Pages use only these for anything that repeats. Names are fixed; internals are the design owner's.

| Helper | What it draws |
|---|---|
| `brand()`, `wordmark()`, `eyebrow(text)` | as today |
| `stat_tile(kpi: Kpi, hero: bool = False)` | value, change vs last period, sparkline |
| `journey_track(stage: int, compact: bool = False)` | the seven dots; compact for table rows and lists |
| `chart(spec, table, title, takeaway)` | an Altair chart with hover values, a one-line takeaway as its title, and a "Show as table" toggle |
| `progress_bar(fraction: float)` | the lead's "almost done" bar, no signal names |
| `suggested_replies(options, key) -> str \| None` | tappable answers under the AI's message; returns the one tapped |
| `phone_frame(key)` | a container styled as a phone (CSS on `.st-key-<key>`) |
| `show_chat`, `show_brief`, `show_score_*`, `run_ai_step`, `generate_missing`, `nice_time`, `practice_banner`, `sample_note` | as today, restyled |

Removed: `view_switch`, `set_role`'s "View as" use.

Added during the build (pages use these rather than drawing their own):

| Helper | What it draws |
|---|---|
| `funnel_chart(stages, takeaway=None, title=..., key="funnel")` | ranked bars, one hue, biggest leak in pink; takes `metrics.Stage` objects |
| `weekly_charts(weeks, key="weekly")` | leads (columns) and close rate (line), two charts on the same weeks; takes `metrics.weekly` rows |
| `score_band_chart(bands, key="bands")` | close rate by band, bands in order, count shown; takes `metrics.rates_by_band` rows |
| `kpi_row(kpis, key="overview_kpis")` | a row of `stat_tile`s |
| `lead_row(title, detail, stage, key, selected=False, action="Open") -> bool` | one list row with its journey track; True when opened |
| `social_post(business_name, caption, link_label=..., key="post") -> bool` | the generic social post; True when the link is tapped |
| `booking_card(slots, key="booking", title=...) -> str \| None` | day and time pickers; returns `"YYYY-MM-DD HH:MM"` once confirmed |
| `ending_card(kind, title, body, detail="")` | `"booked"` or `"not_fit"` ending |
| `status_badge`, `outcome_badge`, `qualified_badge`, `empty_state`, `journey_label`, `money`, `format_value` | small pieces |

Container keys the pages must use are listed in `DESIGN.md`.

## 7. Pages and routing (`app.py`, `auth.py`)

| Role | Pages (default first) |
|---|---|
| none | `sign_in.py` |
| lead | `lead_simulation.py` |
| closer | `closer_appointments.py`, `lead_file.py` |
| owner | `owner_overview.py`, `owner_leads.py`, `lead_file.py`, `offer.py`, `settings.py` |

- `?lead=new` opens the simulation for a new visitor; `?lead=<token>` resumes that lead. `?v=<visit code>` rides along on the simulation so a refresh does not count the click twice. No other URL shortcut.
- `auth.account_role() -> "owner" | "closer" | None` works in both modes. Google sign-in when `auth.is_configured()`; otherwise the sign-in screen's two demo accounts, held in `st.session_state.demo_role`.
- `auth.sign_out()`: logs out (Google) or clears `demo_role`, and returns to the sign-in screen.
- Session-state keys shared across files: `role`, `lead_token`, `visit`, `demo_role`, `selected_lead`, `lead_view` (which tab the lead file opens on).

## 8. Lead simulation screen order (D6, D7, D15)

Inside `ui.phone_frame`:
1. Social post: business name, `offer.social_post`, a link button. Tapping it counts the click (`storage.add_click`).
2. Welcome: name, email, privacy note, "Start".
3. Chat: bubbles, progress bar, suggested replies under the latest AI message, free-text box.
4. After the last turn: score → `engine.qualifies` with the threshold → brief (every lead).
5. Qualified: booking card (days, times, confirm) → `booking.book` → `send_confirmation` → "You're booked" with the receipt.
6. Not qualified: a polite "not the right fit right now" ending, no booking.

Outside the frame, a small "Restart simulation" control for the presenter.

## 9. Sample data (`sample_data.json`)

Converted by hand, with no AI calls (D13): each finished lead gets six new scores, each with a reason and a quote copied from that lead's own messages, plus `signals_known` and `qualified` (computed with threshold 60). Chats and briefs are kept.

## 10. Design context

`PRODUCT.md` (who uses it, the three views, the demo) and `DESIGN.md` (tokens from `.streamlit/config.toml`, DM Sans, square corners, the rounded chat card, the journey track as the one signature, restrained colour) live at the repo root, for Impeccable and later passes.
