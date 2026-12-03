# Sunsettr — OIM 3641 project

A Python app for businesses that sell on sales calls. **An AI assistant chats with a lead who
tapped a social post, scores how ready they are, decides in code whether they qualify, books
qualified leads onto the closer's calendar, and hands the salesperson (the "closer") a one-page
brief.** The business owner sees the whole funnel, from link click to closed deal.

It is the class-sized MVP of a startup idea. The business ("Maya Coaching"), the closer
("Jordan") and the sample leads are invented.

## Three people, three views

| Who | How they get in | What they see |
|---|---|---|
| **Lead** | The simulation link (`…/?lead=new`), or "See it as a lead" on the sign-in screen. No account. | A phone on screen. It opens on the business's social post; tapping the link starts a short welcome (name, email), then the chat with the AI, with a progress bar and suggested replies to tap. When the chat ends, a qualified lead picks a call time and sees "You're booked"; anyone else gets a polite "not the right fit right now". |
| **Closer** | Signs in | **Appointments**: upcoming calls by day on the left; the chosen person's brief, score and chat on the right, where the call result is recorded once the call time has passed. A "Past calls" tab sits beside "Upcoming". **Lead file**: one booked lead in full. |
| **Owner** | Signs in | **Overview**: qualified calls booked, the five headline rates, the funnel with its biggest leak, what needs attention, week by week, whether the score predicts sales, recent leads and the closer's next calls. **All leads** (table and CSV), **Lead file**, **Offer**, **Settings** (including the qualify threshold). |

The **journey track** (seven dots: Clicked, Chatted, Finished, Qualified, Booked, Showed, Closed)
shows how far each lead got, on the owner's lists, the closer's appointments and the lead file.

### Signing in

The sign-in screen has two **demo accounts**, Owner and Closer, until Google sign-in is set up.
Once the secrets file has an `[auth]` section, the same screen shows **Sign in with Google**
instead, and the email lists in the secrets file decide who is the owner and who is the closer
(see [docs/hosting-and-sign-in.md](docs/hosting-and-sign-in.md)). **Sign out** in the sidebar
goes back to the sign-in screen. To switch views in a demo, sign out and sign in as the other
account. There is no role switch inside the app.

## How to run it

