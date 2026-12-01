"""Tests for the dashboard numbers."""

from datetime import date, datetime

import metrics
from models import DIMENSIONS, JOURNEY, Brief, DimensionScore, Lead, Message, Offer, ScoreResult

TODAY = date(2026, 11, 17)
CHAT = [Message(role="ai", text="Hi"), Message(role="lead", text="Hello")]
BRIEF = Brief(summary_lines=["a", "b", "c"], key_quotes=["Hello"], unknowns=["x"], opening_line="Hi")


def score(points: int, enough: bool = True) -> ScoreResult:
    return ScoreResult(enough_information=enough,
                       dimensions=[DimensionScore(name=n, score=points, reason="r", quote="") for n in DIMENSIONS])


def lead(name: str, call_time: str = "", outcome: str = "pending", done: bool = True, points: int | None = 4,
         qualified: bool | None = True, created_at: str = "2026-11-10 09:00") -> Lead:
    """A test lead. A finished, scored lead passed the gate unless qualified says otherwise."""
    scored = done and points is not None
    return Lead(token=name, name=name, created_at=created_at, source="test", call_time=call_time,
                messages=CHAT, chat_done=done, outcome=outcome, qualified=qualified if scored else None,
                score=score(points) if points is not None else None, brief=BRIEF if points is not None else None)


LEADS = [
    lead("closed-strong", "2026-11-14 10:00", "closed", points=5),
    lead("not-closed", "2026-11-15 10:00", "not_closed", points=3),
    lead("no-show-low", "2026-11-16 10:00", "no_show", points=1),
    lead("today", "2026-11-17 14:00"),
    lead("next-week", "2026-11-25 10:00"),
    lead("abandoned", done=False, points=None),
    Lead(token="never-typed", name="never-typed", created_at="2026-11-10 09:00", source="test", call_time="",
         messages=CHAT[:1]),
]


def test_funnel_counts_each_level():
    stages = metrics.funnel(LEADS, clicks=20)
    assert [stage.name for stage in stages] == ["Clicked the link"] + JOURNEY[1:]
    assert [stage.count for stage in stages] == [20, 6, 5, 5, 5, 2, 1]
    assert [stage.out_of for stage in stages] == [20, 20, 6, 5, 5, 3, 2]  # showed is out of the 3 calls with a result
    assert stages[1].rate == 0.3


def test_funnel_qualified_level_leaves_out_leads_who_did_not_pass_the_gate():
    turned_away = lead("turned-away", qualified=False)
    old_record = lead("old-record", "2026-11-20 10:00", qualified=False)  # booked before the gate existed
    stages = metrics.funnel(LEADS + [turned_away, old_record], clicks=20)
    assert [stage.count for stage in stages][2:5] == [7, 5, 5]  # finished, qualified, booked


def test_funnel_never_shows_fewer_clicks_than_chats():
    assert metrics.funnel(LEADS, clicks=0)[0].count == 6


def test_biggest_leak_is_the_level_with_the_lowest_rate():
    assert metrics.biggest_leak(metrics.funnel(LEADS, clicks=20)).name == "Chatted"
    assert metrics.biggest_leak(metrics.funnel([], clicks=0)) is None


def test_show_rate_and_close_rate():
    assert metrics.show_rate(LEADS) == 2 / 3
    assert metrics.close_rate(LEADS) == 1 / 2
    assert metrics.show_rate([]) is None and metrics.close_rate([]) is None


def test_rates_by_band():
    rows = {row["band"]: row for row in metrics.rates_by_band(LEADS)}
    assert rows["Strong lead (80+)"]["leads"] == 3  # closed-strong, today, next-week
    assert rows["Strong lead (80+)"]["calls_held"] == 1 and rows["Strong lead (80+)"]["close_rate"] == 1
    assert rows["Low priority (under 40)"]["show_rate"] == 0
    assert rows["Not enough information"]["leads"] == 0


