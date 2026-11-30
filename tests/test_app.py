"""Tests that drive the real screens (with Streamlit's AppTest), using a temporary database and the practice AI.

These catch what the other tests cannot: a page that crashes when it is opened or clicked.
"""

import pytest
from streamlit.testing.v1 import AppTest

import storage

CLOSER_PAGES = ["app_pages/closer_dashboard.py", "app_pages/closer_calendar.py", "app_pages/lead_file.py"]
OWNER_PAGES = ["app_pages/owner_funnel.py", "app_pages/owner_leads.py", "app_pages/lead_file.py",
               "app_pages/offer.py", "app_pages/settings.py"]
ANSWERS = [
    "I lost two big clients this spring and my income has been up and down ever since.",
    "I bought an online course last year but never finished it.",
    "It is just me, I run the business alone.",
    "Three steady retainer clients by the end of the quarter.",
    "Within the next two weeks.",
]


@pytest.fixture
def app(tmp_path, monkeypatch):
    """The app, pointed at a throwaway database, with no API key (so the practice AI answers)."""
    real_connect = storage._connect
    monkeypatch.setattr(storage, "_connect", lambda _path: real_connect(tmp_path / "test.db"))
    monkeypatch.setattr(storage, "save_offer", lambda offer, path=None: None)  # never touch the real offer file
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    return AppTest.from_file("../app.py", default_timeout=30)


def press(at, label):
    """Click the button with this label."""
    next(button for button in at.button if button.label == label).click().run()


def test_start_screen_offers_the_three_views(app):
    at = app.run()
    assert not at.exception
    assert {"role_lead", "role_closer", "role_owner"} <= {button.key for button in at.button}


@pytest.mark.parametrize("page", CLOSER_PAGES)
def test_every_closer_page_opens(app, page):
    at = app.run()
    at.button(key="role_closer").click().run()
    at.switch_page(page).run()
    assert not at.exception


@pytest.mark.parametrize("page", OWNER_PAGES)
def test_every_owner_page_opens(app, page):
    at = app.run()
    at.button(key="role_owner").click().run()
    at.switch_page(page).run()
    assert not at.exception


def test_a_lead_cannot_open_the_other_workspaces(app):
    at = app.run()
    at.button(key="role_lead").click().run()
    for page in ["app_pages/closer_dashboard.py", "app_pages/owner_funnel.py", "app_pages/settings.py"]:
        with pytest.raises(ValueError):  # the page is not in the lead's page list at all
            at.switch_page(page)


def test_a_closer_cannot_open_the_owner_pages(app):
    at = app.run()
    at.button(key="role_closer").click().run()
    with pytest.raises(ValueError):
        at.switch_page("app_pages/settings.py")


def test_lead_chat_from_name_to_booked_call(app):
    at = app.run()
    clicks_before = storage.count_clicks()
    at.button(key="role_lead").click().run()
    assert storage.count_clicks() == clicks_before + 1  # opening the chat counts one link click
    at.run()
    assert storage.count_clicks() == clicks_before + 1  # ...and reloading the page does not count again

    at.text_input[0].set_value("Alex Morgan")
    press(at, "Start the chat")
    for answer in ANSWERS:
        at.chat_input[0].set_value(answer).run()
    assert not at.exception

    lead = next(lead for lead in storage.list_leads() if lead.name == "Alex Morgan")
    assert lead.chat_done and lead.score is not None and lead.brief is not None
    assert lead.call_time == ""  # no call until the lead picks a time
    assert any(sub.value == "Pick a time for your call" for sub in at.subheader)

    day = at.session_state["call_day"]
    at.session_state[f"call_time_{day}"] = storage.free_slots(storage.list_leads(), __import__("datetime").date.today())[day][0]
    at.run()
    at.button(key="confirm_call").click().run()
    lead = storage.get_lead(lead.id)
    assert lead.call_time.startswith(day)
    assert any("You're all set, Alex" in box.value for box in at.success)


def test_owner_can_hide_sample_data_and_save_the_offer(app):
    at = app.run()
    at.button(key="role_owner").click().run()
    at.switch_page("app_pages/settings.py").run()
    at.toggle(key="show_samples").set_value(False).run()
    assert storage.get_setting("show_samples", "yes") == "no"
    at.switch_page("app_pages/owner_funnel.py").run()
    assert not at.exception
    assert at.metric[0].value == "0"  # no real link clicks in the test database
    at.switch_page("app_pages/offer.py").run()
    press(at, "Save offer")
    assert not at.exception


def test_closer_records_a_call_result(app):
    at = app.run()
    at.button(key="role_closer").click().run()
    at.switch_page("app_pages/closer_calendar.py").run()
    sam = next(lead for lead in storage.list_leads() if lead.name == "Sam Rivera")
    at.button(key=f"noshow_{sam.id}").click().run()
    assert not at.exception
    assert storage.get_lead(sam.id).outcome == "no_show"
