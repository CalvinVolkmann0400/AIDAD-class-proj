"""Saving and loading: the offer file, the SQLite database, and the sample data.

SQLite is a small database that lives in one file (sunsettr.db) and ships with Python.
There are three tables:
  leads   one row per lead: their chat, score, brief, call time and call outcome
  clicks  one row each time somebody opens the lead chat link
  notes   small remembered facts and settings (for example whether sample data is shown)
"""

import json
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

from models import Lead, Offer

FOLDER = Path(__file__).parent
OFFER_FILE = FOLDER / "offer.json"
SAMPLE_FILE = FOLDER / "sample_data.json"
DB_FILE = FOLDER / "sunsettr.db"

CALL_SLOTS = ["10:00", "11:30", "14:00", "15:30"]  # the closer's daily call times
CALL_TIMEZONE = "Eastern Time"  # the closer's time zone; every call time is shown in it
COLUMNS = ("token, name, created_at, source, call_time, messages_json, chat_done,"
           " score_json, brief_json, outcome, is_sample")


# ---------- The offer file ----------

def load_offer(path: Path = OFFER_FILE) -> Offer:
    return Offer.model_validate_json(path.read_text(encoding="utf-8"))


def save_offer(offer: Offer, path: Path = OFFER_FILE) -> None:
    path.write_text(offer.model_dump_json(indent=2), encoding="utf-8")


# ---------- The database ----------

_checked: set[str] = set()  # database files whose tables have already been checked in this run


def _connect(db_file: Path) -> sqlite3.Connection:
    """Open the database. The first time a file is opened, make sure its tables exist."""
    connection = sqlite3.connect(db_file)
    if str(db_file) in _checked:
        return connection
    _checked.add(str(db_file))
    connection.executescript(
        """CREATE TABLE IF NOT EXISTS leads (
               id INTEGER PRIMARY KEY AUTOINCREMENT, token TEXT UNIQUE, name TEXT, created_at TEXT,
               source TEXT, call_time TEXT, messages_json TEXT, chat_done INTEGER,
               score_json TEXT, brief_json TEXT, outcome TEXT, is_sample INTEGER);
           CREATE TABLE IF NOT EXISTS clicks (
               id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, is_sample INTEGER, visit TEXT);
           CREATE TABLE IF NOT EXISTS notes (name TEXT PRIMARY KEY, value TEXT);"""
    )
    # Databases made by an earlier version have no "visit" column yet: add it.
    if "visit" not in [column[1] for column in connection.execute("PRAGMA table_info(clicks)")]:
        try:
            connection.execute("ALTER TABLE clicks ADD COLUMN visit TEXT")
        except sqlite3.OperationalError:
            pass  # another browser tab added the column a moment earlier
    return connection


def save_lead(lead: Lead, db_file: Path = DB_FILE) -> Lead:
    """Save a lead. A lead with no id is added as a new row; otherwise its row is updated."""
    values = (
        lead.token, lead.name, lead.created_at, lead.source, lead.call_time,
        json.dumps([m.model_dump() for m in lead.messages]), int(lead.chat_done),
        lead.score.model_dump_json() if lead.score else None,
        lead.brief.model_dump_json() if lead.brief else None,
        lead.outcome, int(lead.is_sample),
    )
    connection = _connect(db_file)
    with connection:  # "with" commits the change, or undoes it if something fails
        if lead.id is None:
            marks = ", ".join("?" * len(values))  # the ? marks keep data separate from the SQL
            lead.id = connection.execute(f"INSERT INTO leads ({COLUMNS}) VALUES ({marks})", values).lastrowid
        else:
            settings = ", ".join(f"{column.strip()}=?" for column in COLUMNS.split(","))
            connection.execute(f"UPDATE leads SET {settings} WHERE id=?", values + (lead.id,))
    connection.close()
    return lead


def _to_lead(row) -> Lead:
    """Turn one database row back into a Lead object."""
    return Lead.model_validate(
        {
            "id": row[0], "token": row[1], "name": row[2], "created_at": row[3], "source": row[4],
            "call_time": row[5], "messages": json.loads(row[6]), "chat_done": bool(row[7]),
            "score": json.loads(row[8]) if row[8] else None,
            "brief": json.loads(row[9]) if row[9] else None,
            "outcome": row[10], "is_sample": bool(row[11]),
        }
    )


def list_leads(db_file: Path = DB_FILE, include_samples: bool = True) -> list[Lead]:
    """Every lead, newest first. include_samples=False leaves out the sample leads."""
    connection = _connect(db_file)
    rows = connection.execute(f"SELECT id, {COLUMNS} FROM leads ORDER BY created_at DESC, id DESC").fetchall()
    connection.close()
    leads = [_to_lead(row) for row in rows]
    return leads if include_samples else [lead for lead in leads if not lead.is_sample]


