"""Tests for the brief download and the CSV export."""

import csv
import io

import export
from models import DIMENSIONS, Brief, DimensionScore, Lead, Message, Offer, ScoreResult

OFFER = Offer(business_name="Maya Coaching", closer_name="Jordan", offer_name="Test Program",
              included=["Weekly call"], price="$3,000", length="90 days")
SCORE = ScoreResult(enough_information=True,
                    dimensions=[DimensionScore(name=n, score=4, reason="A reason", quote="") for n in DIMENSIONS])
BRIEF = Brief(summary_lines=["Line one", "Line two", "Line three"], key_quotes=["I lost two clients"],
              unknowns=["Budget timing"], opening_line="Hi Sam, you mentioned losing two clients.")


def make_lead(**changes) -> Lead:
    lead = Lead(token="t", name="Sam Rivera", created_at="2026-11-15 09:00", source="test",
                call_time="2026-11-17 14:00", chat_done=True, score=SCORE, brief=BRIEF, outcome="closed",
                email="sam@example.com", qualified=True,
                messages=[Message(role="ai", text="Hi"), Message(role="lead", text="I lost two clients, it hurts")])
    return lead.model_copy(update=changes)


def test_brief_text_has_every_part():
    text = export.brief_as_text(make_lead(), OFFER)
    for part in ["PRE-CALL BRIEF: Sam Rivera", "For Jordan, Maya Coaching", "LEAD SCORE: 80 / 100",
                 "QUALIFIED TO BOOK: yes", "Financial readiness: 4/5", "Fit with the offer: 4/5", "Line two", '"I lost two clients"', "Budget timing", "Hi Sam, you mentioned"]:
        assert part in text


def test_brief_text_for_a_lead_without_enough_information():
    thin = SCORE.model_copy(update={"enough_information": False})
    text = export.brief_as_text(make_lead(score=thin, call_time=""), OFFER)
    assert "no score (Not enough information)" in text and "Call: not booked yet" in text


def test_csv_has_a_header_and_one_row_per_lead():
    abandoned = make_lead(name="Leo, Park", chat_done=False, score=None, brief=None, call_time="", outcome="pending",
                          email="", qualified=None)
    rows = list(csv.reader(io.StringIO(export.leads_as_csv([make_lead(), abandoned]))))
    assert len(rows) == 3 and rows[0][0] == "Lead" and len(rows[0]) == len(rows[1]) == len(rows[2])
    assert rows[0][8:14] == [name.capitalize() for name in DIMENSIONS]
    assert rows[1][:9] == ["Sam Rivera", "sam@example.com", "2026-11-15 09:00", "1", "yes", "80",
                           "Strong lead (80+)", "yes", "4"]
    assert rows[1][15] == "Showed and closed"
    # a comma in a name stays in one cell; an unscored lead has no score and no gate result
    assert rows[2][0] == "Leo, Park" and rows[2][5] == "" and rows[2][7] == "" and rows[2][15] == ""
