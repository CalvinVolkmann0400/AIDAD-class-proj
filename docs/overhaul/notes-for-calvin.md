# Notes for Calvin

A running list of things found during the UI overhaul that sit in Calvin's area (hosting, Supabase, Google Calendar and Gmail, adaptive chat, ending the chat and booking). Newest at the bottom. Each note says what was found, where, and why it matters.

## From the architecture audit (2026-12-01)

1. **Vercel and Streamlit.** Streamlit needs a server that stays running with a live websocket connection to the browser. Vercel runs short-lived functions, so a Streamlit app will not run there as-is. Worth checking how you plan to host the Streamlit part before demo week (Streamlit Community Cloud, Render, Railway and Fly.io all run it, with Supabase as the database).
2. **The database is a local SQLite file** (`sunsettr.db`, see `storage.py`). Any hosted copy loses it on restart. Moving to Supabase Postgres means replacing the functions in `storage.py`; the rest of the app only calls those functions.
3. **The offer is a file the owner edits while the app runs** (`offer.json`, saved by `storage.save_offer`). Hosted disks are often read-only or reset, so the offer belongs in the database too.
4. **Roles come from email lists in the secrets file** (`auth.py`). With Supabase Auth, a role column on the user's profile plus row-level security is the usual replacement. If you keep Streamlit's Google sign-in instead, the email lists still work.
5. **Two leads can book the same slot.** Booking now goes through `booking.book`; the simulated version re-checks the slot inside one SQLite write (`BEGIN IMMEDIATE`) and raises `SlotTaken`. On Supabase, a unique constraint on (closer, call start time) is the equivalent. Google Calendar's free/busy check helps but does not replace it.
6. **Call times are plain text with one hard-coded time zone** (`"YYYY-MM-DD HH:MM"`, `storage.CALL_TIMEZONE`). Google Calendar needs time-zone-aware timestamps; storing UTC with the lead's zone alongside is the usual approach.
7. **Sample data loads whenever the app opens** (`storage.ensure_sample_data`, called from `app.py`). With a shared hosted database that should be a one-off seed script instead.

## Supabase database (2026-12-02)

At Calvin's request an agent wrote the Supabase storage code, so notes 2, 3 and 5 above are now handled in `storage.py`:

- **Note 2:** `storage.py` uses Supabase when a `DATABASE_URL` secret is set, and the local SQLite file otherwise (laptop and tests). The steps to create the project and add the secret are in `docs/hosting-and-sign-in.md`, Part 3. Those steps are yours.
- **Note 3:** with Supabase, the owner's offer edits are saved in the database (`notes` table, name `offer_json`) instead of `offer.json`.
- **Note 5:** on Supabase the double-booking check runs under a Postgres advisory lock (`pg_advisory_xact_lock`) inside one transaction. There is no unique constraint on the call time, because the sample leads' call times move every day and could collide with a real booking. With one closer that lock is enough; with several closers, switch to a unique constraint on (closer, call start time).
- **Not yet proven:** the Supabase path has been tested only with a stand-in for Postgres (`tests/test_storage_supabase.py`). The first real connection is the real test: check Settings → Database on the hosted app.
- **Still open (note 7):** sample data still loads when the app opens, once a day, into the same database as real leads (marked `is_sample`). Before real customers use it, turn that into a one-off seed step.
- **Security:** the tables have row level security switched on with no policies, so Supabase's public web API cannot read them. The app connects with the database password, which bypasses that. If you later add Supabase Auth or call the tables from a browser, you will need real policies.
- **Speed:** every storage call is one round trip to Supabase, and `get_lead` reads the whole leads table. Fine for a demo; with thousands of leads, query by id and cache per page run.

## Interfaces the UI will call (to be filled in at the contract stage)

The full list is in [contract.md](contract.md). The parts that are yours to fill in:

- **`booking.py`**: write a Google version of `BookingProvider` (`free_slots`, `book`, `send_confirmation`) and return it from `get_provider()` when it is configured. The pages call nothing else, so the screens need no change. `book` should raise `SlotTaken` if the time went in the meantime. The lead's email is on `Lead.email`.
- **`engine.next_chat_turn`**: the adaptive questions and the ending are yours. Keep the signature and the `ChatTurn` fields (`reply`, `suggested_replies`, `signals_known`, `done`): the progress bar reads `signals_known`, and the screen moves on when `done` is true.
- **`engine.qualifies`** and the `qualify_threshold` setting (default 60): tune the rule for who gets to book.
- Every lead gets a brief, qualified or not.

## Found during the build (2026-12-01)

8. **Nothing in code stops the AI ending the chat early.** The prompt asks for all five signals before `done`, and code forces the end at 8 questions (`engine.MAX_QUESTIONS`, with `engine.FINAL_REPLY`). If the AI sets `done` with signals still missing, the chat ends anyway. Part of your ending logic: decide whether code should refuse an early `done`, or whether the score's "not enough information" covers it.
9. **Sample data follows the new gate.** Only qualified sample leads have booked calls. If you change the threshold or the scoring, the sample leads' `qualified` values in `sample_data.json` were computed at 60.

## Found while testing the answer choices (2026-12-03)

10. **The AI's goodbye can still promise a next step.** In a real test chat the final message said "Jordan will be in touch with you soon", although the prompt says the goodbye must not mention a call or next steps, and the lead had not been scored yet. Part of your ending logic: either check the final message in code (like `engine.FINAL_REPLY`), or always use the fixed goodbye.
11. **The AI does not always give three answer choices.** Asked for exactly three, it sometimes returns two, both "ready" answers (seen on the budget question). The screen copes, because the "Other" box is always there.
