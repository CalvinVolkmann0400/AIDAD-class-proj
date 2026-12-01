# Sunsettr overhaul: living plan

Status: **Built and reviewed (Stages 6–7 done, 2026-12-01).** Stage 8 is Lucas's own run of the app. Stages 1–5 confirmed 2026-12-01.

Build log: logic (`b79d5fa`), design system (`f64460a`), screens (`14cdd45`), then a fresh read-only review found 3 must-fix, 6 should-fix and 8 nits; all fixed in the following commit, with the full test suite passing. Nothing is built yet. Decisions collect here; code changes happen in one build after the end state is agreed.

## Who owns what

| Owner | Scope |
|---|---|
| **Calvin** | Vercel + Supabase hosting; Google Calendar + Gmail on the closer account (his); more adaptive chatbot questions; the chatbot actually ending the conversation and booking the call |
| **Lucas + Claude** | The UI overhaul (three views); simulating the chat ending and booking in the UI; the architecture that Calvin plugs into; the architecture audit |

## Lucas's words (team notes, 2026-12-01)

- "We're going to have three UIs: an owner dashboard, a closer dashboard, a lead simulation."
- Lead simulation "won't actually be a UI or a dashboard. It'll just be a simulation of what it looks like for a lead to click into our qualifier chatbot and converse with it and then book a call." It "starts from a social media setting and simulates clicking on the link for the qualifier."
- Auth: "Two logins (one account for an owner, one account for a closer which Calvin is going to hook up to his gmail with sending and calendar bookings.) The third view requires no auth."
- "Lead, owner, closer are no longer gonna be a toggle control. Log out and log back in for demo."
- Lead demo = everything it has now, plus: suggested responses; more adaptive questions (Calvin); "once it gets all the information it needs it prompts the lead to book a time with the closer."
- "Having all the information it needs": **financial readiness, decision making ability, intent, timing, urgency**.
- Owner dashboard: "bird's eye view over everything". Closer dashboard: "upcoming appointments and briefs for each person".
- Use /impeccable and /dataviz for the UI. Audit the architecture for best engineering practice.

## Map of the system, in the order the work flows

1. **Social entry** (new): a simulated social post/DM with the qualifier link.
2. **Lead chat**: AI asks questions, shows suggested replies (new), tracks the five signals (new), ends when all five are known (new rule; Calvin owns the real logic).
3. **Booking**: lead picks a time; in production Calvin's Google Calendar + Gmail confirmation. UI simulates it now.
4. **Score + brief**: produced when the chat ends.
5. **Closer dashboard**: upcoming appointments, a brief per person.
6. **Owner dashboard**: bird's-eye view of everything.
7. **Auth**: two real accounts; the lead needs none; the "View as" switch is removed.
8. **Platform**: Vercel + Supabase (Calvin).

## Architecture audit (first pass, 2026-12-01)

Ranked by how much it blocks the end state.

1. **Streamlit cannot run on Vercel.** Streamlit needs a long-running Python server with a live websocket; Vercel runs short-lived functions. Hosting on Vercel means a new web front end. *Open question 1.*
2. **The database is a local SQLite file** (`sunsettr.db`), wiped on any serverless or hosted restart. Moves to Supabase Postgres.
3. **The offer is a file on disk that the owner edits at runtime** (`offer.json`). Serverless disks are read-only, so it moves into the database.
4. **Roles come from an email list in a secrets file** and the role is held in page memory. Supabase Auth plus a `profiles.role` column, with database row-level security, is the standard replacement.
5. **Booking is check-then-write** (`lead_chat.py`: reads booked times, then saves). Two leads can take the same slot. Needs a unique constraint on (closer, start time) in the database.
6. **Times are naive strings** (`"YYYY-MM-DD HH:MM"`, one hard-coded zone). Google Calendar needs real time-zone-aware timestamps.
7. **No seam for Calvin's integrations.** Booking and email are written inline in the page. Needs a small interface (book a slot, send confirmation, list free slots) with a simulated version now and Calvin's Google version later.
8. **Sample data loads as a side effect of opening the app** (`storage.ensure_sample_data` in `app.py`). Should be a seed script run once against Supabase.
9. **Two taxonomies that disagree.** The chat-end rule now needs five signals; the score uses six different dimensions (pain, urgency, decision authority, fit, investment readiness, commitment). *Open question 2.*
10. **A rule that contradicts the new requirement.** The guardrails forbid asking about income or ability to pay; "financial readiness" is now required before the chat may end. *Open question 2.*

