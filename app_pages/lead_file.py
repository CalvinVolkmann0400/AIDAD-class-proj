"""Closer and owner: everything about one lead: the journey, whether they qualified, the brief,
the score, the chat, and the result of the call.

The closer sees only leads with a booked call; the owner sees every lead who started the chat.
"""

import streamlit as st

import metrics
import storage
import ui
from app_pages import lead_details

offer = storage.load_offer()
leads = [lead for lead in ui.load_data()[0] if metrics.has_started(lead)]
if st.session_state.get("role") == "closer":
    leads = [lead for lead in leads if lead.call_time]
leads.sort(key=lambda lead: lead.created_at, reverse=True)
if not leads:
    ui.empty_state("No leads yet", "A lead appears here once they send their first message in the chat.")
    st.stop()

# ----- Choose the lead (the other pages jump here with one already chosen) -----
ids = [lead.id for lead in leads]
if st.session_state.get("selected_lead") not in ids:
    st.session_state.selected_lead = ids[0]
names = {lead.id: f"{lead.name} · {ui.journey_label(metrics.journey_stage(lead))} · {ui.score_label(lead)}"
         for lead in leads}
lead_id = st.selectbox("Lead", ids, format_func=names.get, key="selected_lead")
lead = next(lead for lead in leads if lead.id == lead_id)

lead_details.header(lead)
lead_details.record_result(lead)
lead_details.generate_if_missing(lead, offer)

# ----- Brief, score or chat -----
if st.session_state.get("lead_view") not in ("Brief", "Score", "Chat log"):
    st.session_state.lead_view = "Brief"
view = st.segmented_control("Show", ["Brief", "Score", "Chat log"], key="lead_view", label_visibility="collapsed")
lead_details.show(lead, offer, "Chat" if view == "Chat log" else view or "Brief")
