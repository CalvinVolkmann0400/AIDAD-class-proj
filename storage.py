"""Saving and loading: the offer file, the database, and the sample data.

The database is one of two things, and the rest of the app does not care which:

- Supabase (hosted Postgres), when a DATABASE_URL is set. This is the permanent database: it
  keeps its data when the app restarts. The hosted copy of the app uses it.
- SQLite, a small database that lives in one file (sunsettr.db) and ships with Python. It is used
  on a laptop and in the tests, where no DATABASE_URL is set.

Both hold the same three tables, and the SQL below is written once for both:
  leads   one row per lead: their chat, score, brief, call time and call outcome
  clicks  one row each time somebody opens the lead chat link
  notes   small remembered facts and settings (for example whether sample data is shown)
"""

import json
import os
import secrets
import sqlite3
import tempfile
import threading
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path

from models import Lead, Offer

FOLDER = Path(__file__).parent
OFFER_FILE = FOLDER / "offer.json"
SAMPLE_FILE = FOLDER / "sample_data.json"
# The database file sits beside the code. If a host keeps that folder read-only, use its temporary folder instead.
DB_FILE = (FOLDER if os.access(FOLDER, os.W_OK) else Path(tempfile.gettempdir())) / "sunsettr.db"

CALL_SLOTS = ["10:00", "11:30", "14:00", "15:30"]  # the closer's daily call times
CALL_TIMEZONE = "Eastern Time"  # the closer's time zone; every call time is shown in it
COLUMNS = ("token, name, created_at, source, call_time, messages_json, chat_done,"
           " score_json, brief_json, outcome, is_sample, email, signals_json, qualified, booking_ref")
# Columns added after the first version of the app. Older SQLite files get them added on first open.
ADDED_COLUMNS = {
    "clicks": ["visit TEXT"],
    "leads": ["email TEXT", "signals_json TEXT", "qualified INTEGER", "booking_ref TEXT"],
}
QUALIFY_THRESHOLD_DEFAULT = "60"  # the total score (0-100) a lead needs to be offered a call

# The same three tables for Supabase. Row level security is switched on with no rules, which shuts
# Supabase's public web API out of these tables; this app is not affected, because it connects
# with the database password.
POSTGRES_SETUP = [
    """CREATE TABLE IF NOT EXISTS leads (
           id SERIAL PRIMARY KEY, token TEXT UNIQUE, name TEXT, created_at TEXT,
           source TEXT, call_time TEXT, messages_json TEXT, chat_done INTEGER,
           score_json TEXT, brief_json TEXT, outcome TEXT, is_sample INTEGER,
           email TEXT, signals_json TEXT, qualified INTEGER, booking_ref TEXT)""",
    "CREATE TABLE IF NOT EXISTS clicks (id SERIAL PRIMARY KEY, created_at TEXT, is_sample INTEGER, visit TEXT)",
    "CREATE TABLE IF NOT EXISTS notes (name TEXT PRIMARY KEY, value TEXT)",
    "ALTER TABLE leads ENABLE ROW LEVEL SECURITY",
    "ALTER TABLE clicks ENABLE ROW LEVEL SECURITY",
    "ALTER TABLE notes ENABLE ROW LEVEL SECURITY",
]


# ---------- The offer file ----------

def load_offer(path: Path = OFFER_FILE) -> Offer:
    """The offer the AI may answer from. With Supabase, an offer the owner edited is read from there."""
    if uses_supabase() and path == OFFER_FILE:
        saved = get_setting("offer_json", "")
        if saved:
            return Offer.model_validate_json(saved)
    return Offer.model_validate_json(path.read_text(encoding="utf-8"))  # the offer.json that ships with the app


def save_offer(offer: Offer, path: Path = OFFER_FILE) -> None:
    """Save the owner's edits. A hosted copy forgets changed files on a restart, so with Supabase
    the offer is kept in the database instead of in offer.json."""
    if uses_supabase() and path == OFFER_FILE:
        set_setting("offer_json", offer.model_dump_json())
        return
    path.write_text(offer.model_dump_json(indent=2), encoding="utf-8")


# ---------- Opening the database ----------

_checked: set[str] = set()  # database files whose tables have already been set up in this run
_setup_lock = threading.Lock()  # lets only one visitor at a time set the tables up
_sample_lock = threading.Lock()  # lets only one visitor at a time load the sample data
_pool = None  # the open connections to Supabase, made the first time they are needed