Good and worth keeping: one AI call site with timeout and retries (`llm.py`); Pydantic-validated AI output; quote verification in code; arithmetic in code, not the AI; dashboards that never call the AI; 65 tests including screen runs.

**Lucas, 2026-12-01:** "ok, not our problem. Keep a running doc of notes we'll pass to calvin though." Items 1–8 now live in [notes-for-calvin.md](notes-for-calvin.md). Items 9–10 are settled by decision D2.

## Decisions

- **D1. The stack stays Python + Streamlit** (2026-12-01). "It needs to stay with this frontend as well. Lets maintain Calvin's stack. This is the stack our class has to use, our teacher loves python." Written into [AGENTS.md](../../AGENTS.md) (CLAUDE.md imports it) so every coding agent follows it.
- **D2. One qualification system** (2026-12-01). The five signals (financial readiness, decision-making ability, intent, timing, urgency) decide when the chat ends *and* are scored, with **fit with the offer** as a sixth scored item. Financial readiness is asked indirectly (budget set aside, invested before, what would make it worth it), never about income, savings or debt. Replaces the old six dimensions.
- **D3. Impeccable installed** (2026-12-01) at `~/.claude/skills/impeccable` (pbakaus/impeccable @ be9e260). Its launcher downloads a separate binary on first run; that is not run. The skill's own "launcher unavailable" path is used: read PRODUCT.md and DESIGN.md directly.
- **D4. Notes for Calvin** collect in [notes-for-calvin.md](notes-for-calvin.md).

- **D5. Keep the Sunsettr brand, raise the craft** (2026-12-01, "yes"). Cream and ink, pink and orange accents, DM Sans, matching the deck. The work is layout, type hierarchy and charts, not a new identity.
- **D6. Qualified and not-qualified endings** (2026-12-01, "agreed"). Qualified → booking card inside the chat. Not qualified → a polite "not the right fit right now" ending, no booking, counted on the owner dashboard. Code decides from the score; Calvin tunes the threshold.
- **D7. Phone-frame lead simulation** (2026-12-01, "yes"). A phone frame on screen opens on a made-up business's social post (generic styling, no real platform's branding) with the qualifier link; the chat and the booking happen inside the same phone.

- **D8. Closer view = one Appointments page** (2026-12-01, "yes"). Upcoming calls grouped by day on the left; picking a person shows their brief, score and chat on the right, with "record result" once the call has happened. A "Past calls" tab beside it. Replaces the separate dashboard and calendar pages.
- **D9. Sign-in screen with a stand-in** (2026-12-01, "agreed"). "Sign in with Google" when configured; until then the same screen offers the two demo accounts. Sign out returns to it. A small link opens the lead simulation, which needs no login.
- **D10. Owner overview: refine with Impeccable and dataviz** (2026-12-01). "not bad, consult with impeccable and dataviz to refine this."

## Owner overview, refined with Impeccable + dataviz (proposed)

Principles applied, each with its source:
- The page is a working tool first; the brand lends only type, palette, density and **one signature move**, never the layout or the controls, because a dashboard is used, not admired (Impeccable, Operate mode).
- **Lead with one hero number**, then a KPI row of stat tiles (value, change vs last period, sparkline), because a handful of headline numbers read faster as tiles than as a chart (dataviz, choosing a form).
- **Funnel = ranked horizontal bars in one hue, with the biggest leak in the accent colour** (emphasis), because the story is "this one step loses the most," not six equal categories (dataviz).
- **One axis per chart.** Leads per week and close rate per week are two small charts on the same weeks, never one chart with two scales (dataviz non-negotiable).
- **Score bands keep their natural order** and show how many leads sit in each, so a small sample is visible rather than hidden (dataviz; honesty about an unvalidated score).
- **Filters in one row above everything they scope**, never inside a chart card (dataviz, interaction).
- **Every chart has hover values and a table view**; values are never colour-only (dataviz, accessibility).
- **Show one real state worth acting on**, not just numbers (Impeccable, Operate comps).
- Restrained colour: ink and cream carry the page; pink and orange are for the accent, the selection and the signature only; status colours only for status, with an icon and a word (both skills).

