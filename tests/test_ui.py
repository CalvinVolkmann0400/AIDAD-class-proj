"""Tests for the shared screen helpers that do more than draw (no browser, no real AI)."""

import engine
import storage
import ui
from models import DIMENSIONS, Brief, DimensionScore, Lead, Message, Offer, ScoreResult

OFFER = Offer(business_name="B", closer_name="Jordan", offer_name="O", included=["x"], price="$1", length="1 week")
BRIEF = Brief(summary_lines=["a", "b", "c"], key_quotes=["Hello"], unknowns=["x"], opening_line="Hi")


def strong_score() -> ScoreResult:
    return ScoreResult(enough_information=True,
                       dimensions=[DimensionScore(name=n, score=5, reason="r", quote="") for n in DIMENSIONS])


def test_generate_missing_runs_the_gate_when_it_never_ran(monkeypatch):
    saved = []
    monkeypatch.setattr(engine, "score_conversation", lambda offer, messages: strong_score())
    monkeypatch.setattr(engine, "write_brief", lambda offer, messages, score: BRIEF)
    monkeypatch.setattr(storage, "save_lead", lambda lead: saved.append(lead.qualified))
    monkeypatch.setattr(storage, "qualify_threshold", lambda: 60)
    lead = Lead(token="t", name="Sam", created_at="2026-11-17 09:00", source="test", call_time="", chat_done=True,
                messages=[Message(role="ai", text="Hi"), Message(role="lead", text="Hello")])
    assert lead.qualified is None
    assert ui.generate_missing(lead, OFFER)
    assert lead.qualified is True and lead.brief == BRIEF
    assert True in saved  # the gate's answer was saved, not only set in memory
