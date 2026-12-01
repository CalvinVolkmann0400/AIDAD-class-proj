"""Owner: every lead in one table (the journey written as words), a CSV export, and a way into each lead's file."""

import streamlit as st

import export
import metrics
import ui

leads = [lead for lead in ui.load_data()[0] if metrics.has_started(lead)]
leads.sort(key=lambda lead: lead.created_at, reverse=True)

with st.container(horizontal=True, vertical_alignment="center"):
    only = st.segmented_control("Show", ["All", "Qualified", "Not qualified", "Left mid-chat"], default="All",
                                key="leads_filter", label_visibility="collapsed")
    ui.sample_note(leads)
if only == "Qualified":
    leads = [lead for lead in leads if lead.qualified]
elif only == "Not qualified":
    leads = [lead for lead in leads if lead.chat_done and lead.qualified is False]
elif only == "Left mid-chat":
    leads = [lead for lead in leads if not lead.chat_done]

if not leads:
    ui.empty_state("No leads to show", "Leads appear here once they send their first message in the chat.")
    st.stop()

st.download_button("Export to CSV", export.leads_as_csv(leads), key="export_csv", file_name="sunsettr-leads.csv",
                   icon=":material/download:", help="Every lead shown here, with scores and call results.")
st.caption("Pick a row, then open that lead's file.")
QUALIFIED = {True: "Qualified", False: "Not qualified", None: "–"}
table = st.dataframe(
    [{"Lead": lead.name,
      "Opened the chat": lead.created_at[:10],
      "Journey": ui.journey_label(metrics.journey_stage(lead)),
      "Score": ui.score_label(lead),
      "Qualified": QUALIFIED[lead.qualified],
      "Call": ui.nice_time(lead.call_time) if lead.call_time else "–",
      "Result": ui.OUTCOME_LABELS[lead.outcome] if lead.call_time else "–",
      "Sample": "yes" if lead.is_sample else "no"} for lead in leads],
    hide_index=True, on_select="rerun", selection_mode="single-row", key="leads_table",
    alt="All leads with how far each got, score, qualified, call time and call result",
)
if table.selection.rows:
    chosen = leads[table.selection.rows[0]]
    with st.container(horizontal=True):
        if st.button(f"Open {chosen.name}'s file", key="leads_open", type="primary", icon=":material/person:"):
            ui.open_lead(chosen.id, "Brief" if chosen.chat_done else "Chat log")
        if st.button("Read the chat", key="leads_chat", icon=":material/chat:"):
            ui.open_lead(chosen.id, "Chat log")