def test_upcoming_and_past_calls():
    assert [l.name for l in metrics.upcoming_calls(LEADS, TODAY)] == ["today", "next-week"]
    assert [l.name for l in metrics.past_calls(LEADS, TODAY)] == ["no-show-low", "not-closed", "closed-strong"]


def test_funnel_leaves_out_leads_without_a_call_or_without_the_gate():
    not_booked = lead("not-booked")  # finished the chat, never picked a time
    unscored = lead("unscored", "2026-11-19 10:00", points=None)  # never passed the gate
    assert metrics.funnel(LEADS + [not_booked, unscored], clicks=30)[4].count == 5


def test_weekly_groups_leads_and_clicks_by_the_week_they_arrived():
    this_week = lead("this-week", "2026-11-19 10:00")
    this_week.created_at = "2026-11-16 09:00"  # Monday of the week of TODAY (Tuesday 17 November)
    last_week = lead("last-week", "2026-11-12 10:00", "closed")
    last_week.created_at = "2026-11-10 09:00"
    clicks = ["2026-11-16 09:00", "2026-11-17 12:00", "2026-11-10 09:00", "2026-11-11 12:00", "2026-11-12 12:00"]
    rows = metrics.weekly([this_week, last_week], clicks, TODAY, weeks=3)
    assert [str(row["week"]) for row in rows] == ["2026-11-02", "2026-11-09", "2026-11-16"]
    assert [row["clicks"] for row in rows] == [0, 3, 2]
    assert [row["started"] for row in rows] == [0, 1, 1]
    assert rows[1]["closed"] == 1 and rows[2]["closed"] == 0
    assert [row["qualified"] for row in rows] == [0, 1, 1]


def test_closer_numbers():
    numbers = metrics.closer_numbers(LEADS, TODAY)
    assert numbers["calls_today"] == 1
    assert numbers["calls_next_7_days"] == 1
    assert numbers["average_upcoming_score"] == 80


# ---------- Periods, headline numbers, the journey track and the owner's to-do list ----------

OFFER = Offer(business_name="Maya Coaching", closer_name="Jordan", offer_name="Test Program",
              included=["Weekly call"], price="$3,000", length="90 days", price_amount=3000)
# TODAY is Tuesday 17 November. "This week" is 11-17 November; the period before it is 4-10 November.
THIS_WEEK = [
    lead("won", "2026-11-14 10:00", "closed", created_at="2026-11-12 09:00"),
    lead("turned-away", qualified=False, created_at="2026-11-13 09:00"),
    lead("walked-off", done=False, points=None, created_at="2026-11-16 09:00"),
]
WEEK_BEFORE = [
    lead("lost", "2026-11-09 10:00", "not_closed", created_at="2026-11-05 09:00"),
    lead("booked-earlier", "2026-11-10 14:00", "no_show", created_at="2026-11-04 09:00"),
]
OLDER = [lead("ancient", "2026-10-01 10:00", "closed", created_at="2026-09-28 09:00")]
ALL = THIS_WEEK + WEEK_BEFORE + OLDER


def test_periods_and_the_previous_window():
    assert metrics.PERIODS == {"This week": 7, "Last 4 weeks": 28, "All time": None}
    assert [l.name for l in metrics.in_period(ALL, TODAY, "This week")] == ["won", "turned-away", "walked-off"]
    assert [l.name for l in metrics.in_previous_period(ALL, TODAY, "This week")] == ["lost", "booked-earlier"]
    assert len(metrics.in_period(ALL, TODAY, "Last 4 weeks")) == 5
    assert len(metrics.in_period(ALL, TODAY, "All time")) == 6
    assert metrics.in_previous_period(ALL, TODAY, "All time") is None


