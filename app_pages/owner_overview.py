"""Owner: the bird's-eye view, top to bottom (docs/overhaul/plan.md, "Owner overview, refined"):
filters, the hero number, the KPI row, the funnel beside Needs attention, week by week,
whether the score predicts sales, and recent leads beside the closer's next calls.
"""

from datetime import date, datetime, timedelta

import streamlit as st

import metrics
import storage
import ui

offer = storage.load_offer()
today = date.today()

# ----- 1. Filters: one row above everything they scope -----
with st.container(key="overview_filters", horizontal=True, vertical_alignment="bottom"):
    period = st.segmented_control("Period", list(metrics.PERIODS), default="Last 4 weeks", key="period",
                                  required=True)
    showing = storage.get_setting("show_samples", "yes") == "yes"
    samples = st.toggle("Sample data", value=showing, key="overview_samples",
                        help="The built-in sample leads fill the dashboards before real leads arrive.")
    if samples != showing:
        storage.set_setting("show_samples", "yes" if samples else "no")
        st.rerun()
    leads, click_dates = ui.load_data()
    ui.sample_note(leads)

period = period or "Last 4 weeks"
in_period = metrics.in_period(leads, today, period)
days = metrics.PERIODS[period]
first_day = today - timedelta(days=days - 1) if days else None
clicks_in_period = [when for when in click_dates if first_day is None or first_day <= date.fromisoformat(when[:10]) <= today]

# ----- 2. The hero number: qualified calls booked -----
with st.container(key="overview_hero"):
    ui.stat_tile(metrics.hero(leads, today, period), hero=True)

# ----- 3. The KPI row -----
ui.kpi_row(metrics.kpis(leads, click_dates, today, period, offer))

# ----- 4. The funnel, with Needs attention beside it -----
funnel_side, attention_side = st.columns([2, 1], gap="large")
with funnel_side.container(key="overview_funnel"):
    ui.funnel_chart(metrics.funnel(in_period, len(clicks_in_period)), key="funnel")
with attention_side.container(key="overview_attention"):
    st.markdown("**Needs attention**")
    attention = metrics.owner_attention(leads, datetime.now())
    if not attention:
        ui.status_badge("good", "Nothing needs attention")
    for number, (lead, reason) in enumerate(attention[:6]):
        if ui.lead_row(lead.name, reason, metrics.journey_stage(lead), key=f"attention_{number}_{lead.id}"):
            ui.open_lead(lead.id, "Brief" if lead.chat_done else "Chat log")
    if len(attention) > 6:
        st.caption(f"And {len(attention) - 6} more in All leads.")

# ----- 5. Week by week -----
with st.container(key="overview_weekly"):
    ui.weekly_charts(metrics.weekly(leads, click_dates, today), key="weekly")

# ----- 6. Does the score predict sales? -----
with st.container(key="overview_bands"):
    ui.score_band_chart(metrics.rates_by_band(in_period), key="bands")

# ----- 7. Recent leads and the closer's next calls -----
recent_side, calls_side = st.columns(2, gap="large")
with recent_side.container(key="overview_recent"):
    st.subheader("Recent leads", anchor=False)
    recent = sorted((lead for lead in leads if metrics.has_started(lead)), key=lambda lead: lead.created_at,
                    reverse=True)[:6]
    if not recent:
        ui.empty_state("No leads yet", "Leads appear here as soon as someone starts the chat.")
    for lead in recent:
        opened = datetime.strptime(lead.created_at, "%Y-%m-%d %H:%M").strftime("%a %d %b")
        if ui.lead_row(lead.name, f"Opened {opened} · {ui.score_label(lead)}",
                       metrics.journey_stage(lead), key=f"recent_{lead.id}"):
            ui.open_lead(lead.id, "Brief" if lead.chat_done else "Chat log")
with calls_side.container(key="overview_next_calls"):
    st.subheader(f"{offer.closer_name}'s next calls", anchor=False)
    upcoming = metrics.upcoming_calls(leads, today)[:6]
    if not upcoming:
        ui.empty_state("No calls booked", "New bookings show up here as soon as a lead confirms a time.")
    for lead in upcoming:
        if ui.lead_row(lead.name, f"{ui.nice_time(lead.call_time)} · {ui.score_label(lead)}",
                       metrics.journey_stage(lead), key=f"next_{lead.id}"):
            ui.open_lead(lead.id, "Brief")
