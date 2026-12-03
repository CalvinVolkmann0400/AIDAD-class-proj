"""Tests that drive the real screens (with Streamlit's AppTest), using a temporary database and the practice AI.

These catch what the other tests cannot: a page that crashes when it is opened or clicked, a role that
can open pages it should not, and the lead simulation from the social post to a booked call.
"""

from datetime import date

import pytest
from streamlit.testing.v1 import AppTest

import metrics
import storage

CLOSER_PAGES = ["app_pages/closer_appointments.py", "app_pages/lead_file.py"]
OWNER_PAGES = ["app_pages/owner_overview.py", "app_pages/owner_leads.py", "app_pages/lead_file.py",
               "app_pages/offer.py", "app_pages/settings.py"]
# Full answers: the practice AI scores these as a strong lead (qualified at the default threshold of 60).
STRONG_ANSWERS = [
    "I lost two big clients this spring and my income has been up and down ever since.",
    "I want three steady retainer clients by the end of the quarter, without chasing anyone.",
    "Yes, I paid for an online course last year and I have set a budget aside for this.",
    "It is just me, I run the business alone and I make the decisions myself.",
    "Within the next two weeks, as soon as I can fit it in around my current projects.",
]


@pytest.fixture
def app(tmp_path, monkeypatch):
    """The app, pointed at a throwaway database, with no API key (so the practice AI answers)."""
    real_connect = storage._connect
    monkeypatch.setattr(storage, "_connect", lambda _path: real_connect(tmp_path / "test.db"))
    monkeypatch.setattr(storage, "save_offer", lambda offer, path=None: None)  # never touch the real offer file
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    return AppTest.from_file("../app.py", default_timeout=30)


def keys(at) -> set:
    return {button.key for button in at.button}


def sign_in(at, role: str):
    at.run()
    at.button(key=f"demo_{role}").click().run()
    assert not at.exception
    return at


def open_simulation(at):
    at.run()
    at.button(key="lead_link").click().run()
    assert not at.exception
    return at


def start_chat(at, name: str, email: str = ""):
    """Tap the post's link, then fill in the welcome step."""
    at.button(key="post_link").click().run()
    at.text_input[0].set_value(name)
    at.text_input[1].set_value(email)
    next(button for button in at.button if button.label == "Start").click().run()
    assert not at.exception
    return next(lead for lead in storage.list_leads() if lead.name == name)


def type_other(at, answer: str):
    """Type an answer into the "Other" box under the AI's question, and send it."""
    box = next(field for field in at.text_input if (field.key or "").startswith("other_text_"))
    box.set_value(answer)
    next(button for button in at.button if (button.key or "").startswith("other_send_")).click().run()


def has_text(at, words: str) -> bool:
    return any(words in element.value for element in at.markdown)


# ---------- Sign-in and who sees what ----------

def test_sign_in_screen_offers_both_demo_accounts_and_the_lead_link(app):
    at = app.run()
    assert not at.exception
    assert {"demo_owner", "demo_closer", "lead_link"} <= keys(at)


@pytest.mark.parametrize("role, allowed, blocked", [
    ("closer", CLOSER_PAGES, ["app_pages/owner_overview.py", "app_pages/settings.py", "app_pages/offer.py"]),
    ("owner", OWNER_PAGES, ["app_pages/closer_appointments.py", "app_pages/lead_simulation.py"]),
])
def test_each_demo_account_sees_only_its_pages_and_signs_out(app, role, allowed, blocked):
    at = sign_in(app, role)
    for page in allowed:
        at.switch_page(page).run()
        assert not at.exception, page
    for page in blocked:
        with pytest.raises(ValueError):  # the page is not in this role's page list at all
            at.switch_page(page)
    at.button(key="sign_out").click().run()
    assert {"demo_owner", "demo_closer"} <= keys(at)  # back on the sign-in screen


def test_the_lead_simulation_cannot_open_the_dashboards(app):
    at = open_simulation(app)
    for page in ["app_pages/closer_appointments.py", "app_pages/owner_overview.py", "app_pages/settings.py"]:
        with pytest.raises(ValueError):
            at.switch_page(page)


# ---------- Every page opens ----------

@pytest.mark.parametrize("page", CLOSER_PAGES)
def test_every_closer_page_opens(app, page):
    at = sign_in(app, "closer")
    at.switch_page(page).run()
    assert not at.exception


@pytest.mark.parametrize("page", OWNER_PAGES)
def test_every_owner_page_opens(app, page):
    at = sign_in(app, "owner")
    at.switch_page(page).run()
    assert not at.exception


