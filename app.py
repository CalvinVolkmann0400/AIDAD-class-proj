"""The entry point of the app. Start it with:  uv run streamlit run app.py

This file decides WHO is using the app and shows only that person's pages:
  lead    only the chat (reached through the lead chat link, ...?lead=new)
  closer  dashboard, call calendar, lead files
  owner   funnel, all leads and chat logs, offer file, settings
The pages themselves live in the app_pages/ folder, one small file each.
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

# st.session_state is Streamlit's memory between clicks. Set it up once per browser tab.
# A link ending in ?lead=new (or ?lead=<a lead's code>) opens the lead's chat directly.
if "role" not in st.session_state:
    ui.set_role(None)
    st.session_state.from_link = bool(st.query_params.get("lead"))
    if st.session_state.from_link:
        ui.set_role("lead")
        st.session_state.lead_token = st.query_params["lead"]
    elif not auth.is_configured() and st.query_params.get("role") in ("closer", "owner"):
        ui.set_role(st.query_params["role"])  # a shortcut that only works while sign-in is off

# With sign-in set up, the closer and the owner get the workspace their account belongs to.
sign_in_on = auth.is_configured()
account_role = auth.account_role() if sign_in_on else None
if sign_in_on and not st.session_state.from_link:
    if account_role is None:
        st.session_state.role = None  # not signed in, or no access: the start page handles both
    elif st.session_state.role is None or account_role == "closer":
        st.session_state.role = account_role  # owners may also preview the other views
role = st.session_state.role

# Who may use the "View as" control: everyone in local mode, otherwise only a signed-in owner.
st.session_state.can_switch = (not sign_in_on) or (account_role == "owner" and not st.session_state.from_link)

# The lead gets a narrow, centred chat; everyone else gets the full width for dashboards.
st.set_page_config(page_title="Sunsettr", page_icon=":material/wb_twilight:",
                   layout="centered" if role == "lead" else "wide")

# Make sure the sample leads are loaded, with dates placed around today.
storage.ensure_sample_data(date.today())

# Each role gets its own list of pages. A page that is not in the list cannot be opened.
lead_file = st.Page("app_pages/lead_file.py", title="Lead file", icon=":material/person:",
                    help="One lead's brief, score and full chat log, and the result of their call.")
PAGES = {
    None: [st.Page("app_pages/start.py", title="Start")],
    "lead": [st.Page("app_pages/lead_chat.py", title="Chat")],
    "closer": [
        st.Page("app_pages/closer_dashboard.py", title="Dashboard", icon=":material/dashboard:", default=True,
                help="The closer's numbers, upcoming calls with links to each brief, and leads needing attention."),
        st.Page("app_pages/closer_calendar.py", title="Call calendar", icon=":material/calendar_month:",
                help="Every upcoming call by day, the call history, and where call results are recorded."),
        lead_file,
    ],
    "owner": [
        st.Page("app_pages/owner_funnel.py", title="Funnel", icon=":material/filter_alt:", default=True,
                help="Each level of the sales funnel from link clicks to closed deals, with the biggest leak marked."),
        st.Page("app_pages/owner_leads.py", title="Leads and chat logs", icon=":material/group:",
                help="Every lead in one table. Open any of them to read the chat, score and brief."),
        lead_file,
        st.Page("app_pages/offer.py", title="Offer file", icon=":material/sell:",
                help="The offer details the AI is allowed to answer from. Edit and save them here."),
        st.Page("app_pages/settings.py", title="Settings", icon=":material/settings:",
                help="The lead chat link, the AI connection, sign-in and sample data."),
    ],
}

# The lead and the start screen get no menu at all; the closer and the owner get a sidebar.
has_menu = role in ("closer", "owner")
page = st.navigation(PAGES[role], position="sidebar" if has_menu else "hidden")

ui.brand()  # the parts of the Sunsettr look that the theme file (.streamlit/config.toml) cannot express

if has_menu:
    offer = storage.load_offer()
    who = f"Closer · {offer.closer_name}" if role == "closer" else f"Owner · {offer.business_name}"
    with st.sidebar:
        ui.wordmark()
        ui.view_switch(role)
        if account_role:  # signed in with Google
            st.caption(st.user.email)
            st.button("Sign out", key="sign_out", icon=":material/logout:", on_click=st.logout)
    ui.eyebrow(who)
    st.title(page.title)

page.run()
