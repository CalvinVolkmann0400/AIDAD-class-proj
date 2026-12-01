"""Not a page: the pieces of one lead's file that the closer's Appointments page and the Lead file share.

(They draw only with ui.py helpers. If ui.py grows a "lead panel" helper, these can move there.)
"""

from datetime import datetime

import streamlit as st

import export
import metrics
import storage
import ui
from models import Lead, Offer

RESULTS = ["closed", "not_closed", "no_show"]  # what the closer can record once the call has happened


def call_has_passed(lead: Lead) -> bool:
    return bool(lead.call_time) and datetime.strptime(lead.call_time, "%Y-%m-%d %H:%M") <= datetime.now()


def header(lead: Lead) -> None:
    """Name, the journey track, and the badges: qualified, call time, call result, sample."""
    st.header(lead.name, anchor=False)
    ui.journey_track(metrics.journey_stage(lead))
    with st.container(horizontal=True, gap="small"):
        ui.qualified_badge(lead.qualified)
        if lead.call_time:
            ui.status_badge("info", f"{ui.nice_time(lead.call_time)} {storage.CALL_TIMEZONE}")
            ui.outcome_badge(lead.outcome)
        if lead.is_sample:
            ui.status_badge("warning", "Sample lead")


def record_result(lead: Lead) -> None:
    """Record what happened on the call, once the call time has passed."""
    if not lead.call_time:
        return
    if not call_has_passed(lead):
        st.caption(f"You can record the result here once the call time has passed ({ui.nice_time(lead.call_time)}).")
        return
    chosen = st.segmented_control("Result of the call", RESULTS, format_func=ui.OUTCOME_LABELS.get,
                                  default=lead.outcome if lead.outcome in RESULTS else None,
                                  key=f"result_{lead.id}")
    if chosen and chosen != lead.outcome:
        lead.outcome = chosen
        storage.save_lead(lead)
        st.rerun()


def generate_if_missing(lead: Lead, offer: Offer) -> None:
    """A "Generate now" button when the AI has not written this finished lead's score or brief yet."""
    if not lead.chat_done or (lead.score is not None and lead.brief is not None):
        return
    st.warning("The score and brief have not been generated for this lead yet.", icon=":material/pending:")
    clicked = st.button("Generate now", key=f"generate_{lead.id}", type="primary", icon=":material/bolt:")
    if clicked or st.session_state.pop("retry_generate", False):
        if ui.run_ai_step("AI is thinking: scoring the chat and writing the brief…",
                          lambda: ui.generate_missing(lead, offer), "retry_generate"):
            st.rerun()


def show(lead: Lead, offer: Offer, view: str) -> None:
    """One of the three views of a lead: "Brief", "Score" or "Chat"."""
    if view == "Chat" or not lead.chat_done:
        if not lead.chat_done:
            st.info("This lead left before finishing the chat, so there is no score, brief or call.")
        ui.show_chat(lead.messages)
    elif lead.score is None or lead.brief is None:
        ui.empty_state("Nothing to show yet", "Generate the score and brief above.")
    elif view == "Score":
        ui.show_score_header(lead.score)
        st.caption("Six items, 0 to 5 each. The total is the sum out of 30, shown as a number out of 100.")
        ui.show_score_cards(lead.score)
    else:
        ui.show_brief(lead, offer)
        st.download_button("Download brief", export.brief_as_text(lead, offer), key=f"download_brief_{lead.id}",
                           file_name=f"brief-{lead.name.lower().replace(' ', '-')}.txt",
                           icon=":material/download:", help="A plain-text copy to print or paste into an email.")