def uses_supabase(db_file: Path = DB_FILE) -> bool:
    """True when data goes to Supabase: a DATABASE_URL is set and no particular file was asked for.

    The tests always name their own temporary file, so they can never touch the real database.
    """
    return bool(os.environ.get("DATABASE_URL")) and Path(db_file) == DB_FILE


def database_kind() -> str:
    """Which database is in use, in words for the Settings page."""
    return "Supabase" if uses_supabase() else "Local file"


@contextmanager
def _open(db_file: Path):
    """Open the database for one piece of work.

    When the "with" block ends, the changes are saved. If something fails inside it, they are
    undone. Either way the connection is closed (SQLite) or handed back for reuse (Supabase).
    """
    if uses_supabase(db_file):
        with _postgres_pool().connection() as connection:
            yield _QuestionMarks(connection)
        return
    connection = _connect(db_file)
    try:
        with connection:  # "with" commits the change, or undoes it if something fails
            yield connection
    finally:
        connection.close()


def _connect(db_file: Path) -> sqlite3.Connection:
    """Open the SQLite file. The first time a file is opened, make sure its tables exist."""
    connection = sqlite3.connect(db_file)
    if str(db_file) in _checked:
        return connection
    # Two visitors can arrive at the same moment when the app starts. The lock makes the second one
    # wait until the first has finished creating the tables, instead of finding a half-made database.
    with _setup_lock:
        if str(db_file) not in _checked:
            _create_tables(connection)
            _checked.add(str(db_file))  # marked only now, when the tables really exist
    return connection


def _create_tables(connection: sqlite3.Connection) -> None:
    """Create the three SQLite tables if they are missing, and add any newer columns to an older file."""
    connection.executescript(
        """CREATE TABLE IF NOT EXISTS leads (
               id INTEGER PRIMARY KEY AUTOINCREMENT, token TEXT UNIQUE, name TEXT, created_at TEXT,
               source TEXT, call_time TEXT, messages_json TEXT, chat_done INTEGER,
               score_json TEXT, brief_json TEXT, outcome TEXT, is_sample INTEGER);
           CREATE TABLE IF NOT EXISTS clicks (
               id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, is_sample INTEGER, visit TEXT);
           CREATE TABLE IF NOT EXISTS notes (name TEXT PRIMARY KEY, value TEXT);"""
    )
    # Files made by an earlier version lack the newer columns: add any that are missing.
    for table, columns in ADDED_COLUMNS.items():
        existing = [column[1] for column in connection.execute(f"PRAGMA table_info({table})")]
        for column in columns:
            if column.split()[0] not in existing:
                try:
                    connection.execute(f"ALTER TABLE {table} ADD COLUMN {column}")
                except sqlite3.OperationalError:
                    pass  # another browser tab added the column a moment earlier


def _postgres_pool():
    """The open connections to Supabase. Made once, then shared by every visitor.

    Opening a connection to a database on the internet takes a moment, so a few are kept open
    and reused (a "pool") instead of opening a new one for every question.
    """
    global _pool
    with _setup_lock:
        if _pool is None:
            from psycopg_pool import ConnectionPool  # imported here so a laptop and the tests never need it

            pool = ConnectionPool(
                os.environ["DATABASE_URL"], min_size=1, max_size=4, timeout=15, open=True,
                kwargs={"prepare_threshold": None},  # Supabase's shared connection service needs this off
                check=ConnectionPool.check_connection,  # replace a connection that has gone stale
            )
            try:
                pool.wait(timeout=15)  # fail now, with a clear error, if the address or password is wrong
                with pool.connection() as connection:
                    for statement in POSTGRES_SETUP:
                        connection.execute(statement)
            except Exception:
                pool.close()  # do not leave a half-working pool retrying in the background
                raise
            _pool = pool
    return _pool