def test_kpis_for_a_period_with_change_and_history():
    tiles = {kpi.label: kpi for kpi in metrics.kpis(ALL, TODAY, "This week", OFFER)}
    assert list(tiles) == ["Chat finish rate", "Qualified rate", "Show rate", "Close rate", "Revenue closed"]
    finish = tiles["Chat finish rate"]
    assert finish.kind == "rate" and finish.value == 2 / 3 and finish.previous == 1
    assert round(finish.change, 6) == round(-1 / 3, 6)
    assert tiles["Qualified rate"].value == 1 / 2 and tiles["Qualified rate"].previous == 1
    assert tiles["Show rate"].value == 1 and tiles["Show rate"].previous == 1 / 2
    assert tiles["Close rate"].value == 1 and tiles["Close rate"].previous == 0
    revenue = tiles["Revenue closed"]
    assert revenue.kind == "money" and revenue.value == 3000 and revenue.previous == 0
    assert all(len(kpi.history) == metrics.HISTORY_WEEKS for kpi in tiles.values())
    # the week of 26 October has no leads: a gap in the sparkline, not a false zero
    assert revenue.history[0] is None and tiles["Close rate"].history[0] is None
    all_time = metrics.kpis(ALL, TODAY, "All time", OFFER)
    assert all(kpi.previous is None and kpi.change is None for kpi in all_time)
    assert all_time[4].value == 6000


def test_hero_counts_qualified_calls_booked():
    hero = metrics.hero(ALL, TODAY, "This week")
    assert hero.kind == "count" and hero.value == 1 and hero.previous == 2
    assert hero.history == [0.0, 2.0, 1.0, 0.0]  # calendar weeks starting 26 Oct, 2 Nov, 9 Nov, 16 Nov
    assert metrics.hero(ALL, TODAY, "All time").value == 4


def test_journey_stage_counts_the_stages_reached_in_order():
    never_typed = Lead(token="n", name="n", created_at="2026-11-10 09:00", source="test", call_time="",
                       messages=CHAT[:1])
    assert metrics.journey_stage(never_typed) == 1
    assert metrics.journey_stage(lead("walked-off", done=False, points=None)) == 2
    assert metrics.journey_stage(lead("turned-away", qualified=False)) == 3
    assert metrics.journey_stage(lead("old-record", "2026-11-20 10:00", qualified=False)) == 3
    assert metrics.journey_stage(lead("qualified")) == 4
    assert metrics.journey_stage(lead("booked", "2026-11-20 10:00")) == 5
    assert metrics.journey_stage(lead("no-show", "2026-11-12 10:00", "no_show")) == 5
    assert metrics.journey_stage(lead("lost", "2026-11-12 10:00", "not_closed")) == 6
    assert metrics.journey_stage(lead("won", "2026-11-12 10:00", "closed")) == len(JOURNEY)


def test_clicks_in_period_uses_the_same_days_as_leads():
    clicks = ["2026-11-17 08:00", "2026-11-11 12:00", "2026-11-10 12:00", "2026-10-01 12:00"]
    assert metrics.clicks_in_period(clicks, TODAY, "This week") == clicks[:2]
    assert len(metrics.clicks_in_period(clicks, TODAY, "Last 4 weeks")) == 3
    assert metrics.clicks_in_period(clicks, TODAY, "All time") == clicks


def test_owner_attention():
    now = datetime(2026, 11, 17, 12, 0)
    leads = [
        lead("left-yesterday", done=False, points=None, created_at="2026-11-16 18:00"),
        lead("left-long-ago", done=False, points=None, created_at="2026-11-10 09:00"),
        lead("still-typing", done=False, points=None, created_at="2026-11-17 11:50"),
        lead("no-result", "2026-11-16 10:00"),
        lead("later-today", "2026-11-17 15:30"),
        lead("no-brief", qualified=False),
    ]
    leads[-1].brief = None
    opened_only = lead("opened-only", done=False, points=None, created_at="2026-11-16 18:00")
    opened_only.messages = CHAT[:1]  # opened the chat but never typed: not "Chatted", so not listed
    leads.append(opened_only)
    reasons = {l.name: reason for l, reason in metrics.owner_attention(leads, now)}
    assert set(reasons) == {"left-yesterday", "no-result", "no-brief"}
    assert "before finishing" in reasons["left-yesterday"] and "no result" in reasons["no-result"]
