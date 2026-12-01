# Sunsettr — OIM 3641 project

A Python app for businesses that sell on sales calls. **Before each call, an AI assistant chats
with the lead, scores how ready they are, and hands the salesperson (the "closer") a one-page
brief.** The business owner sees the whole funnel, from link click to closed deal.

It is the class-sized MVP of a startup idea. The business ("Maya Coaching"), the closer
("Jordan") and the sample leads are invented.

## Three people, three views

| Who | How they get in | What they see |
|---|---|---|
| **Lead** | The lead chat link (`…/?lead=new`) | Only the chat. The AI says it is an AI, asks 5 to 7 questions, and answers questions only from the offer file. Then the lead picks a call time from the free slots. No account needed. |
| **Closer** | Signs in with Google | **Dashboard** (their numbers, upcoming calls with links to each brief, score and chat log, and what needs attention), **Call calendar** (upcoming calls by day, history, recording call results), **Lead file** (brief, score and chat log for one lead, with a download of the brief). |
| **Owner** | Signs in with Google | **Funnel** (link clicks → chat started → chat finished → call booked → showed up → closed, with the biggest leak marked, a week-by-week view, and results by score band), **Leads and chat logs** (with CSV export), **Lead file**, **Offer file**, **Settings**. |

**Sign-in** uses Streamlit's built-in login with Google. It switches on once the secrets file has
an `[auth]` section (see [docs/hosting-and-sign-in.md](docs/hosting-and-sign-in.md)). Without it
the app runs in **local mode**: the start screen opens any workspace, and a **View as** control
switches between the three views. With sign-in on, only the owner gets **View as**.

## How to run it

You need [uv](https://docs.astral.sh/uv/) (it installs Python and the packages for you).

```bash
uv sync
```

```bash
uv run streamlit run app.py
```

The app opens in your browser at `http://localhost:8501`.

Run the tests (about two minutes, because some of them drive the real screens):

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

**No key? The app still runs.** The dashboards, the calendar and every saved lead work without
the AI, because they read from the database. New chats then use **practice mode**: a fixed
script instead of the AI, with a banner saying so.

### Sample data

The first time the app starts each day it loads `sample_data.json` into the database: sample
leads of different strengths spread over four weeks, some who left mid-chat, and call results.
Their chats, scores and briefs were produced by the real AI (`seed.py` is the script that made
them); their call results, dates and link clicks are made up. Dashboards that include them show
a "Sample data is on" badge, and the owner can switch them off in Settings to see real leads only.

## Architecture

```
            Browser
               |
   app.py                         decides the role (lead, closer, owner) and that role's pages
   auth.py                        who is signed in (Google), and which workspace they get
   app_pages/                     one small file per page
   ui.py                          shared on-screen helpers and the brand styling
               |
      +--------+---------+-----------------+
      |                  |                 |
  engine.py          metrics.py        export.py
  the 3 AI tasks:    funnel, weekly    brief as text,
  chat, score, brief view, show and    leads as CSV
  + quote check,     close rates
  total, band        (plain Python)
      |                  |
   llm.py            storage.py
  the ONE AI call     offer.json        what the AI may answer from
  timeout, retries    sunsettr.db       SQLite: leads, link clicks, settings
      |               sample_data.json  the sample leads
  Google Gemini
  (free tier)

   models.py   the data shapes (Pydantic) used by every file above
   fake_ai.py  scripted stand-in for the AI (practice mode and tests)
   seed.py     the script that made sample_data.json with the real AI
```

In a few sentences:

- **`app.py`** works out who is using the app and gives Streamlit only that role's pages, so a
  lead cannot open the closer's or owner's pages.
- **Screens** (`app_pages/`) only show things and collect clicks. They never talk to the AI directly.
- **`engine.py`** holds the three AI tasks. Each one builds a prompt, asks the AI through `llm.py`,
  then checks the answer with ordinary Python.
- **`llm.py`** is the only file that calls Google. One function, `ask_ai()`, adds a time limit,
  three tries with pauses in between that alternate between two models, and a clear error
  instead of a crash.
- **`metrics.py`** turns the list of leads into the dashboard numbers. No AI, no screen code.
- **`models.py`** describes the data with Pydantic. The AI must answer in JSON that fits these shapes.
- **`storage.py`** reads and writes the offer file and the SQLite database.

## How the AI is used

- **Provider:** Google Gemini on the free tier, through Google's `google-genai` Python SDK. The
  free tier allows only a small number of requests per day for each model (20 a day for
  `gemini-3.6-flash`), so the app uses two light, fast models, `MODEL` and `FALLBACK_MODEL` at the
  top of `llm.py`, and switches between them when one is busy or out of free requests.
- **Structured output:** every AI call asks for JSON matching a Pydantic class (`ChatTurn`,
  `ScoreResult`, `Brief`), and Pydantic validates the reply.
- **The AI decides:** which question to ask next, when the chat is finished, the six scores with
  reasons, and the wording of the brief.
- **The code decides:** the total and the band (simple arithmetic), whether a quote is real
  (it must appear in the lead's own messages, otherwise it is removed and flagged), whether the lead
  said enough to score at all, a hard stop after seven questions, and every number on the dashboards.
- **Guardrails in the prompts:** the first message says it is an AI; prices come only from the
  offer file; anything not in the offer file is "Jordan will cover that on the call"; no promises
  of results; no questions about income, ability to pay, or protected characteristics.
- **When the AI fails:** the app shows an honest error and a **Try again** button. It never
  fills the gap with made-up content. If scoring fails right after a chat, the closer gets a
  "Generate now" button on that lead's file.
- **Privacy:** the lead page says that answers are saved, shared with the closer and handled by
  an AI service, and asks leads to leave out sensitive details.

## The look

The app follows the Sunsettr design language: cream page, ink text and ink buttons, pink and
orange only as accents, one typeface (DM Sans) with heavy headings, square corners, and the chat
as the one rounded card with a solid offset shadow. Most of it is set in `.streamlit/config.toml`;
the few things the theme file cannot express (the wordmark, chat bubbles, pink bars) are a short
block of CSS at the top of `ui.py`.

## Folder guide

```
app.py               entry point: works out the role and shows that role's pages
auth.py              Google sign-in: who is signed in and which workspace they get
app_pages/           start, lead_chat, closer_dashboard, closer_calendar, lead_file,
                     owner_funnel, owner_leads, offer, settings
ui.py                shared on-screen helpers (brand styling, "View as", spinner, error + Try again,
                     score and brief display)
engine.py            prompts, the three AI tasks, quote check, total and band
metrics.py           funnel, weekly view and dashboard numbers
export.py            the brief as a text file, all leads as a CSV file
llm.py               the single AI call (timeout, retries, errors)
models.py            Pydantic data shapes
storage.py           offer file, SQLite database, settings, sample data loading
fake_ai.py           scripted "practice mode" AI
seed.py              made sample_data.json with the real AI
offer.json           the offer the AI answers from
sample_data.json     the sample leads
.streamlit/config.toml   the theme: colours, font, square corners
tests/               pytest tests, including runs of every screen
docs/                hosting and sign-in guide, presentation notes, demo script, code walkthrough, screenshots
```
