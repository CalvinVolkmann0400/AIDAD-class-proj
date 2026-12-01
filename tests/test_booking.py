"""Tests for booking a call with the simulated provider (uses a temporary database)."""

from datetime import date

import pytest

import booking
import storage
from models import Lead, Message, Offer

TODAY = date(2026, 11, 17)  # a Tuesday
OFFER = Offer(business_name="Maya Coaching", closer_name="Jordan", offer_name="Test Program",
              included=["Weekly call"], price="$3,000", length="90 days")


def make_lead(token: str) -> Lead:
    return Lead(token=token, name="Sam Rivera", created_at="2026-11-16 18:00", source="test", call_time="",
                email=f"{token}@example.com", chat_done=True, qualified=True,
                messages=[Message(role="ai", text="Hi"), Message(role="lead", text="Hello there")])


def test_get_provider_is_the_simulated_one_until_calvins_is_set_up():
    provider = booking.get_provider()
    assert isinstance(provider, booking.SimulatedBooking) and provider.name == "Simulated"


def test_booking_saves_the_time_and_returns_a_simulated_id(tmp_path):
    db = tmp_path / "test.db"
    provider = booking.SimulatedBooking(db)
    lead = storage.save_lead(make_lead("sam"), db)
    ref = provider.book(lead, "2026-11-18 10:00")
    assert ref.startswith("sim-") and lead.booking_ref == ref
    saved = storage.get_lead(lead.id, db)
    assert saved.call_time == "2026-11-18 10:00" and saved.booking_ref == ref
    assert "10:00" not in provider.free_slots(TODAY)["2026-11-18"]


def test_a_time_taken_after_it_was_shown_raises_slot_taken(tmp_path):
    db = tmp_path / "test.db"
    provider = booking.SimulatedBooking(db)
    slow, quick = storage.save_lead(make_lead("slow"), db), storage.save_lead(make_lead("quick"), db)
    shown = provider.free_slots(TODAY)  # the slow lead sees 10:00 as free...
    assert "10:00" in shown["2026-11-18"]
    provider.book(quick, "2026-11-18 10:00")  # ...but the quick lead confirms it first
    with pytest.raises(booking.SlotTaken):
        provider.book(slow, "2026-11-18 10:00")
    assert storage.get_lead(slow.id, db).call_time == "" and slow.booking_ref == ""


def test_confirmation_receipt_names_the_email_and_says_simulated(tmp_path):
    provider = booking.SimulatedBooking(tmp_path / "test.db")
    assert provider.send_confirmation(make_lead("sam"), OFFER) == "Confirmation email to sam@example.com (simulated)"