Layout, top to bottom:
1. **Filter row:** period (This week · Last 4 weeks · All time, default Last 4 weeks) and the sample-data switch.
2. **Hero number** with its 4-week sparkline. *Open question O1.*
3. **KPI row:** chat finish rate, qualified rate, show rate, close rate, revenue closed (closed deals × offer price). Each with change vs the previous period.
4. **Funnel** (wide): link click → chat started → chat finished → qualified → call booked → showed up → closed. Biggest drop in the accent, with one plain sentence ("Most leads are lost between chat started and chat finished: 38% drop off"). Beside it, **Needs attention**: chats abandoned in the last 48 h, calls without a recorded result, briefs that failed to generate.
5. **Week by week:** two small charts side by side on the same weeks: leads (columns) and close rate (line).
6. **Does the score predict sales?** Close rate by score band, bands in order, lead count printed on each bar.
7. **Recent leads** (with the signature journey track, *O2*) and **the closer's next calls**, each row opening the lead file.

Separate pages stay: All leads (table + CSV), Lead file, Offer, Settings.

- **D11. Hero number = qualified calls booked** (2026-12-01, "yes"). Revenue closed and close rate sit in the KPI row.
- **D12. Signature move = the journey track** (2026-12-01, "yes"). Seven dots, clicked → chatted → finished → qualified → booked → showed → closed, filled as far as the lead got. On the owner's lead rows, the closer's appointment list and the lead file; the one place the pink accent recurs across views.

- **D13. Sample data converted by hand, no AI re-score** (2026-12-01). "don't do the AI re-score, convert the old scores by hand".
- **D14. Every lead gets a brief** (2026-12-01). "yes, every lead gets a brief" (this overrides the qualified-only recommendation).
- **D15. The lead sees a progress bar** (2026-12-01). "yes, show the bar." It fills as the five signals are covered and never names them.

Stage 3 (grounding): covered for the UI by Impeccable and dataviz above. Not run for the chatbot prompts, because their craft (adaptive questions, ending) is Calvin's.

## Inventory (Stage 4)

**Stays as is:** `llm.py` (one AI call, retries); the quote check, total and band in `engine.py`; `export.py`; `offer.json`; the Sunsettr theme as the base of `.streamlit/config.toml`; sample-data switch; privacy note; AI disclosure in the first message; practice mode.

**Stays, changed:**
- `models.py`: the six scored items become financial readiness, decision-making ability, intent, timing, urgency, fit with the offer (D2). `ChatTurn` gains `suggested_replies` and `signals_known`. `Lead` gains `qualified` and the time-zone-aware call time stays a field the booking interface fills.
- `engine.py`: chat and score prompts updated to the new items and to indirect financial-readiness questions; the chat may end only when all five signals are known (or the hard question limit is hit); a new `qualifies()` in plain code turns the score into qualified / not qualified using a threshold setting.
- `metrics.py`: adds the qualified level to the funnel, period filtering, change vs previous period, and the journey-track stage for each lead.
- `storage.py`: new columns (qualified, threshold setting); booking moves out to the new interface.
- `fake_ai.py`: practice mode returns suggested replies and signals too, and can play both a qualified and a not-qualified lead.
- `sample_data.json`: sample leads re-scored on the new items. *Open question O3.*
- `ui.py`: rebuilt helpers (stat tile, journey track, chart wrappers with table view); `view_switch` removed.
- `tests/`: updated to the new screens and fields; new tests for the gate, booking interface and signals.
- `lead_file.py`, `owner_leads.py`, `offer.py`, `settings.py`: restyled; settings gains the qualify threshold.

**Goes:** the "View as" switch and `?role=` shortcut; the workspace picker on `start.py`; `closer_dashboard.py` and `closer_calendar.py` (merged into Appointments, D8); `owner_funnel.py` (replaced by Overview); the old six dimensions; the in-page booking code in `lead_chat.py`.

