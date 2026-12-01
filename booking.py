"""Booking a sales call and confirming it: the one place the pages go to for this.

The pages only ever call get_provider() and then the three methods below
(free_slots, book, send_confirmation). Today the provider is SimulatedBooking:
it takes free times from our own database, saves the booked lead, and sends
no email. Calvin's Google Calendar and Gmail version will be a second class with
the same three methods, returned by get_provider() once it is set up, so the
screens will not need to change.
"""

from datetime import date
from pathlib import Path
from secrets import token_hex
from typing import Protocol

import storage
from models import Lead, Offer


class SlotTaken(Exception):
    """Raised by book() when the chosen time was taken by someone else a moment ago."""


class BookingProvider(Protocol):
    """What every booking provider must offer. The pages rely on nothing else."""

    name: str  # shown on screen, for example "Simulated" or "Google Calendar"

    def free_slots(self, today: date, days: int = 5) -> dict[str, list[str]]:
        """The times a lead can still pick, like {"2026-12-03": ["10:00", "14:00"], ...}."""
        ...

    def book(self, lead: Lead, call_time: str) -> str:
        """Book the call ("YYYY-MM-DD HH:MM"), save it on the lead and return a booking id.

        Raises SlotTaken if the time is no longer free.
        """
        ...

    def send_confirmation(self, lead: Lead, offer: Offer) -> str:
        """Tell the lead their call is booked. Returns a one-line receipt for the screen."""
        ...


class SimulatedBooking:
    """The demo provider: free times come from our database, and no email is really sent."""

    name = "Simulated"

    def __init__(self, db_file: Path | None = None):
        self.db_file = db_file or storage.DB_FILE  # looked up now, so a test can point storage elsewhere

    def free_slots(self, today: date, days: int = 5) -> dict[str, list[str]]:
        return storage.free_slots(storage.list_leads(self.db_file), today, days)

    def book(self, lead: Lead, call_time: str) -> str:
        # The time is checked again at the moment of saving (not just when the times were shown),
        # so if another lead took it in the meantime this lead is told, instead of double-booked.
        booking_ref = f"sim-{token_hex(4)}"
        if not storage.book_call_time(lead, call_time, booking_ref, self.db_file):
            raise SlotTaken(f"{call_time} was just taken. Please pick another time.")
        return booking_ref

    def send_confirmation(self, lead: Lead, offer: Offer) -> str:
        if not lead.email:
            return "No email address was given, so no confirmation was sent (simulated)"
        return f"Confirmation email to {lead.email} (simulated)"


def get_provider() -> BookingProvider:
    """The booking provider in use: SimulatedBooking until Calvin's Google provider is configured."""
    # Calvin: return the Google Calendar provider here when its settings are present.
    return SimulatedBooking()
