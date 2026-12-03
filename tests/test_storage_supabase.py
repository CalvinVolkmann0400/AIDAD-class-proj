"""Tests for the Supabase side of storage.py, without a real Supabase database.

A stand-in plays the part of the Postgres connection pool. It accepts Postgres-style SQL
("%s" placeholders) and runs it on a temporary SQLite file, so these tests check that the
Supabase code path is wired correctly. They cannot prove the SQL runs on real Postgres:
that is checked once, by hand, on the hosted app's Settings page.
"""

import sqlite3
from contextlib import contextmanager
from datetime import date

import pytest

import storage
from models import Lead, Message

TODAY = date(2026, 12, 2)


class FakePostgres:
    """Looks like a Postgres connection to storage.py, but keeps the data in SQLite."""

    def __init__(self, db: sqlite3.Connection, seen: list[str]):
        self.db, self.seen = db, seen

    def execute(self, sql: str, values=()):
        self.seen.append(sql)
        assert "?" not in sql, "SQL sent to Postgres must use %s, not ?"
        if "pg_advisory_xact_lock" in sql:  # the booking lock exists only in Postgres
            return self.db.execute("SELECT 1")
        return self.db.execute(sql.replace("%s", "?"), values)


class FakePool:
    def __init__(self, path):
        self.path, self.seen = path, []
        setup = sqlite3.connect(path)
        storage._create_tables(setup)
        setup.close()

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path)
        try:
            yield FakePostgres(db, self.seen)
            db.commit()  # like the real pool: save on success...
        except Exception:
            db.rollback()  # ...undo on failure
            raise
        finally:
            db.close()


@pytest.fixture
def supabase(tmp_path, monkeypatch):
    """Make storage.py believe a Supabase address is set, with the stand-in pool behind it."""
    pool = FakePool(tmp_path / "pretend-postgres.db")
    monkeypatch.setenv("DATABASE_URL", "postgresql://pretend")
    monkeypatch.setattr(storage, "_postgres_pool", lambda: pool)
    return pool


def make_lead(token: str = "abc") -> Lead:
    return Lead(token=token, name="Sam Rivera", created_at="2026-12-01 18:00", source="test", call_time="",
                messages=[Message(role="ai", text="Hi"), Message(role="lead", text="Hello there")])


def test_supabase_is_used_only_with_an_address_and_the_default_file(tmp_path, monkeypatch):
    assert not storage.uses_supabase()  # the tests start with no address
    monkeypatch.setenv("DATABASE_URL", "postgresql://pretend")
    assert storage.uses_supabase() and storage.database_kind() == "Supabase"
    assert not storage.uses_supabase(tmp_path / "some-test.db")  # a named file always means SQLite


def test_question_marks_become_postgres_placeholders():
    sent = []

    class Recorder:
        def execute(self, sql, values=()):
            sent.append((sql, values))

    storage._QuestionMarks(Recorder()).execute("SELECT 1 FROM leads WHERE token=? AND name=?", ("a", "b"))
    assert sent == [("SELECT 1 FROM leads WHERE token=%s AND name=%s", ("a", "b"))]


def test_leads_clicks_and_settings_round_trip_through_supabase(supabase):
    lead = storage.save_lead(make_lead())
    assert lead.id is not None  # the id comes back from INSERT ... RETURNING id
    lead.chat_done = True
    storage.save_lead(lead)
    assert storage.get_lead(lead.id) == lead and len(storage.list_leads()) == 1

    storage.add_click(visit="v1")
    storage.add_click(visit="v1")  # the same visit again
    assert storage.count_clicks() == 1

    assert storage.get_setting("show_samples", "yes") == "yes"
    storage.set_setting("show_samples", "no")
    storage.set_setting("show_samples", "yes")  # saving twice replaces the value
    assert storage.get_setting("show_samples", "no") == "yes"


def test_an_edited_offer_is_kept_in_supabase_not_in_the_file(supabase):
    shipped = storage.OFFER_FILE.read_text(encoding="utf-8")
    offer = storage.load_offer()  # nothing saved yet, so this is the offer.json that ships with the app
    storage.save_offer(offer.model_copy(update={"price": "$1,234"}))
    assert storage.load_offer().price == "$1,234"
    assert storage.OFFER_FILE.read_text(encoding="utf-8") == shipped  # the file itself was not touched


def test_booking_through_supabase_takes_the_lock_and_refuses_a_taken_time(supabase):
    first, second = storage.save_lead(make_lead("one")), storage.save_lead(make_lead("two"))
    assert storage.book_call_time(first, "2026-12-03 10:00", "ref-1") is True
    assert any("pg_advisory_xact_lock" in sql for sql in supabase.seen)
    assert storage.book_call_time(second, "2026-12-03 10:00", "ref-2") is False
    assert storage.get_lead(second.id).call_time == ""
    assert storage.book_call_time(second, "2026-12-03 11:30", "ref-2") is True


def test_a_failed_change_is_undone(supabase):
    with pytest.raises(sqlite3.OperationalError):
        with storage._open(storage.DB_FILE) as connection:
            storage._write_lead(connection, make_lead())
            connection.execute("SELECT * FROM a_table_that_does_not_exist")
    assert storage.list_leads() == []  # the lead written before the failure was not kept


def test_sample_data_loads_and_resets_through_supabase(supabase):
    storage.ensure_sample_data(TODAY)
    samples = len(storage.list_leads())
    assert samples > 0 and storage.count_clicks() >= samples
    storage.ensure_sample_data(TODAY)  # a second call on the same day changes nothing
    assert len(storage.list_leads()) == samples

    storage.save_lead(make_lead("real"))
    storage.reset_to_sample_data(TODAY)
    assert len(storage.list_leads()) == samples and storage.get_lead_by_token("real") is None


# ----- Explaining a failed connection (no real connection is made in these tests) -----

POOLER = "postgresql://postgres.abc:{password}@aws-0-us-east-1.pooler.supabase.com:5432/postgres?sslmode=require"


def test_the_shape_of_the_address_is_checked_before_connecting(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", POOLER.format(password="[YOUR-PASSWORD]"))
    assert "square brackets" in storage.connection_problem()
    monkeypatch.setenv("DATABASE_URL", "postgresql://postgres:secret@db.abc.supabase.co:5432/postgres")
    assert "not the Session pooler" in storage.connection_problem()
    monkeypatch.setenv("DATABASE_URL", " " + POOLER.format(password="secret"))
    assert "space" in storage.connection_problem()


def test_the_databases_error_is_explained_without_showing_it(monkeypatch):
    import psycopg

    def refuse(address, **options):
        raise psycopg.OperationalError('FATAL: password authentication failed for user "postgres.abc"')

    monkeypatch.setattr(psycopg, "connect", refuse)
    monkeypatch.setenv("DATABASE_URL", POOLER.format(password="topsecret"))
    explanation = storage.connection_problem()
    assert "password in the address is wrong" in explanation
    assert "topsecret" not in explanation and "postgres.abc" not in explanation
