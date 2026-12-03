# Instructions for coding agents in this repo

These rules apply to every coding agent (Claude Code, Codex, Cursor and others) and to every task.

## The stack is fixed: Python and Streamlit

- This is a class project, and the class requires Python. The app is **Python with Streamlit** for every screen, and it stays that way.
- Do not propose, add or migrate to another front-end language or framework (no Next.js, React, Vue, TypeScript, or a separate JavaScript front end). Design work happens inside Streamlit: its theme file, its components, and the CSS and HTML Streamlit allows.
- Keep the AI and the data in Python too (`engine.py`, `llm.py`, `models.py`, `storage.py`, `metrics.py`).
- If something seems impossible within this stack, say so and ask. Never switch the stack on your own.

## Ownership

- **Calvin** owns hosting (Vercel and Supabase), the Google Calendar and Gmail connection on the closer account, how the chatbot adapts its questions, and the chatbot actually ending the chat and booking the call. Do not build those parts. Build the screens and the interfaces his code plugs into, with a simulated version so the demo works without his parts.
- **One exception, made by Calvin on 2026-12-02:** he asked an agent to write the Supabase database code. It lives in `storage.py`, which uses Supabase when a `DATABASE_URL` secret is set and a local SQLite file otherwise. Agents may maintain that code. Calvin still owns the Supabase account, the project and its secrets: never create, change or read those.
- Anything you notice that belongs to Calvin goes in [docs/overhaul/notes-for-calvin.md](docs/overhaul/notes-for-calvin.md), not into the code.

## Where things are explained

- How the app is built and why: [README.md](README.md) and [docs/code-walkthrough.md](docs/code-walkthrough.md).
- The current redesign, its decisions and its open questions: [docs/overhaul/plan.md](docs/overhaul/plan.md).
- Run the app with `uv run streamlit run app.py`, and the tests with `uv run pytest`.
