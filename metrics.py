"""The numbers on the dashboards, worked out in plain Python from the list of leads.

Nothing here talks to the AI or the screen: each function takes leads in and
gives numbers back, which makes them easy to test.
"""

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Literal

import engine
from models import JOURNEY, Lead, Offer

BANDS = ["Strong lead (80+)", "Good lead (60-79)", "Needs discovery (40-59)",
         "Low priority (under 40)", "Not enough information"]

# The period filter on the owner's overview: how many days back each choice covers (None = everything).
PERIODS = {"This week": 7, "Last 4 weeks": 28, "All time": None}
HISTORY_WEEKS = 4  # the sparkline under each number shows this many weeks
ABANDONED_WITHIN_HOURS = 48  # owner_attention lists chats left unfinished in this many recent hours
STILL_CHATTING_MINUTES = 30  # a chat opened more recently than this may still be going, so it is not flagged


@dataclass
class Stage:
    """One level of the funnel: how many got here, out of how many who could have."""

    name: str
    count: int
    out_of: int  # how many could have reached this level
    out_of_what: str = "from the level above"
    note: str = ""

    @property
    def rate(self) -> float | None:
        """The share that made it to this level, from 0 to 1 (None if nobody could)."""
        return self.count / self.out_of if self.out_of else None


def has_started(lead: Lead) -> bool:
    return any(message.role == "lead" for message in lead.messages)


def showed_up(lead: Lead) -> bool:
    return lead.outcome in ("closed", "not_closed")


def call_day(lead: Lead) -> date | None:
    return date.fromisoformat(lead.call_time[:10]) if lead.call_time else None


def funnel(leads: list[Lead], clicks: int) -> list[Stage]:
    """The seven levels, named as on the journey track: clicked, chatted, finished, qualified,
    booked, showed, closed. Each level only counts leads who also reached the level above."""
    started = [lead for lead in leads if has_started(lead)]
    finished = [lead for lead in started if lead.chat_done]
    qualified = [lead for lead in finished if lead.qualified]
    booked = [lead for lead in qualified if lead.call_time]
    held = [lead for lead in booked if lead.outcome != "pending"]  # calls with a recorded result
    showed = [lead for lead in held if showed_up(lead)]
    closed = [lead for lead in showed if lead.outcome == "closed"]
    clicks = max(clicks, len(started))  # everyone who chatted must have clicked
    waiting = len(booked) - len(held)
    return [
        Stage("Clicked the link", clicks, clicks),
        Stage(JOURNEY[1], len(started), clicks),
        Stage(JOURNEY[2], len(finished), len(started)),
        Stage(JOURNEY[3], len(qualified), len(finished)),
        Stage(JOURNEY[4], len(booked), len(qualified)),
        Stage(JOURNEY[5], len(showed), len(held), "calls that have a recorded result",
              f"{waiting} booked calls have no recorded result yet, so they are not counted here."),
        Stage(JOURNEY[6], len(closed), len(showed)),
    ]


def week_start(day: date) -> date:
    """The Monday of the week a day falls in."""
    return day - timedelta(days=day.weekday())


def weekly(leads: list[Lead], click_dates: list[str], today: date, weeks: int = 4) -> list[dict]:
    """The funnel for each of the last few weeks, oldest first.

    A lead belongs to the week they opened the chat, so a row follows one week's
    visitors all the way down, even if their call happened later.
    """
    rows = []
    for back in range(weeks - 1, -1, -1):
        monday = week_start(today) - timedelta(weeks=back)
        in_week = [lead for lead in leads if week_start(date.fromisoformat(lead.created_at[:10])) == monday]
        clicks = sum(week_start(date.fromisoformat(when[:10])) == monday for when in click_dates)
        stages = funnel(in_week, clicks)
        row = {"week": monday}
        row.update(zip(["clicks", "started", "finished", "qualified", "booked", "showed", "closed"],
                       [s.count for s in stages]))
        rows.append(row)
    return rows


def biggest_leak(stages: list[Stage]) -> Stage | None:
    """The level where the largest share of people is lost."""
    measured = [stage for stage in stages[1:] if stage.rate is not None]
    return min(measured, key=lambda stage: stage.rate) if measured else None


def show_rate(leads: list[Lead]) -> float | None:
    """Of the calls with a recorded result, the share where the lead showed up."""
    held = [lead for lead in leads if lead.outcome != "pending"]
    return sum(showed_up(lead) for lead in held) / len(held) if held else None