You need [uv](https://docs.astral.sh/uv/) (it installs Python and the packages for you).

```bash
uv sync
```

```bash
uv run streamlit run app.py
```

The app opens in your browser at `http://localhost:8501`.

Run the tests (some of them drive the real screens):

```bash
uv run pytest
```

### The API key (for live AI)

The app reads one environment variable, **`GEMINI_API_KEY`**, from a file named `.env` in this
folder. The file holds a single line:

```
GEMINI_API_KEY=your-key-from-Google-AI-Studio
```

`.env` is listed in `.gitignore`, so the key is never committed. Use a free-tier key from
Google AI Studio. Check that it works with:

```bash
uv run python llm.py
```

It prints `success` or a short reason. It never prints the key. On a hosted copy the key goes
in the host's secrets box instead.

**No key? The app still runs.** The dashboards and every saved lead work without the AI,
because they read from the database. New chats then use **practice mode**: a fixed script
instead of the AI, with a banner saying so. Tapping the full suggested replies plays a strong
lead who qualifies; tapping the short, unsure ones plays a lead who does not.

### Sample data

The first time the app starts each day it loads `sample_data.json` into the database: sample
leads of different strengths spread over four weeks, some who left mid-chat, and call results.
Their chats and briefs came from the real AI; their scores were converted by hand to the six
current items, and their call results, dates and link clicks are made up. Dashboards that
include them show a "Sample data is on" badge, and the owner can switch them off on the
Overview or in Settings.

## Architecture

```
            Browser
               |
   app.py                         decides the role (none, lead, closer, owner) and that role's pages
   auth.py                        who is signed in (Google or a demo account), and sign-out
   app_pages/                     one file per page
   ui.py                          shared on-screen pieces and the brand styling
               |
      +--------+---------+-----------------+-----------------+
      |                  |                 |                 |
  engine.py          metrics.py        booking.py        export.py
  the 3 AI tasks:    funnel, KPIs,     free times, book   brief as text,
  chat, score, brief periods, journey  a call, confirm    leads as CSV
  + quote check,     stage, what needs (simulated now,
  total, band, gate  attention         Google later)
      |                  |                 |
   llm.py            storage.py  <---------+
  the ONE AI call     offer.json        what the AI may answer from
  timeout, retries    the database      leads, link clicks, settings: a local SQLite
      |                                 file (sunsettr.db), or Supabase when hosted
      |               sample_data.json  the sample leads
  Google Gemini
  (free tier)

   models.py   the data shapes (Pydantic) used by every file above
   fake_ai.py  scripted stand-in for the AI (practice mode and tests)
```

In a few sentences:

- **`app.py`** works out who is using the app and gives Streamlit only that role's pages, so a
  lead cannot open the closer's or owner's pages, and the closer cannot open the owner's.
- **Screens** (`app_pages/`) only show things and collect clicks. They never talk to the AI
  directly, and they draw with the helpers in `ui.py`.
- **`engine.py`** holds the three AI tasks. Each one builds a prompt, asks the AI through
  `llm.py`, then checks the answer with ordinary Python. `engine.qualifies` is the gate: plain
  code that compares the total score with the owner's threshold.
- **`booking.py`** is the one place the screens go to for free times, booking a call and
  sending the confirmation. Today it is simulated; Calvin's Google Calendar and Gmail version
  plugs in behind the same three functions.
- **`llm.py`** is the only file that calls Google, with a time limit, retries across two
  models, and a clear error instead of a crash.
- **`metrics.py`** turns the list of leads into the dashboard numbers. No AI, no screen code.
- **`models.py`** describes the data with Pydantic. The AI must answer in JSON that fits these shapes.
- **`storage.py`** reads and writes the offer file, the database and the settings. The database is a
  local SQLite file on a laptop and in the tests, and Supabase (hosted Postgres) when a
  `DATABASE_URL` secret is set, which is how the hosted copy keeps its leads across restarts.

## How the AI is used

- **Provider:** Google Gemini on the free tier, through Google's `google-genai` Python SDK, with
  two light models (`MODEL` and `FALLBACK_MODEL` at the top of `llm.py`).
- **Structured output:** every AI call asks for JSON matching a Pydantic class (`ChatTurn`,
  `ScoreResult`, `Brief`), and Pydantic validates the reply.
- **The AI decides:** which question to ask next, the suggested replies, which of the five
  signals (financial readiness, decision-making ability, intent, timing, urgency) the chat has
  covered, when the chat is finished, the six scores with reasons, and the wording of the brief.
- **The code decides:** the total and the band, whether a quote is real (it must appear in the
  lead's own messages), whether the lead said enough to score, whether the lead qualifies (the
  threshold in Settings, 60 by default), a hard stop after eight questions, and every number on
  the dashboards.
- **Guardrails in the prompts:** the first message says it is an AI; prices come only from the
  offer file; anything not in the offer file is "Jordan will cover that on the call"; no promises
  of results; financial readiness is asked only indirectly, never about income, savings or debt.
- **When the AI fails:** the lead sees an honest error and a **Try again** button. It never
  fills the gap with made-up content. If the brief fails after a chat, the closer and the owner
  get a "Generate now" button on that lead.
- **Every lead gets a brief**, qualified or not, so the owner can read why someone did not fit.
- **Privacy:** the welcome step says that answers are saved, shared with the closer and handled
  by an AI service, and asks leads to leave out sensitive details.

## The look

Cream page, ink text and ink buttons, square corners and one typeface (DM Sans), matching the
class deck. Pink is kept for three things: the journey track, the one mark a chart is about, and
the lead's progress bar. Inside the phone everything is rounded, because the lead is on a device.
The theme is in `.streamlit/config.toml`; the rest is CSS and helpers in `ui.py`, described in
[DESIGN.md](DESIGN.md).

## Folder guide

```
app.py               entry point: works out the role and shows that role's pages
auth.py              sign-in: Google or the two demo accounts, and sign-out
app_pages/
  sign_in.py           the sign-in screen and the "See it as a lead" link
  lead_simulation.py   the phone: social post, welcome, chat, booking or the not-a-fit ending
  closer_appointments.py   the closer's calls by day, with brief, score, chat and call results
  owner_overview.py    the owner's bird's-eye view
  owner_leads.py       every lead in a table, with CSV export
  lead_file.py         one lead in full (closer and owner)
  lead_details.py      not a page: pieces shared by Appointments and the lead file
  offer.py, settings.py    the offer file and the settings (owner)
ui.py                shared on-screen helpers and the brand styling
engine.py            prompts, the three AI tasks, quote check, total, band and the qualify gate
metrics.py           funnel, KPIs, periods, weekly view, journey stage, needs attention
booking.py           free times, booking and confirmation (simulated until Google is connected)
export.py            the brief as a text file, all leads as a CSV file
llm.py               the single AI call (timeout, retries, errors)
models.py            Pydantic data shapes
storage.py           offer file, database (SQLite or Supabase), settings, sample data loading
fake_ai.py           scripted "practice mode" AI
seed.py              made the original sample chats and briefs with the real AI
offer.json           the offer the AI answers from, and the social post's caption
sample_data.json     the sample leads
DESIGN.md, PRODUCT.md    the design system and the product context
.streamlit/config.toml   the theme: colours, font, square corners
tests/               pytest tests, including runs of every screen
docs/                hosting and sign-in guide, demo script, code walkthrough, the overhaul plan
```
