"""Closer: one Appointments page. Calls by day on the left; the chosen person's brief, score and chat
on the right, with "record result" once the call has happened. "Past calls" sits beside "Upcoming".

Only leads with a booked call appear here.
"""

from datetime import date

import streamlit as st

import metrics
import storage
import ui
from app_pages import lead_details

offer = storage.load_offer()
leads, _ = ui.load_data()
today = date.today()
numbers = metrics.closer_numbers(leads, today)

with st.container(horizontal=True, vertical_alignment="center"):
    today_count = numbers["calls_today"]
    st.caption(f"{today_count} call{'s' if today_count != 1 else ''} today · "
               f"{numbers['calls_next_7_days']} in the next 7 days · times in {storage.CALL_TIMEZONE}",
               width="stretch")
    ui.sample_note(leads)

left, right = st.columns([1, 2], gap="large")

# ----- Left: the list of calls, grouped by day -----
with left.container(key="appointments_list"):
    which = st.segmented_control("Calls", ["Upcoming", "Past calls"], default="Upcoming", key="appointments_tab",
                                 label_visibility="collapsed")
    shown = metrics.past_calls(leads, today) if which == "Past calls" else metrics.upcoming_calls(leads, today)
    if st.session_state.get("selected_lead") not in [lead.id for lead in shown]:
        st.session_state.selected_lead = shown[0].id if shown else None
    if not shown:
        if which == "Past calls":
            ui.empty_state("No past calls yet", "Calls move here once their day has passed or a result is recorded.")
        else:
            ui.empty_state("No upcoming calls", "A call appears here as soon as a qualified lead books a time.")
    for day in sorted({metrics.call_day(lead) for lead in shown}, reverse=which == "Past calls"):
        on_day = [lead for lead in shown if metrics.call_day(lead) == day]
        label = "Today" if day == today else day.strftime("%a %d %b")
        ui.eyebrow(f"{label} · {len(on_day)} call{'s' if len(on_day) != 1 else ''}")
        for lead in on_day:
            detail = f"{lead.call_time[11:]} · {ui.score_label(lead)}"
            if lead.outcome != "pending":
                detail += f" · {ui.OUTCOME_LABELS[lead.outcome]}"
            if ui.lead_row(lead.name, detail, metrics.journey_stage(lead), key=f"appt_{lead.id}",
                           selected=lead.id == st.session_state.selected_lead):
                st.session_state.selected_lead = lead.id
                st.rerun()

# ----- Right: the chosen person -----
with right.container(key="appointment_detail"):
    lead = next((lead for lead in shown if lead.id == st.session_state.selected_lead), None)
    if lead is None:
        ui.empty_state("Pick a call on the left", "Their brief, score and chat appear here.")
    else:
        lead_details.header(lead)
        lead_details.record_result(lead)
        lead_details.generate_if_missing(lead, offer)
        brief, score, chat = st.tabs(["Brief", "Score", "Chat"])
        with brief:
            lead_details.show(lead, offer, "Brief")
        with score:
            lead_details.show(lead, offer, "Score")
        with chat:
            lead_details.show(lead, offer, "Chat")