# What the database's own error text means, in plain words. Checked from top to bottom.
CONNECTION_CLUES = [
    ("password authentication failed", "The password in the address is wrong. Reset the database password in "
     "Supabase (Database in the left sidebar, then Settings) and put the new one in the address."),
    ("tenant or user not found", "Supabase does not recognise the project named in the address, or the project is "
     "paused. Open the project on supabase.com (click Restore if it is paused), then copy the Session pooler "
     "string again from the Connect button."),
    ("could not translate host name", "The host name in the address could not be found. This is usually a typo, "
     "or a symbol such as @, # or / in the password. Use a password of letters and digits only."),
    ("name or service not known", "The host name in the address could not be found. This is usually a typo, "
     "or a symbol such as @, # or / in the password. Use a password of letters and digits only."),
    ("network is unreachable", "The address is the Direct connection one, which this host cannot reach. "
     "Use the Session pooler string from the Connect button instead."),
    ("timeout", "The database did not answer. The project may be paused (open it on supabase.com and click "
     "Restore), or the address is not the Session pooler one."),
    ("ssl", "The secure connection failed. The address must end in exactly ?sslmode=require"),
    ("invalid", "The address is not written correctly. Check that it ends in exactly ?sslmode=require and that "
     "the password has letters and digits only."),
    ("too many", "Supabase has no free connections right now. Wait a minute and reload the page."),
]


def connection_problem() -> str:
    """Why Supabase cannot be reached, in plain words, for the error screen.

    It looks at the shape of the address first, then tries one connection and reads the database's
    own error. Only a description from the list above is returned, never the error text or the
    address themselves, because those can contain the password.
    """
    address = os.environ.get("DATABASE_URL", "")
    if address != address.strip() or " " in address:
        return "The address contains a space. Remove any spaces inside the quotes."
    if "[" in address or "]" in address:
        return ("The address still contains square brackets. Replace [YOUR-PASSWORD], brackets included, "
                "with the database password.")
    if not address.startswith(("postgresql://", "postgres://")):
        return "The address should start with postgresql:// (copy the whole Session pooler string)."
    if "pooler.supabase.com" not in address:
        return ("The address is not the Session pooler one. In Supabase click Connect, and copy the string "
                "under Session pooler (its host contains the word pooler).")
    try:
        import psycopg  # imported here so a laptop and the tests never need it

        psycopg.connect(address, connect_timeout=10).close()
    except Exception as problem:
        text = str(problem).lower()
        for clue, meaning in CONNECTION_CLUES:
            if clue in text:
                return meaning
        return (f"The database refused the connection for a reason this app does not recognise "
                f"({type(problem).__name__}). The exact text is in the host's log (Manage app).")
    return "The database answered this time. Reload the page."


class _QuestionMarks:
    """Lets the SQL below be written once: SQLite marks a value's place with "?", Postgres with "%s"."""

    def __init__(self, connection):
        self._connection = connection

    def execute(self, sql: str, values=()):
        return self._connection.execute(sql.replace("?", "%s"), values)


# ---------- Leads ----------

def _write_lead(connection, lead: Lead) -> None:
    """Insert or update one lead's row, inside a change the caller saves."""
    values = (
        lead.token, lead.name, lead.created_at, lead.source, lead.call_time,
        json.dumps([m.model_dump() for m in lead.messages]), int(lead.chat_done),
        lead.score.model_dump_json() if lead.score else None,
        lead.brief.model_dump_json() if lead.brief else None,
        lead.outcome, int(lead.is_sample),
        lead.email, json.dumps(lead.signals_known),
        None if lead.qualified is None else int(lead.qualified),  # NULL = not scored yet
        lead.booking_ref,
    )
    if lead.id is None:
        marks = ", ".join("?" * len(values))  # the ? marks keep data separate from the SQL
        # RETURNING id hands back the number the database gave the new row.
        row = connection.execute(f"INSERT INTO leads ({COLUMNS}) VALUES ({marks}) RETURNING id", values).fetchone()
        lead.id = row[0]
    else:
        settings = ", ".join(f"{column.strip()}=?" for column in COLUMNS.split(","))
        connection.execute(f"UPDATE leads SET {settings} WHERE id=?", values + (lead.id,))


def save_lead(lead: Lead, db_file: Path = DB_FILE) -> Lead:
    """Save a lead. A lead with no id is added as a new row; otherwise its row is updated."""
    with _open(db_file) as connection:
        _write_lead(connection, lead)
    return lead