**New:**
- `app_pages/sign_in.py`: sign-in screen with the demo-account stand-in and the lead-simulation link (D9).
- `app_pages/lead_simulation.py`: the phone frame: social post → chat with suggested replies → booking or not-qualified ending (D6, D7). Replaces `lead_chat.py`.
- `app_pages/closer_appointments.py`: the Appointments page (D8).
- `app_pages/owner_overview.py`: the refined overview (D10–D12).
- `booking.py`: the seam for Calvin: free slots, book a slot, send a confirmation. A simulated version now; his Google Calendar + Gmail version later, behind the same functions.
- `PRODUCT.md` and `DESIGN.md`: the product and design context Impeccable reads, so later design passes stay consistent.

## The new flow (Stage 5)

```
LEAD (no sign-in)                                 CLOSER (signed in)          OWNER (signed in)
Social post in phone frame                        Appointments                Overview
   | tap link  -> click counted                      upcoming by day             hero, KPI row, funnel,
Name + privacy note                                  pick a person ->            needs attention, trends,
   |                                                 brief, score, chat,         score bands, recent leads
Chat loop  <-- engine.next_chat_turn                 journey track            All leads (+CSV)
   reply + suggested replies + signals known         record result after call Lead file
   | all five known (or question limit)           Past calls                  Offer, Settings (threshold)
Score  <-- engine.score_conversation
   |
Gate   <-- engine.qualifies (code, threshold)
   |-- qualified ------> Brief <-- engine.write_brief
   |                     Booking card <-- booking.free_slots
   |                     book + confirm <-- booking.book / booking.send_confirmation
   |                     "You're booked" -----------------> appears in Appointments and Overview
   '-- not qualified --> polite ending, no booking -------> counted on Overview
```

| Step | Reads | Responsible for | Hands on |
|---|---|---|---|
| Social post | offer | the click | a visit code |
| Chat loop | offer, conversation | next question, answers from the offer, suggested replies, which signals are known | the finished chat |
| Score | chat, offer | six items with reasons and verified quotes | the score |
| Gate | score, threshold | qualified or not (code) | the ending to show |
| Brief | chat, score, offer | the closer's one-pager (qualified leads only, *O4*) | the brief |
| Booking | free slots | holding and confirming one time; confirmation message | the booked call |
| Appointments | this closer's booked leads | prep and recording results | call outcomes |
| Overview | all leads, clicks, settings | the bird's-eye view | — |

## Parts and their one-line responsibilities (agreed, Stage 2)

| Part | Responsible for | Reads | Must never decide |
|---|---|---|---|
| Social entry | Showing the post and the link; counting the click | the offer (business name, post copy) | anything about the lead |
| Lead chat | Asking, answering from the offer, offering suggested replies, showing which ending applies | the offer, the conversation | the score or the qualify threshold (code does) |
| Qualify gate | Turning the score into qualified / not qualified | the score, the threshold setting | wording of anything the lead sees |
| Booking | Offering free times, holding one, confirming it | free slots from the booking interface | which provider is used (simulated now, Google later) |
| Score + brief | Scoring the six items with quotes; writing the closer's brief | the conversation, the offer | the total, the band, whether a quote is real (code does) |
| Closer view | Upcoming appointments, the brief for each, recording each call's result | this closer's leads | anything owner-only (offer, settings, all-leads export) |
| Owner view | Bird's-eye view of the whole funnel and every lead; editing the offer and settings | all leads, clicks, settings | — |
| Sign-in | Who is signed in and which view they get; signing out | the account's role | anything shown inside a view |

## Working assumptions (say if any is wrong)

- The closer still records each call's result (showed up, closed, not closed). The owner's funnel needs it.
- The owner keeps editing the offer file and settings; the closer does not.
- Sample data stays for the demo.
- Suggested replies come from the AI with each question (a new field on the chat turn, which Calvin's adaptive logic fills), with a fixed fallback set in practice mode.

## Open questions (Stage 2, part by part)

None. Next: Stage 6 build, against [contract.md](contract.md).
