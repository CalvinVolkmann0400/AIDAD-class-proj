"""The entry point of the app. Start it with:  uv run streamlit run app.py

This file decides WHO is using the app and shows only that person's pages:
  nobody  the sign-in screen
  lead    the lead simulation (no sign-in; opened with ...?lead=new, or ?lead=<code> to resume)
  closer  Appointments and the lead file
  owner   Overview, all leads, the lead file, the offer and the settings
The pages themselves live in the app_pages/ folder, one file each.
"""

import os
from datetime import date

import streamlit as st

import auth
import storage
import ui

# On a hosted copy the AI key comes from the host's secrets box instead of a local .env file.
if not os.environ.get("GEMINI_API_KEY") and auth.secret("GEMINI_API_KEY"):
    os.environ["GEMINI_API_KEY"] = auth.secret("GEMINI_API_KEY")
# The same goes for the address of the permanent database (Supabase). With no address, the app
# saves to a local file instead (see storage.py). The tests set an empty address on purpose, and
# "not in" respects that, so a test run can never pick up the real database.
if "DATABASE_URL" not in os.environ and auth.secret("DATABASE_URL"):
    os.environ["DATABASE_URL"] = auth.secret("DATABASE_URL")

# ----- Who is this? -----
# st.session_state is Streamlit's memory between clicks, one per browser tab.
# A link ending in ?lead=new opens the lead simulation for a new visitor; ?lead=<code> resumes that
# lead's chat (the page puts the code in the address bar, so a refresh carries on where it was).
lead_link = st.query_params.get("lead")
if lead_link:
    st.session_state.role = "lead"
    if "lead_token" not in st.session_state or (lead_link != "new" and lead_link != st.session_state.lead_token):
        st.session_state.lead_token = lead_link
elif st.session_state.get("role") != "lead":
    st.session_state.role = auth.account_role()  # "owner", "closer", or None for the sign-in screen
role = st.session_state.role

# The lead and the sign-in screen are narrow and centred; the closer and the owner get the full width.
st.set_page_config(page_title="Sunsettr", page_icon=":material/wb_twilight:",
                   layout="wide" if role in ("closer", "owner") else "centered")

# Make sure the sample leads are loaded, with dates placed around today.
try:
    storage.ensure_sample_data(date.today())
except Exception as problem:
    if not storage.uses_supabase():
        raise  # a problem with the local file is a bug: show it in full
    # The permanent database could not be reached. Say so plainly instead of showing a wall of code.
    # Only the kind of problem is shown, never its text, because the text can contain the address.
    st.error("The app could not reach its database, so nothing can be loaded or saved right now. "
             "Check that the Supabase project is running and that `DATABASE_URL` in the app's secrets "
             f"is the Session pooler address with the right password. (Problem type: {type(problem).__name__})")
    st.stop()

# ----- Each role gets its own list of pages. A page that is not in the list cannot be opened. -----
lead_file = st.Page("app_pages/lead_file.py", title="Lead file", icon=":material/person:",
                    help="One lead's journey, brief, score and chat, and the result of their call.")
PAGES = {
    None: [st.Page("app_pages/sign_in.py", title="Sign in")],
    "lead": [st.Page("app_pages/lead_simulation.py", title="Chat")],
    "closer": [
        st.Page("app_pages/closer_appointments.py", title="Appointments", icon=":material/event:", default=True,
                help="Upcoming calls by day, each person's brief, score and chat, and past calls."),
        lead_file,
    ],
    "owner": [
        st.Page("app_pages/owner_overview.py", title="Overview", icon=":material/insights:", default=True,
                help="The whole funnel at a glance: headline numbers, where leads are lost, and what needs attention."),
        st.Page("app_pages/owner_leads.py", title="All leads", icon=":material/group:",
                help="Every lead in one table, with a CSV export. Open any of them to read the chat."),
        lead_file,
        st.Page("app_pages/offer.py", title="Offer", icon=":material/sell:",
                help="The offer details the AI is allowed to answer from. Edit and save them here."),
        st.Page("app_pages/settings.py", title="Settings", icon=":material/settings:",
                help="The qualify threshold, the lead simulation link, the AI connection and sample data."),
    ],
}

# The lead and the sign-in screen get no menu at all; the closer and the owner get a sidebar.
has_menu = role in ("closer", "owner")
page = st.navigation(PAGES[role], position="sidebar" if has_menu else "hidden")

ui.brand()  # the parts of the Sunsettr look that the theme file (.streamlit/config.toml) cannot express

if has_menu:
    offer = storage.load_offer()
    with st.sidebar:
        ui.wordmark()
        ui.eyebrow(f"{auth.signed_in_as()} · {offer.business_name}")
        st.button("Sign out", key="sign_out", icon=":material/logout:", on_click=auth.sign_out)
    st.title(page.title)

page.run()