def book_call_time(lead: Lead, call_time: str, booking_ref: str, db_file: Path = DB_FILE) -> bool:
    """Give the lead this call time, but only if nobody else holds it. Returns False if it is taken.

    The check and the save happen inside one locked change, so two leads confirming the same
    time at the same moment cannot both get it: the second one waits, then sees the time is taken.
    """
    check = "SELECT 1 FROM leads WHERE call_time=? AND token<>?"
    if uses_supabase(db_file):
        with _open(db_file) as connection:
            # Postgres's version of the lock: only one booking at a time holds it, until its change is saved.
            connection.execute("SELECT pg_advisory_xact_lock(1)")
            if connection.execute(check, (call_time, lead.token)).fetchone():
                return False
            lead.call_time, lead.booking_ref = call_time, booking_ref
            _write_lead(connection, lead)
            return True

    connection = _connect(db_file)
    connection.isolation_level = None  # we start and finish the change ourselves
    try:
        connection.execute("BEGIN IMMEDIATE")  # SQLite's version: locks the file for writing until COMMIT
        if connection.execute(check, (call_time, lead.token)).fetchone():
            connection.execute("ROLLBACK")
            return False
        lead.call_time, lead.booking_ref = call_time, booking_ref
        _write_lead(connection, lead)
        connection.execute("COMMIT")
        return True
    except Exception:
        if connection.in_transaction:
            connection.execute("ROLLBACK")
        raise
    finally:
        connection.close()


def _to_lead(row) -> Lead:
    """Turn one database row back into a Lead object."""
    return Lead.model_validate(
        {
            "id": row[0], "token": row[1], "name": row[2], "created_at": row[3], "source": row[4],
            "call_time": row[5], "messages": json.loads(row[6]), "chat_done": bool(row[7]),
            "score": json.loads(row[8]) if row[8] else None,
            "brief": json.loads(row[9]) if row[9] else None,
            "outcome": row[10], "is_sample": bool(row[11]),
            "email": row[12] or "", "signals_known": json.loads(row[13]) if row[13] else [],
            "qualified": None if row[14] is None else bool(row[14]), "booking_ref": row[15] or "",
        }
    )


def list_leads(db_file: Path = DB_FILE, include_samples: bool = True) -> list[Lead]:
    """Every lead, newest first. include_samples=False leaves out the sample leads."""
    with _open(db_file) as connection:
        rows = connection.execute(f"SELECT id, {COLUMNS} FROM leads ORDER BY created_at DESC, id DESC").fetchall()
    leads = [_to_lead(row) for row in rows]
    return leads if include_samples else [lead for lead in leads if not lead.is_sample]


def get_lead(lead_id: int, db_file: Path = DB_FILE) -> Lead | None:
    return next((lead for lead in list_leads(db_file) if lead.id == lead_id), None)


def get_lead_by_token(token: str, db_file: Path = DB_FILE) -> Lead | None:
    return next((lead for lead in list_leads(db_file) if lead.token == token), None)


# ---------- Link clicks ----------

def _write_click(connection, is_sample: bool, visit: str | None, created_at: str | None) -> None:
    """Add one link click, unless this visit was already counted."""
    seen = visit and connection.execute("SELECT 1 FROM clicks WHERE visit=?", (visit,)).fetchone()
    if not seen:
        when = created_at or datetime.now().strftime("%Y-%m-%d %H:%M")
        connection.execute("INSERT INTO clicks (created_at, is_sample, visit) VALUES (?, ?, ?)",
                           (when, int(is_sample), visit))


def add_click(db_file: Path = DB_FILE, is_sample: bool = False, visit: str | None = None,
              created_at: str | None = None) -> None:
    """Record that somebody opened the lead chat link (the top of the funnel).

    visit is a random code for one visit. A visit that was already counted (for
    example the same person refreshing the page) is not counted again.
    """
    with _open(db_file) as connection:
        _write_click(connection, is_sample, visit, created_at)


def click_dates(db_file: Path = DB_FILE, include_samples: bool = True) -> list[str]:
    """When each link click happened ("YYYY-MM-DD HH:MM"), for counting and for the weekly view."""
    where = "" if include_samples else " WHERE is_sample=0"
    with _open(db_file) as connection:
        rows = connection.execute("SELECT created_at FROM clicks" + where).fetchall()
    return [row[0] for row in rows]


def count_clicks(db_file: Path = DB_FILE, include_samples: bool = True) -> int:
    return len(click_dates(db_file, include_samples))


