# What is built, and what is left

An honest list of the state on 1 December, after the rebuild. "Built" means it works today in this
repo and is covered by tests. "Built, not yet switched on" means the code is there but needs an
account step, or Calvin's part, before it is real. Calvin's own notes on what plugs in where are in
[docs/overhaul/notes-for-calvin.md](overhaul/notes-for-calvin.md).

## Built

- **Sign-in screen** with two demo accounts (Owner and Closer) and a "See it as a lead" link; each account sees only its own pages
- **Lead simulation:** a made-up social post inside a phone, a short welcome step (name, optional email), the chat with suggested replies and a progress bar that never names what it is checking, then a booking card or a polite not-a-fit ending
- **The gate in plain code:** a lead may book only if they said enough to be scored and the total reaches the threshold (60 unless the owner changes it in Settings)
- **AI scoring** on six items with reasons and checked quotes, and a one-page **brief** for the closer
- **Closer, Appointments:** upcoming and past calls by day beside the chosen lead's brief, score and chat, and recording the call result once the call time has passed
- **Lead file** (closer and owner): the journey track, Qualified or not, brief, score and chat log, with a "Generate now" button if the AI never wrote the score or brief
- **Owner, Overview:** period filter, the headline number (qualified calls booked), five KPI tiles with change vs the previous period and a weekly sparkline, the seven-step funnel with the biggest leak, Needs attention, week by week, close rate by score band, recent leads and the closer's next calls
- **Owner, All leads** with CSV export, **Offer** (the file the AI answers from) and **Settings** (threshold, sample data, AI connection test)
- **Sample data that can be switched off**, link clicks counted once per visit, and random link codes for every lead
- One AI call with a time limit, retries across two models, a Try again button, and a practice script when there is no API key
- The Sunsettr look (DESIGN.md): cream and ink, DM Sans, the pink journey track
- **Automated tests (96)**, including runs of every screen with Streamlit's AppTest

## Built, not yet switched on

| Feature | What it needs | Who |
|---|---|---|
| **Hosting**, so anyone can open the lead link | Deploying and pasting the AI key; see `docs/hosting-and-sign-in.md`, Part 1 | Calvin |
| **Google sign-in** for the owner and the closer (the demo accounts disappear once it is on) | A Google sign-in credential and the allowed email addresses; `docs/hosting-and-sign-in.md`, Part 2 | Calvin |
| **A permanent database** (Supabase), so leads are kept when the hosted app restarts | The code is in `storage.py`. It needs a free Supabase project and its address in the host's secrets; see `docs/hosting-and-sign-in.md`, Part 3. Not yet run against a real Supabase project | Calvin |
| **Real booking and confirmation email** | A Google Calendar and Gmail version of `BookingProvider` in `booking.py`. Until then bookings are saved in the app's own database and the confirmation is marked "(simulated)" | Calvin |

## Not built

| Gap | Why it matters | Who |
|---|---|---|
| **The chat adapting its questions and ending itself** beyond the current prompt | The chat should stop as soon as it has what it needs and move the lead to booking | Calvin (`engine.next_chat_turn`) |
| **The score is not validated** | "Close rate by score band" is the right check, but it needs real call results from real leads | Needs real use |
| **One closer, one offer, one business** | A real customer may have several of each | Later |
| **Only tested with invented leads** | Rude, confused or very short leads may get odd questions | Small |
| **Free-tier AI** with a low daily limit | Real leads would need a paid tier and a privacy review | Out of scope for class |

## Before the final demonstration

1. **Retake the screenshots.** The PNGs in `docs/screenshots/` show the previous build.
2. **Switch on hosting and sign-in** well before the day, not on it.
3. **Collect real results:** have people go through the hosted lead link, record each call result, export the CSV, and check whether higher scores really show up and close more.

## Risks I am watching

- The free AI tier's daily limit during a busy demo. Mitigation: two models that take turns, the practice script, and dashboards that never need the AI.
- Calvin's parts (hosting, sign-in, calendar and email) landing late. Mitigation: the simulated versions keep the whole demo working without them.
