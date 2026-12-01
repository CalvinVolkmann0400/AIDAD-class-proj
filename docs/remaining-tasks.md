# What is built, and what is left

An honest list. "Built" means it works today in this repo and is covered by tests.
"Built, not yet switched on" means the code is there but needs an account step that only the
owner of the accounts can do.

## Built

- **Three separate views:** the lead sees only the chat; the closer and the owner each get their own pages
- **Lead chat** where the AI chooses each question, answers only from the offer file, and then lets the lead pick their own call time
- **AI scoring** on six dimensions with reasons and short quotes, returned as validated JSON, produced automatically when a chat ends
- **Code checks:** quote verification, total out of 100, bands, "not enough information"
- **Closer dashboard:** numbers at a glance, upcoming calls with links to brief, score and chat log, and a "needs attention" list
- **Call calendar:** upcoming calls by day, call history, and recording the result of each call
- **Owner funnel:** link clicks → chat started → chat finished → call booked → showed up → closed, with the biggest leak marked, a week-by-week view, and results by score band
- **Getting data out:** download a lead's brief as text; export all leads with scores and call results as CSV
- **Sample data that can be switched off**, so real leads can be looked at on their own
- **Link clicks counted once per visit**, even if the page is refreshed
- **A privacy note for leads**, and call times shown with their time zone
- One AI call with a time limit, retries across two models and a Try again button
- The Sunsettr look: cream and ink, DM Sans, square corners, the rounded chat card
- **Automated tests (65)**, including runs of every screen

## Built, not yet switched on

| Feature | What it needs | Guide |
|---|---|---|
| **Hosting** on Streamlit Community Cloud (free), so anyone can open the lead link | Signing in to the host with GitHub and pasting the AI key | `docs/hosting-and-sign-in.md`, Part 1 |
| **Google sign-in** for the closer and the owner, with "View as" for the owner only | A free Google sign-in credential and the list of allowed email addresses | `docs/hosting-and-sign-in.md`, Part 2 |

Neither has been run on the real services yet. The first deploy is the test.

## Not built

| Gap | Why it matters | Size |
|---|---|---|
| **The score is not validated.** The six dimensions and the bands are my own design. | "Results by score band" is the right check, but it needs real call results from real leads. | Needs real use |
| **The hosted database is temporary.** It resets when the host restarts the app. | Real leads are lost on a restart unless exported first. A real product needs a permanent database. | Medium |
| **No real calendar.** Leads pick from slots in the app's own database (four per weekday, one time zone). | A real closer already has a calendar. | Medium |
| **The brief is downloaded, not sent.** | Closers live in email and on their phone. | Small to medium |
| **One closer, one offer, one business.** | A real customer may have several of each. | Medium |
| **Only tested with invented leads.** | Rude, confused or very short leads may get odd questions. | Small |
| **Free-tier AI.** It has a low daily limit and Google may use free-tier content. | Real leads would need a paid tier and a privacy review. | Out of scope for class |

## After the final demonstration

1. **Collect real results.** Have people go through the hosted chat, record what happens on each call, export the CSV, and check whether higher scores really show up and close more.
2. **A permanent database**, so nothing is lost on a restart.
3. **Send the brief** to the closer by email shortly before the call.
4. **Connect a real calendar.**
5. **Several closers and offers per business.**

## Risks I am watching

- The free AI tier's daily limit during a busy demo. Mitigation: two models that take turns, and dashboards that never need the AI.
- The first hosted deploy and the first Google sign-in have not been tried yet. Do both well before the demonstration, not on the day.
