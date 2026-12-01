"""Owner: the whole sales funnel, level by level, so the biggest leak is easy to see."""

from datetime import date

import streamlit as st

import metrics
import ui

leads, click_dates = ui.load_data()
stages = metrics.funnel(leads, len(click_dates))
leak = metrics.biggest_leak(stages)
clicks, closed = stages[0].count, stages[-1].count
ui.sample_note(leads)

# ----- The headline numbers -----
with st.container(border=True):
    cells = st.columns(5)
    cells[0].metric("Link clicks", clicks)
    cells[1].metric("Calls booked", stages[3].count)
    cells[2].metric("Show rate", ui.percent(metrics.show_rate(leads)))
    cells[3].metric("Close rate", ui.percent(metrics.close_rate(leads)))
    cells[4].metric("Clicks that became sales", ui.percent(closed / clicks if clicks else None))

# ----- One row per level of the funnel -----
st.subheader("The funnel, level by level")
if leak:
    st.warning(f"**{leak.name}** is the biggest leak: only {ui.percent(leak.rate)} made it "
               f"({leak.count} of {leak.out_of} {leak.out_of_what}).", title="Biggest leak", icon=":material/water_drop:")
for number, stage in enumerate(stages, start=1):
    with st.container(border=True):
        name, middle, rate = st.columns([3, 5, 4], vertical_alignment="center")
        name.markdown(f"**{number}. {stage.name}**")
        name.markdown(f"### {stage.count}")
        with middle:
            ui.bar(stage.count / clicks if clicks else 0.0)  # bar length = share of all link clicks
        if number == 1:
            rate.caption("Everyone who opened the lead chat link.")
        else:
            lost = stage.out_of - stage.count
            rate.markdown(f"**{ui.percent(stage.rate)}** made it · {stage.count} of {stage.out_of} "
                          f"{stage.out_of_what} · {lost} lost")
            if stage.note:
                rate.caption(stage.note)
            if stage is leak:
                rate.badge("Biggest leak", icon=":material/water_drop:", color="red")

# ----- The same funnel, week by week -----
st.subheader("Week by week")
st.caption("Each week follows the people who opened the link that week, so a leak that is getting worse shows up here.")
weeks = metrics.weekly(leads, click_dates, date.today())
# Compare the last two complete weeks (the current week is still filling up).
last_week, week_before = weeks[-2], weeks[-3]
if last_week["clicks"] and week_before["clicks"]:
    now, before = last_week["started"] / last_week["clicks"], week_before["started"] / week_before["clicks"]
    direction = "up from" if now > before else "down from" if now < before else "the same as"
    st.write(f"Last week **{ui.percent(now)}** of visitors started the chat, {direction} {ui.percent(before)} the week before.")
st.bar_chart(
    [{"Week starting": str(week["week"]), "Clicked the link": week["clicks"], "Started the chat": week["started"],
      "Booked a call": week["booked"]} for week in weeks],
    x="Week starting", y=["Clicked the link", "Started the chat", "Booked a call"], stack=False, height=320,
    alt="Bar chart of link clicks, chats started and calls booked for each of the last four weeks",
)
st.dataframe(
    [{"Week starting": week["week"].strftime("%d %b"), "Clicked": week["clicks"], "Started": week["started"],
      "Finished": week["finished"], "Booked": week["booked"], "Showed": week["showed"], "Closed": week["closed"],
      "Started, % of clicks": ui.percent(week["started"] / week["clicks"] if week["clicks"] else None)}
     for week in weeks],
    hide_index=True, alt="The funnel counts for each of the last four weeks",
)

# ----- Does the AI's score predict anything? -----
st.subheader("Results by score band")
st.caption("If the score is useful, higher bands should show up and close more often. "
           "With this few calls it is an illustration, not proof.")
st.dataframe(
    [{"Score band": row["band"], "Leads": row["leads"], "Calls with a result": row["calls_held"],
      "Show rate": ui.percent(row["show_rate"]), "Close rate": ui.percent(row["close_rate"])}
     for row in metrics.rates_by_band(leads)],
    hide_index=True, alt="Show rate and close rate for each score band",
)
