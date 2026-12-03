"""Tests for saving and loading (uses a temporary folder, never the real database)."""

import json
import sqlite3
from datetime import date

import storage
from models import Brief, DimensionScore, Lead, Message, Offer, ScoreResult

TODAY = date(2026, 11, 17)


def make_lead(token: str = "abc", **changes) -> Lead:
    lead = Lead(
        token=token, name="Sam Rivera", created_at="2026-11-16 18:00", source="test", call_time="",
        messages=[Message(role="ai", text="Hi"), Message(role="lead", text="Hello there")],
    )
    return lead.model_copy(update=changes)


def test_lead_round_trip(tmp_path):
    db = tmp_path / "test.db"
    lead = storage.save_lead(make_lead(), db)
    assert lead.id is not None
    assert storage.get_lead(lead.id, db) == lead
    assert storage.get_lead_by_token("abc", db) == lead


def test_saving_again_updates_the_same_row(tmp_path):
    db = tmp_path / "test.db"
    lead = storage.save_lead(make_lead(), db)
    lead.chat_done = True
    lead.outcome = "closed"
    lead.score = ScoreResult(
        enough_information=True,
        dimensions=[DimensionScore(name="urgency", score=4, reason="r", quote="Hello there", quote_verified=True)],
    )
    lead.brief = Brief(summary_lines=["a", "b", "c"], key_quotes=["Hello there"], unknowns=["x"], opening_line="Hi Sam")
    storage.save_lead(lead, db)
    assert len(storage.list_leads(db)) == 1
    assert storage.get_lead(lead.id, db) == lead


def test_new_lead_fields_round_trip(tmp_path):
    db = tmp_path / "test.db"
    lead = storage.save_lead(make_lead(email="sam@example.com", signals_known=["urgency", "intent"],
                                       qualified=False, booking_ref="sim-1234"), db)
    assert storage.get_lead(lead.id, db) == lead
    lead.qualified = None  # not scored yet is kept apart from "not qualified"
    storage.save_lead(lead, db)
    assert storage.get_lead(lead.id, db).qualified is None


def test_an_older_database_gets_the_new_columns(tmp_path):
    db = tmp_path / "old.db"
    connection = sqlite3.connect(db)
    connection.executescript(
        """CREATE TABLE leads (id INTEGER PRIMARY KEY AUTOINCREMENT, token TEXT UNIQUE, name TEXT, created_at TEXT,
               source TEXT, call_time TEXT, messages_json TEXT, chat_done INTEGER,
               score_json TEXT, brief_json TEXT, outcome TEXT, is_sample INTEGER);
           INSERT INTO leads (token, name, created_at, source, call_time, messages_json, chat_done, outcome, is_sample)
               VALUES ('old', 'Old Lead', '2026-11-01 09:00', 'test', '', '[]', 0, 'pending', 0);"""
    )
    connection.close()
    old = storage.get_lead_by_token("old", db)
    assert old.email == "" and old.signals_known == [] and old.qualified is None and old.booking_ref == ""


def test_book_call_time_refuses_a_time_someone_else_holds(tmp_path):
    db = tmp_path / "test.db"
    first, second = storage.save_lead(make_lead("one"), db), storage.save_lead(make_lead("two"), db)
    assert storage.book_call_time(first, "2026-11-18 10:00", "sim-a", db)
    assert not storage.book_call_time(second, "2026-11-18 10:00", "sim-b", db)
    assert second.call_time == "" and storage.get_lead(second.id, db).call_time == ""
    assert storage.get_lead(first.id, db).booking_ref == "sim-a"


def test_qualify_threshold_defaults_to_60_and_can_be_changed(tmp_path):
    db = tmp_path / "test.db"
    assert storage.qualify_threshold(db) == 60
    storage.set_setting("qualify_threshold", "70", db)
    assert storage.qualify_threshold(db) == 70


def test_missing_lead_returns_none(tmp_path):
    db = tmp_path / "test.db"
    assert storage.get_lead(99, db) is None
    assert storage.get_lead_by_token("nobody", db) is None


def test_clicks_are_counted(tmp_path):
    db = tmp_path / "test.db"
    assert storage.count_clicks(db) == 0
    storage.add_click(db)
    storage.add_click(db)
    assert storage.count_clicks(db) == 2


def test_the_same_visit_is_only_counted_once(tmp_path):
    db = tmp_path / "test.db"
    storage.add_click(db, visit="abc")
    storage.add_click(db, visit="abc")  # the same person refreshing the page
    storage.add_click(db, visit="xyz")
    assert storage.count_clicks(db) == 2


def test_sample_leads_and_clicks_can_be_left_out(tmp_path):
    db = tmp_path / "test.db"
    storage.save_lead(make_lead("real"), db)
    storage.save_lead(make_lead("sample", is_sample=True), db)
    storage.add_click(db)
    storage.add_click(db, is_sample=True)
    assert len(storage.list_leads(db)) == 2 and len(storage.list_leads(db, include_samples=False)) == 1
    assert storage.count_clicks(db) == 2 and storage.count_clicks(db, include_samples=False) == 1


def test_settings_are_remembered_and_survive_a_reset(tmp_path):
    db, sample = tmp_path / "test.db", tmp_path / "sample.json"
    write_sample_file(sample)
    assert storage.get_setting("show_samples", "yes", db) == "yes"
    storage.set_setting("show_samples", "no", db)
    storage.reset_to_sample_data(TODAY, db, sample)
    assert storage.get_setting("show_samples", "yes", db) == "no"