@pytest.mark.parametrize("period", ["This week", "Last 4 weeks", "All time"])
def test_the_overview_works_for_every_period_with_and_without_samples(app, period):
    at = sign_in(app, "owner")
    at.segmented_control(key="period").set_value(period).run()
    assert not at.exception
    at.toggle(key="overview_samples").set_value(False).run()
    assert not at.exception
    assert storage.get_setting("show_samples", "yes") == "no"


# ---------- The lead simulation, end to end ----------

def test_a_qualified_lead_books_a_call_that_the_closer_sees(app):
    at = open_simulation(app)
    clicks_before = storage.count_clicks()
    assert "post_link" in keys(at)
    lead = start_chat(at, "Alex Morgan", "alex@example.com")
    assert storage.count_clicks() == clicks_before + 1  # tapping the post's link counts one click

    for answer in STRONG_ANSWERS:
        assert any(key.startswith("reply_") for key in keys(at))  # the answer choices are offered...
        type_other(at, answer)  # ...but the lead types their own answer in the "Other" box
        assert not at.exception
    lead = storage.get_lead(lead.id)
    assert lead.chat_done and lead.qualified is True
    assert lead.score is not None and lead.brief is not None
    assert lead.call_time == ""  # no call until the lead picks a time

    day = at.pills(key="booking_day").value
    at.pills(key=f"booking_time_{day}").set_value(storage.CALL_SLOTS[0]).run()
    at.button(key="booking_confirm").click().run()
    assert not at.exception
    lead = storage.get_lead(lead.id)
    assert lead.call_time == f"{day} {storage.CALL_SLOTS[0]}" and lead.booking_ref.startswith("sim-")
    assert has_text(at, "will call you on") and has_text(at, "alex@example.com (simulated)")

    # The closer signs in and finds the call in Appointments.
    at.button(key="leave_simulation").click().run()
    at.button(key="demo_closer").click().run()
    assert not at.exception
    in_list = f"open_appt_{lead.id}" in keys(at)
    selected = any(header.value == "Alex Morgan" for header in at.header)
    assert in_list or selected


def test_a_lead_who_is_not_a_fit_gets_the_polite_ending_and_no_booking(app):
    at = open_simulation(app)
    lead = start_chat(at, "Casey Doe")
    at.button(key="reply_s1_2").click().run()  # "Just curious for now"
    for count in (3, 5, 7, 9):
        at.button(key=f"reply_s{count}_2").click().run()  # the short, unsure suggested reply each time
        assert not at.exception
    lead = storage.get_lead(lead.id)
    assert lead.chat_done and lead.qualified is False and lead.brief is not None  # every lead gets a brief
    assert lead.call_time == ""
    assert has_text(at, "Thanks for chatting")
    assert "booking_confirm" not in keys(at)


def test_refreshing_resumes_the_same_lead(app):
    at = open_simulation(app)
    lead = start_chat(at, "Robin Park")
    type_other(at, STRONG_ANSWERS[0])

    again = AppTest.from_file("../app.py", default_timeout=30)  # a refresh is a brand-new session
    again.query_params["lead"] = lead.token
    again.run()
    assert not again.exception
    assert has_text(again, STRONG_ANSWERS[0])
    assert "post_link" not in keys(again)
    clicks = storage.count_clicks()
    again.run()
    assert storage.count_clicks() == clicks  # a refresh does not count another click


def test_restart_starts_a_new_visitor(app):
    at = open_simulation(app)
    start_chat(at, "Jamie Lee")
    at.button(key="restart_simulation").click().run()
    assert "post_link" in keys(at)


# ---------- Owner and closer actions ----------

def test_owner_can_change_the_threshold_and_save_the_offer(app):
    at = sign_in(app, "owner")
    at.switch_page("app_pages/settings.py").run()
    at.slider(key="qualify_threshold").set_value(75).run()
    assert storage.qualify_threshold() == 75
    at.switch_page("app_pages/offer.py").run()
    next(button for button in at.button if button.label == "Save offer").click().run()
    assert not at.exception


def test_closer_records_a_call_result_once_the_call_has_passed(app):
    at = sign_in(app, "closer")
    at.segmented_control(key="appointments_tab").set_value("Past calls").run()
    assert not at.exception
    past = metrics.past_calls(storage.list_leads(), date.today())[0]
    if f"open_appt_{past.id}" in keys(at):
        at.button(key=f"open_appt_{past.id}").click().run()
    new_result = "no_show" if past.outcome != "no_show" else "closed"
    at.segmented_control(key=f"result_{past.id}").set_value(new_result).run()
    assert not at.exception
    assert storage.get_lead(past.id).outcome == new_result
