"""Owner: the lead chat link, the AI connection, sign-in, and sample data."""

from datetime import date
from urllib.parse import urlparse

import streamlit as st

import auth
import llm
import storage

# ----- The link that is sent to leads -----
st.subheader("Lead chat link")
st.write("Send this link to a lead before their call. They see only the chat. Each visit is counted once "
         "at the top of the funnel.")
address = urlparse(st.context.url or "http://localhost:8501")  # where this app is running right now
link = f"{address.scheme}://{address.netloc}/?lead=new"
st.code(link, language=None)
st.link_button("Open the lead chat in a new tab", link, icon=":material/open_in_new:")

# ----- The AI -----
st.subheader("AI connection")
if llm.has_api_key():
    st.badge("Connected", icon=":material/bolt:", color="green")
    st.write(f"Model `{llm.MODEL}`, with `{llm.FALLBACK_MODEL}` as backup. "
             f"Each request gets {llm.TIMEOUT_SECONDS} seconds and up to {llm.MAX_ATTEMPTS} tries.")
    if st.button("Test the AI connection", key="test_ai", icon=":material/wifi:"):
        with st.spinner("Contacting the AI…"):
            result = llm.test_connection()
        (st.success if result == "success" else st.error)(f"Connection test: {result}")
else:
    st.badge("Not connected", icon=":material/science:", color="orange")
    st.write("No API key was found, so new chats use fixed scripted answers. "
             "Add `GEMINI_API_KEY` to the `.env` file (or the host's secrets) and restart the app.")

# ----- Sign-in -----
st.subheader("Sign-in")
if auth.is_configured():
    st.badge("On: Google sign-in", icon=":material/lock:", color="green")
    roles = auth.secret("roles", {})
    st.write(f"Owners: {', '.join(roles.get('owner_emails', [])) or 'none listed'}. "
             f"Closers: {', '.join(roles.get('closer_emails', [])) or 'none listed'}. "
             "Leads never need an account.")
else:
    st.badge("Off: local mode", icon=":material/lock_open:", color="orange")
    st.write("Anyone who can reach this app can open every workspace. "
             "To require Google sign-in for closers and owners, follow `docs/hosting-and-sign-in.md`.")

# ----- Sample data -----
st.subheader("Sample data")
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