def test_free_slots_skip_taken_times_and_weekends():
    taken = [make_lead(call_time="2026-11-18 10:00"), make_lead(call_time="2026-11-18 11:30")]
    slots = storage.free_slots(taken, TODAY)  # TODAY is Tuesday 17 November 2026
    assert slots["2026-11-18"] == ["14:00", "15:30"]
    assert list(slots) == ["2026-11-18", "2026-11-19", "2026-11-20", "2026-11-23", "2026-11-24"]  # no weekend
    assert slots["2026-11-19"] == storage.CALL_SLOTS


def test_a_fully_booked_day_is_not_offered():
    taken = [make_lead(call_time=f"2026-11-18 {slot}") for slot in storage.CALL_SLOTS]
    assert "2026-11-18" not in storage.free_slots(taken, TODAY)


def write_sample_file(path):
    record = {"name": "Priya Nair", "source": "test", "chat_done": True, "call_in_days": -1, "call_at": "10:00",
              "outcome": "closed", "messages": [{"role": "ai", "text": "Hi"}, {"role": "lead", "text": "Hello"}],
              "score": None, "brief": None}
    abandoned = dict(record, name="Leo Park", chat_done=False, call_in_days=None, call_at=None, outcome="pending")
    abandoned["chat_days_ago"] = 9
    path.write_text(json.dumps({"click_days_ago": [1, 8, 15], "leads": [record, abandoned]}), encoding="utf-8")


def test_sample_data_loads_once_with_dates_around_today(tmp_path):
    db, sample = tmp_path / "test.db", tmp_path / "sample.json"
    write_sample_file(sample)
    storage.ensure_sample_data(TODAY, db, sample)
    storage.ensure_sample_data(TODAY, db, sample)  # a second call on the same day changes nothing
    leads = {lead.name: lead for lead in storage.list_leads(db)}
    assert len(leads) == 2 and all(lead.is_sample for lead in leads.values())
    assert leads["Priya Nair"].call_time == "2026-11-16 10:00"  # one day before "today"
    assert leads["Leo Park"].call_time == ""  # never finished the chat, so no call
    assert leads["Leo Park"].created_at.startswith("2026-11-08")  # nine days before "today"
    assert sorted(when[:10] for when in storage.click_dates(db))[:2] == ["2026-11-02", "2026-11-08"]
    assert storage.count_clicks(db) == 5  # 3 click-only visitors plus the 2 leads


def test_reset_removes_real_leads_and_reloads_samples(tmp_path):
    db, sample = tmp_path / "test.db", tmp_path / "sample.json"
    write_sample_file(sample)
    storage.save_lead(make_lead("real-lead"), db)
    storage.add_click(db)
    storage.reset_to_sample_data(TODAY, db, sample)
    assert storage.get_lead_by_token("real-lead", db) is None
    assert len(storage.list_leads(db)) == 2 and storage.count_clicks(db) == 5


def test_a_new_day_reloads_samples_but_keeps_real_leads(tmp_path):
    db, sample = tmp_path / "test.db", tmp_path / "sample.json"
    write_sample_file(sample)
    storage.ensure_sample_data(TODAY, db, sample)
    storage.save_lead(make_lead("real-lead"), db)
    storage.ensure_sample_data(date(2026, 11, 18), db, sample)
    leads = {lead.name: lead for lead in storage.list_leads(db)}
    assert leads["Priya Nair"].call_time == "2026-11-17 10:00"
    assert "Sam Rivera" in leads and len(leads) == 3


def test_offer_file_round_trip(tmp_path):
    offer = Offer(business_name="B", closer_name="C", offer_name="O", included=["x"], price="$1", length="1 day")
    storage.save_offer(offer, tmp_path / "offer.json")
    assert storage.load_offer(tmp_path / "offer.json") == offer


def test_real_offer_file_is_valid():
    assert storage.load_offer().business_name == "Maya Coaching"


# ----- Starting up with several visitors at once (the bug that broke the first hosted deploy) -----

import threading  # noqa: E402
import time  # noqa: E402

import pytest  # noqa: E402


def test_a_second_visitor_waits_until_the_tables_exist(tmp_path, monkeypatch):
    """Two visitors open the app at the same moment: the second must not find a half-made database."""
    db = tmp_path / "test.db"
    real_create = storage._create_tables
    first_has_started = threading.Event()

    def slow_create(connection):
        first_has_started.set()
        time.sleep(0.3)  # the first visitor is still creating the tables...
        real_create(connection)

    monkeypatch.setattr(storage, "_create_tables", slow_create)
    first = threading.Thread(target=storage.get_setting, args=("anything", "", db))
    first.start()
    first_has_started.wait(timeout=5)
    # ...when the second visitor arrives and asks for a setting. Without the lock it would query tables that do not exist yet.
    assert storage.get_setting("sample_loaded_on", "none yet", db) == "none yet"
    first.join()


def test_a_failed_setup_is_tried_again_next_time(tmp_path, monkeypatch):
    db = tmp_path / "test.db"
    real_create = storage._create_tables
    tries = []

    def fail_the_first_time(connection):
        tries.append(1)
        if len(tries) == 1:
            raise sqlite3.OperationalError("the disk was busy")
        real_create(connection)

    monkeypatch.setattr(storage, "_create_tables", fail_the_first_time)
    with pytest.raises(sqlite3.OperationalError):
        storage.count_clicks(db)
    assert storage.count_clicks(db) == 0  # the second visit sets the tables up properly