def free_slots(leads: list[Lead], today: date, days: int = 5) -> dict[str, list[str]]:
    """The call times a lead can still choose: the next few weekdays, minus times already taken.

    Returns a dictionary like {"2026-11-18": ["10:00", "14:00"], ...}.
    """
    taken = {lead.call_time for lead in leads}
    slots: dict[str, list[str]] = {}
    day = today
    while len(slots) < days:
        day += timedelta(days=1)
        if day.weekday() >= 5:  # 5 and 6 are Saturday and Sunday
            continue
        free = [slot for slot in CALL_SLOTS if f"{day} {slot}" not in taken]
        if free:
            slots[str(day)] = free
    return slots


# ---------- Settings (kept in the notes table) ----------

def _write_setting(connection, name: str, value: str) -> None:
    """Save one setting: add it, or replace the value if the name is already there."""
    connection.execute("INSERT INTO notes (name, value) VALUES (?, ?)"
                       " ON CONFLICT (name) DO UPDATE SET value = excluded.value", (name, value))


def get_setting(name: str, default: str, db_file: Path = DB_FILE) -> str:
    with _open(db_file) as connection:
        row = connection.execute("SELECT value FROM notes WHERE name=?", (name,)).fetchone()
    return row[0] if row else default


def qualify_threshold(db_file: Path = DB_FILE) -> int:
    """The total score a lead needs to book a call (the qualify_threshold setting)."""
    return int(get_setting("qualify_threshold", QUALIFY_THRESHOLD_DEFAULT, db_file))


def set_setting(name: str, value: str, db_file: Path = DB_FILE) -> None:
    with _open(db_file) as connection:
        _write_setting(connection, name, value)


# ---------- Sample data (invented leads that fill the dashboards) ----------

def ensure_sample_data(today: date, db_file: Path = DB_FILE, sample_file: Path = SAMPLE_FILE) -> None:
    """Load the sample leads once per day, with dates placed around today.

    The sample file stores each date as "so many days from today", so the
    dashboards always show some upcoming calls, some past ones and a few weeks of history.
    Each sample lead gets a random link code, like a real lead, so its link cannot be guessed.
    The old samples are removed and the new ones added in one change, so a visitor never
    sees them half-loaded, and the lock stops two visitors loading them at the same moment.
    """
    with _sample_lock:
        if not sample_file.exists() or get_setting("sample_loaded_on", "", db_file) == str(today):
            return
        data = json.loads(sample_file.read_text(encoding="utf-8"))
        with _open(db_file) as connection:
            _delete_rows(connection, only_samples=True)
            for number, record in enumerate(data["leads"], start=1):
                has_call = record.get("call_in_days") is not None
                call_day = today + timedelta(days=record["call_in_days"]) if has_call else today
                # A lead with a call chatted two days before it; one who left mid-chat has its own date.
                chatted_on = (call_day - timedelta(days=2) if has_call
                              else today - timedelta(days=record.get("chat_days_ago", 1)))
                created_at = f"{chatted_on} 09:{number:02d}"
                _write_lead(connection, Lead(
                    token=secrets.token_urlsafe(6), name=record["name"], source=record["source"],
                    created_at=created_at, call_time=f"{call_day} {record['call_at']}" if has_call else "",
                    messages=record["messages"], chat_done=record["chat_done"],
                    score=record["score"], brief=record["brief"],
                    outcome=record["outcome"], is_sample=True,
                    signals_known=record.get("signals_known", []), qualified=record.get("qualified"),
                    booking_ref=f"sim-sample-{number}" if has_call else "",
                ))
                _write_click(connection, True, None, created_at)  # every sample lead clicked the link too
            for days_ago in data["click_days_ago"]:  # visitors who opened the link and never typed anything
                _write_click(connection, True, None, f"{today - timedelta(days=days_ago)} 12:00")
            _write_setting(connection, "sample_loaded_on", str(today))


def reset_to_sample_data(today: date, db_file: Path = DB_FILE, sample_file: Path = SAMPLE_FILE) -> None:
    """Wipe every lead and click, then load the sample data fresh."""
    with _open(db_file) as connection:
        _delete_rows(connection, only_samples=False)
    ensure_sample_data(today, db_file, sample_file)


def _delete_rows(connection, only_samples: bool) -> None:
    """Remove leads and clicks (all of them, or only the sample ones), inside a change the caller saves."""
    where = " WHERE is_sample=1" if only_samples else ""
    connection.execute("DELETE FROM leads" + where)
    connection.execute("DELETE FROM clicks" + where)
    connection.execute("DELETE FROM notes WHERE name='sample_loaded_on'")