def get_lead(lead_id: int, db_file: Path = DB_FILE) -> Lead | None:
    return next((lead for lead in list_leads(db_file) if lead.id == lead_id), None)


def get_lead_by_token(token: str, db_file: Path = DB_FILE) -> Lead | None:
    return next((lead for lead in list_leads(db_file) if lead.token == token), None)


def add_click(db_file: Path = DB_FILE, is_sample: bool = False, visit: str | None = None,
              created_at: str | None = None) -> None:
    """Record that somebody opened the lead chat link (the top of the funnel).

    visit is a random code for one visit. A visit that was already counted (for
    example the same person refreshing the page) is not counted again.
    """
    connection = _connect(db_file)
    with connection:
        seen = visit and connection.execute("SELECT 1 FROM clicks WHERE visit=?", (visit,)).fetchone()
        if not seen:
            when = created_at or datetime.now().strftime("%Y-%m-%d %H:%M")
            connection.execute("INSERT INTO clicks (created_at, is_sample, visit) VALUES (?, ?, ?)",
                               (when, int(is_sample), visit))
    connection.close()


def click_dates(db_file: Path = DB_FILE, include_samples: bool = True) -> list[str]:
    """When each link click happened ("YYYY-MM-DD HH:MM"), for counting and for the weekly view."""
    where = "" if include_samples else " WHERE is_sample=0"
    connection = _connect(db_file)
    rows = connection.execute("SELECT created_at FROM clicks" + where).fetchall()
    connection.close()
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

def get_setting(name: str, default: str, db_file: Path = DB_FILE) -> str:
    connection = _connect(db_file)
    row = connection.execute("SELECT value FROM notes WHERE name=?", (name,)).fetchone()
    connection.close()
    return row[0] if row else default


def set_setting(name: str, value: str, db_file: Path = DB_FILE) -> None:
    connection = _connect(db_file)
    with connection:
        connection.execute("INSERT OR REPLACE INTO notes VALUES (?, ?)", (name, value))
    connection.close()


# ---------- Sample data (invented leads that fill the dashboards) ----------

def ensure_sample_data(today: date, db_file: Path = DB_FILE, sample_file: Path = SAMPLE_FILE) -> None:
    """Load the sample leads once per day, with dates placed around today.

    The sample file stores each date as "so many days from today", so the
    dashboards always show some upcoming calls, some past ones and a few weeks of history.
    """
    if not sample_file.exists() or get_setting("sample_loaded_on", "", db_file) == str(today):
        return
    _delete(db_file, only_samples=True)
    data = json.loads(sample_file.read_text(encoding="utf-8"))
    for number, record in enumerate(data["leads"], start=1):
        has_call = record.get("call_in_days") is not None
        call_day = today + timedelta(days=record["call_in_days"]) if has_call else today
        # A lead with a call chatted two days before it; one who left mid-chat has its own date.
        chatted_on = call_day - timedelta(days=2) if has_call else today - timedelta(days=record.get("chat_days_ago", 1))
        created_at = f"{chatted_on} 09:{number:02d}"
        save_lead(
            Lead(
                token=f"sample-{number}", name=record["name"], source=record["source"], created_at=created_at,
                call_time=f"{call_day} {record['call_at']}" if has_call else "",
                messages=record["messages"], chat_done=record["chat_done"],
                score=record["score"], brief=record["brief"],
                outcome=record["outcome"], is_sample=True,
            ),
            db_file,
        )
        add_click(db_file, is_sample=True, created_at=created_at)  # every sample lead clicked the link too
    for days_ago in data["click_days_ago"]:  # visitors who opened the link and never typed anything
        add_click(db_file, is_sample=True, created_at=f"{today - timedelta(days=days_ago)} 12:00")
    set_setting("sample_loaded_on", str(today), db_file)


def reset_to_sample_data(today: date, db_file: Path = DB_FILE, sample_file: Path = SAMPLE_FILE) -> None:
    """Wipe every lead and click, then load the sample data fresh."""
    _delete(db_file, only_samples=False)
    ensure_sample_data(today, db_file, sample_file)


def _delete(db_file: Path, only_samples: bool) -> None:
    where = " WHERE is_sample=1" if only_samples else ""
    connection = _connect(db_file)
    with connection:
        connection.execute("DELETE FROM leads" + where)
        connection.execute("DELETE FROM clicks" + where)
        connection.execute("DELETE FROM notes WHERE name='sample_loaded_on'")
    connection.close()
