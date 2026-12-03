"""Owner: the qualify threshold, the lead simulation link, the AI connection, sign-in and sample data."""

from datetime import date
from urllib.parse import urlparse

import streamlit as st

import auth
import booking
import llm
import storage

# ----- Who gets offered a call -----
st.subheader("Qualify threshold", anchor=False)
st.write("When a chat ends, the code adds up the lead's score (0 to 100). Leads at or above this number are "
         "offered a call; the rest get a polite \"not the right fit right now\" ending. "
         "Every lead still gets a brief.")
current = storage.qualify_threshold()
threshold = st.slider("Score needed to book a call", 0, 100, current, step=5, key="qualify_threshold")
if threshold != current:
    storage.set_setting("qualify_threshold", str(threshold))
    st.toast(f"Saved. New leads need {threshold} or more to book a call.")
st.caption("Changes apply to chats that end from now on. Leads already scored keep their result.")

# ----- The link that opens the lead simulation -----
st.subheader("Lead simulation link", anchor=False)
st.write("The link a lead opens from the social post. It needs no sign-in, and each visit that taps the "
         "link is counted once at the top of the funnel.")
address = urlparse(st.context.url or "http://localhost:8501")  # where this app is running right now
link = f"{address.scheme}://{address.netloc}/?lead=new"
st.code(link, language=None)
st.link_button("Open the lead simulation in a new tab", link, icon=":material/open_in_new:")

# ----- Booking -----
st.subheader("Calendar and email", anchor=False)
provider = booking.get_provider()
st.write(f"Booking: **{provider.name}**. Calls are offered at {', '.join(storage.CALL_SLOTS)} on weekdays "
         f"({storage.CALL_TIMEZONE}). Until the Google Calendar and Gmail connection is set up, bookings are "
         "saved here and the confirmation email is simulated.")

# ----- The AI -----
st.subheader("AI connection", anchor=False)
if llm.has_api_key():
    st.badge("Connected", icon=":material/bolt:", color="green")
    st.write(f"Model `{llm.MODEL}`, with `{llm.FALLBACK_MODEL}` as backup. "
             f"Each request gets {llm.TIMEOUT_SECONDS} seconds and up to {llm.MAX_ATTEMPTS} tries.")
    if st.button("Test the AI connection", key="test_ai", icon=":material/wifi:"):
        with st.spinner("Contacting the AI…"):
            result = llm.test_connection()
        (st.success if result == "success" else st.error)(f"Connection test: {result}")
else:
    st.badge("Practice mode", icon=":material/science:", color="orange")
    st.write("No API key was found, so new chats use fixed scripted answers. "
             "Add `GEMINI_API_KEY` to the `.env` file (or the host's secrets) and restart the app.")

# ----- Where the data is kept -----
st.subheader("Database", anchor=False)
if storage.uses_supabase():
    st.badge("Supabase", icon=":material/database:", color="green")
    st.write("Leads, link clicks, settings and the offer are saved in Supabase and kept when the app restarts. "
             f"Saved right now: {len(storage.list_leads())} leads and {storage.count_clicks()} link clicks.")
else:
    st.badge("Local file", icon=":material/draft:", color="orange")
    st.write("Leads, link clicks and settings are saved in a file next to the app (`sunsettr.db`). "
             "On a hosted copy that file is cleared when the app restarts. To keep data permanently, "
             "add `DATABASE_URL` to the host's secrets: see `docs/hosting-and-sign-in.md`.")

# ----- Sign-in -----
st.subheader("Sign-in", anchor=False)
if auth.is_configured():
    st.badge("Google sign-in", icon=":material/lock:", color="green")
    roles = auth.secret("roles", {})
    st.write(f"Owners: {', '.join(roles.get('owner_emails', [])) or 'none listed'}. "
             f"Closers: {', '.join(roles.get('closer_emails', [])) or 'none listed'}. Leads never need an account.")
else:
    st.badge("Demo accounts", icon=":material/lock_open:", color="orange")
    st.write("The sign-in screen offers an owner and a closer demo account. To require Google sign-in "
             "instead, follow `docs/hosting-and-sign-in.md`.")

# ----- Sample data -----
st.subheader("Sample data", anchor=False)
everyone = storage.list_leads()
samples = sum(lead.is_sample for lead in everyone)
st.write(f"This workspace holds **{len(everyone) - samples} real leads** and **{samples} sample leads**.")
showing = storage.get_setting("show_samples", "yes") == "yes"
chosen = st.toggle("Show sample data on the dashboards", value=showing, key="show_samples",
                   help="Sample leads make the dashboards useful before real leads arrive. "
                        "Turn this off to see real leads only.")
if chosen != showing:
    storage.set_setting("show_samples", "yes" if chosen else "no")
    st.rerun()
with st.form("reset_form", border=False):
    sure = st.checkbox("I understand this deletes every lead and link click, including real ones")
    if st.form_submit_button("Reset the workspace to sample data", icon=":material/restart_alt:") and sure:
        storage.reset_to_sample_data(date.today())
        st.toast("Reset done. The workspace now holds only the sample data.")
        st.rerun()