def close_rate(leads: list[Lead]) -> float | None:
    """Of the leads who showed up, the share who bought."""
    showed = [lead for lead in leads if showed_up(lead)]
    return sum(lead.outcome == "closed" for lead in showed) / len(showed) if showed else None


def rates_by_band(leads: list[Lead]) -> list[dict]:
    """Lead count, show rate and close rate for each score band, in band order.

    This is the check on whether the score means anything. "leads" is how many leads sit in
    the band, so a rate built on very few leads is visible as such.
    """
    rows = []
    for band in BANDS:
        in_band = [lead for lead in leads if lead.score and engine.band(lead.score) == band]
        held = [lead for lead in in_band if lead.outcome != "pending"]
        rows.append({"band": band, "leads": len(in_band), "calls_held": len(held),
                     "show_rate": show_rate(in_band), "close_rate": close_rate(in_band)})
    return rows


def upcoming_calls(leads: list[Lead], today: date) -> list[Lead]:
    """Calls from today onwards with no result recorded yet, soonest first."""
    waiting = [lead for lead in leads if lead.call_time and lead.outcome == "pending" and call_day(lead) >= today]
    return sorted(waiting, key=lambda lead: lead.call_time)


def past_calls(leads: list[Lead], today: date) -> list[Lead]:
    """Calls that have a result, or whose day has passed, most recent first."""
    done = [lead for lead in leads if lead.call_time and (lead.outcome != "pending" or call_day(lead) < today)]
    return sorted(done, key=lambda lead: lead.call_time, reverse=True)


def needs_attention(leads: list[Lead], today: date) -> list[tuple[Lead, str]]:
    """Leads the closer should look at, each with the reason."""
    items = []
    for lead in past_calls(leads, today):
        if lead.outcome == "pending":
            items.append((lead, "The call day has passed. Record what happened."))
    for lead in leads:
        if lead.chat_done and lead.qualified and not lead.call_time:
            items.append((lead, "Qualified but has not picked a call time yet."))
    for lead in upcoming_calls(leads, today):
        if lead.score is None or lead.brief is None:
            items.append((lead, "The score and brief have not been generated yet."))
        elif not lead.score.enough_information:
            items.append((lead, "The lead said too little in the chat to score. Plan extra discovery."))
    return items


def closer_numbers(leads: list[Lead], today: date) -> dict:
    """The closer's at-a-glance numbers."""
    upcoming = upcoming_calls(leads, today)
    scored = [engine.total_score(lead.score) for lead in upcoming if lead.score and lead.score.enough_information]
    return {
        "calls_today": sum(call_day(lead) == today for lead in upcoming),
        "calls_next_7_days": sum(call_day(lead) < today + timedelta(days=7) for lead in upcoming),
        "show_rate": show_rate(leads),
        "close_rate": close_rate(leads),
        "average_upcoming_score": round(sum(scored) / len(scored)) if scored else None,
    }


# ---------- Periods, headline numbers and the journey track (owner overview) ----------

@dataclass
class Kpi:
    """One headline number with what it was in the previous period and a few weeks of history."""

    label: str
    value: float | None  # None when there is nothing to measure yet (for example no calls held)
    previous: float | None  # the same number for the previous period of equal length (None for "All time")
    kind: Literal["rate", "count", "money"]  # rate = a share from 0 to 1
    history: list[float] = field(default_factory=list)  # one value per week, oldest first, for a sparkline

    @property
    def change(self) -> float | None:
        """value minus previous, or None if either is missing."""
        if self.value is None or self.previous is None:
            return None
        return self.value - self.previous


def created_day(lead: Lead) -> date:
    return date.fromisoformat(lead.created_at[:10])


def _window(today: date, period: str, back: int = 0) -> tuple[date, date] | None:
    """First and last day of a period ending today (back=1: the equal-length period just before it).

    None means "All time", which has no start (and no previous period).
    """
    days = PERIODS[period]
    if days is None:
        return None
    last = today - timedelta(days=days * back)
    return last - timedelta(days=days - 1), last


def in_period(leads: list[Lead], today: date, period: str) -> list[Lead]:
    """The leads who opened the chat within the period (for example the last 7 days, today included)."""
    window = _window(today, period)
    if window is None:
        return list(leads)
    return [lead for lead in leads if window[0] <= created_day(lead) <= window[1]]


def in_previous_period(leads: list[Lead], today: date, period: str) -> list[Lead] | None:
    """The leads from the period of equal length just before, for "change vs last period".

    None for "All time", which has no previous period.
    """
    window = _window(today, period, back=1)
    if window is None:
        return None
    return [lead for lead in leads if window[0] <= created_day(lead) <= window[1]]


def _weeks_back(leads: list[Lead], today: date, weeks: int = HISTORY_WEEKS) -> list[list[Lead]]:
    """The leads of each of the last few weeks (Monday to Sunday), oldest first."""
    groups = []
    for back in range(weeks - 1, -1, -1):
        monday = week_start(today) - timedelta(weeks=back)
        groups.append([lead for lead in leads if week_start(created_day(lead)) == monday])
    return groups


def _ratio(part: int, whole: int) -> float | None:
    return part / whole if whole else None


def finish_rate(leads: list[Lead]) -> float | None:
    """Of the leads who started the chat, the share who finished it."""
    started = [lead for lead in leads if has_started(lead)]
    return _ratio(sum(lead.chat_done for lead in started), len(started))


def qualified_rate(leads: list[Lead]) -> float | None:
    """Of the leads who finished the chat and were scored, the share who qualified."""
    scored = [lead for lead in leads if lead.chat_done and lead.qualified is not None]
    return _ratio(sum(bool(lead.qualified) for lead in scored), len(scored))


def revenue_closed(leads: list[Lead], offer: Offer) -> float:
    """Closed deals times the offer's full price, in whole dollars."""
    return float(sum(lead.outcome == "closed" for lead in leads) * offer.price_amount)


def qualified_booked(leads: list[Lead]) -> int:
    """How many qualified leads booked a call."""
    return sum(bool(lead.qualified and lead.call_time) for lead in leads)


def _kpi(label: str, kind: str, measure, leads: list[Lead], today: date, period: str) -> Kpi:
    """Work out one headline number for the period, the previous period and the weekly history."""
    previous = in_previous_period(leads, today, period)
    history = [measure(week) for week in _weeks_back(leads, today)]
    return Kpi(label=label, value=measure(in_period(leads, today, period)),
               previous=measure(previous) if previous is not None else None, kind=kind,
               history=[float(value) if value is not None else 0.0 for value in history])


def kpis(leads: list[Lead], clicks: list[str], today: date, period: str, offer: Offer) -> list[Kpi]:
    """The KPI row: chat finish rate, qualified rate, show rate, close rate, revenue closed.

    Each lead counts in the period they opened the chat (as in weekly()), so a number follows
    one group of visitors all the way down. clicks (the click dates) is accepted for tiles that
    start from link clicks; none of these five does. In the history, a week with nothing to
    measure shows as 0.
    """
    return [
        _kpi("Chat finish rate", "rate", finish_rate, leads, today, period),
        _kpi("Qualified rate", "rate", qualified_rate, leads, today, period),
        _kpi("Show rate", "rate", show_rate, leads, today, period),
        _kpi("Close rate", "rate", close_rate, leads, today, period),
        _kpi("Revenue closed", "money", lambda group: revenue_closed(group, offer), leads, today, period),
    ]


def hero(leads: list[Lead], today: date, period: str) -> Kpi:
    """The one big number on the overview: qualified calls booked, with the last 4 weeks as history."""
    return _kpi("Qualified calls booked", "count", qualified_booked, leads, today, period)


def journey_stage(lead: Lead) -> int:
    """How many of the seven JOURNEY stages the lead has reached (1 = clicked only, 7 = closed).

    The stages are reached in order, so a lead who was not qualified stops at "Finished"
    even if an older record gives them a call.
    """
    reached = [True, has_started(lead), lead.chat_done, bool(lead.qualified), bool(lead.call_time),
               showed_up(lead), lead.outcome == "closed"]
    stage = 0
    for step in reached:
        if not step:
            break
        stage += 1
    return stage


def owner_attention(leads: list[Lead], now: datetime) -> list[tuple[Lead, str]]:
    """Things the owner should look at, each with the reason:
    chats left unfinished in the last 48 hours, past calls with no result recorded,
    and finished chats whose score or brief is missing.
    """
    items = []
    for lead in leads:
        opened = datetime.strptime(lead.created_at, "%Y-%m-%d %H:%M")
        recent = now - timedelta(hours=ABANDONED_WITHIN_HOURS) <= opened <= now - timedelta(minutes=STILL_CHATTING_MINUTES)
        if not lead.chat_done and recent:
            items.append((lead, "Left the chat before finishing."))
    for lead in leads:
        if lead.call_time and lead.outcome == "pending" and datetime.strptime(lead.call_time, "%Y-%m-%d %H:%M") < now:
            items.append((lead, "The call time has passed and no result is recorded."))
    for lead in leads:
        if lead.chat_done and (lead.score is None or lead.brief is None):
            items.append((lead, "Finished the chat, but the score or brief is missing."))
    return items
