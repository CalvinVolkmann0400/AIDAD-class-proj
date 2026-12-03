"""Tests for the plain-code checks: quotes, totals, bands, the gate, and the three tasks with a fake AI."""

import json
from pathlib import Path

import engine
from fake_ai import SCRIPTED_QUESTIONS, PracticeClient
from models import DIMENSIONS, SIGNALS, DimensionScore, Message, Offer, ScoreResult

SAMPLE_FILE = Path(__file__).resolve().parent.parent / "sample_data.json"

OFFER = Offer(
    business_name="Maya Coaching", closer_name="Jordan", offer_name="Test Program",
    included=["Weekly call"], price="$3,000", length="90 days",
)
MESSAGES = [
    Message(role="ai", text="What made you book a call now?"),
    Message(role="lead", text="I lost two big clients this spring and my income is all over the place."),
    Message(role="ai", text="What have you tried?"),
    Message(role="lead", text="I paid for an online course last year, but I never finished it. It is just me deciding."),
]


def make_score(points: int, enough: bool = True) -> ScoreResult:
    dimensions = [DimensionScore(name=n, score=points, reason="r", quote="") for n in DIMENSIONS]
    return ScoreResult(enough_information=enough, dimensions=dimensions)


def test_real_quote_is_accepted_even_with_different_capitals_and_spacing():
    assert engine.quote_is_real("I LOST two   big clients this spring", MESSAGES)


def test_invented_quote_is_rejected():
    assert not engine.quote_is_real("I have a huge budget ready", MESSAGES)


def test_quote_from_the_ai_side_does_not_count():
    assert not engine.quote_is_real("What made you book a call now?", MESSAGES)


def test_check_quotes_removes_invented_quotes_and_keeps_real_ones():
    score = make_score(3)
    score.dimensions[0].quote = "my income is all over the place"
    score.dimensions[1].quote = "I need this fixed by Friday"  # the lead never said this
    engine.check_quotes(score, MESSAGES)
    assert score.dimensions[0].quote_verified and score.dimensions[0].quote
    assert not score.dimensions[1].quote_verified and score.dimensions[1].quote == ""


def test_total_is_out_of_100():
    assert engine.total_score(make_score(5)) == 100
    assert engine.total_score(make_score(0)) == 0
    assert engine.total_score(make_score(3)) == 60


def test_bands():
    assert engine.band(make_score(5)) == "Strong lead (80+)"
    assert engine.band(make_score(3)) == "Good lead (60-79)"
    assert engine.band(make_score(2)) == "Needs discovery (40-59)"
    assert engine.band(make_score(1)) == "Low priority (under 40)"
    assert engine.band(make_score(5, enough=False)) == "Not enough information"


def test_missing_dimensions_are_filled_with_zero_in_the_fixed_order():
    only_one = [DimensionScore(name="Urgency", score=4, reason="r", quote="")]
    tidy = engine.tidy_dimensions(only_one)
    assert [d.name for d in tidy] == DIMENSIONS
    assert tidy[0].score == 0 and tidy[4].score == 4 and len(tidy) == 6


def test_dimension_names_written_with_underscores_still_match():
    odd_names = [DimensionScore(name="Decision_Making_Ability", score=5, reason="r", quote=""),
                 DimensionScore(name="fit-with-the-offer", score=3, reason="r", quote="")]
    tidy = {d.name: d.score for d in engine.tidy_dimensions(odd_names)}
    assert tidy["decision-making ability"] == 5 and tidy["fit with the offer"] == 3


def test_opening_message_says_it_is_an_ai():
    text = engine.opening_message(OFFER, "Sam Rivera").text
    assert "AI assistant" in text and "Jordan" in text and "Sam" in text


class FixedClient:
    """A fake AI that always gives the same answer, to test what the code does with it."""

    def __init__(self, answer: dict):
        self.answer = answer

    def generate(self, model, system, prompt, schema):
        return json.dumps(self.answer)


def test_chat_turn_with_fake_ai():
    turn = engine.next_chat_turn(OFFER, MESSAGES[:2], client=PracticeClient())
    assert turn.reply and not turn.done
    assert 1 <= len(turn.suggested_replies) <= 3 and turn.signals_known == ["urgency"]


def test_chat_keeps_only_real_signal_names_and_at_most_three_suggestions():
    client = FixedClient({"reply": "And when would you start?", "done": False,
                          "signals_known": ["Urgency", "budget", "decision_making_ability", "intent", "intent"],
                          "suggested_replies": ["Soon", "", "soon", "Next month", "Next year", "Never"]})
    turn = engine.next_chat_turn(OFFER, MESSAGES, client=client)
    assert turn.signals_known == ["decision-making ability", "intent", "urgency"]  # our spelling and order
    assert turn.suggested_replies == ["Soon", "Next month", "Next year"]  # no blanks, no repeats, three at most


def test_chat_is_forced_to_finish_at_the_question_limit():
    client = FixedClient({"reply": "One more question?", "done": False, "suggested_replies": ["Yes", "No"]})
    one_short = [Message(role="ai", text="q"), Message(role="lead", text="a")] * (engine.MAX_QUESTIONS - 1)
    assert engine.MAX_QUESTIONS == 8
    assert not engine.next_chat_turn(OFFER, one_short, client=client).done
    long_chat = [Message(role="ai", text="q"), Message(role="lead", text="a")] * engine.MAX_QUESTIONS
    turn = engine.next_chat_turn(OFFER, long_chat, client=client)
    assert turn.done and turn.reply == engine.FINAL_REPLY and turn.suggested_replies == []


def test_the_goodbye_never_mentions_booking_or_fit():
    for word in ["call", "book", "fit", "next step"]:
        assert word not in engine.FINAL_REPLY.lower()


def test_chat_progress_is_the_share_of_signals_known():
    assert engine.chat_progress([]) == 0
    assert engine.chat_progress(["urgency", "Timing", "not a signal"]) == 0.4
    assert engine.chat_progress(SIGNALS) == 1


def test_qualifies_needs_enough_information_and_the_threshold():
    assert engine.qualifies(make_score(3), 60)  # exactly 60 reaches a threshold of 60
    assert not engine.qualifies(make_score(2), 60)
    assert not engine.qualifies(make_score(5, enough=False), 60)
    assert engine.qualifies(make_score(2), 40)


def test_score_with_fake_ai_has_six_verified_dimensions():
    score = engine.score_conversation(OFFER, MESSAGES, client=PracticeClient())
    assert [d.name for d in score.dimensions] == DIMENSIONS
    assert any(d.score for d in score.dimensions)
    assert all(d.quote_verified for d in score.dimensions if d.score)
    assert score.enough_information


def practice_chat(pick: int) -> list[Message]:
    """Play a whole practice chat, tapping the suggested reply at position pick each time."""
    messages = [engine.opening_message(OFFER, "Sam Rivera")]
    answer = engine.OPENING_SUGGESTIONS[pick]
    for _ in range(engine.MAX_QUESTIONS + 1):
        messages.append(Message(role="lead", text=answer))
        turn = engine.next_chat_turn(OFFER, messages, client=PracticeClient())
        messages.append(Message(role="ai", text=turn.reply))
        if turn.done:
            assert engine.chat_progress(turn.signals_known) == 1
            return messages
        answer = turn.suggested_replies[pick]
    raise AssertionError("the practice chat never finished")


def test_practice_mode_can_end_qualified_or_not():
    strong, weak = practice_chat(0), practice_chat(-1)
    assert sum(m.role == "ai" for m in strong) == len(SCRIPTED_QUESTIONS) + 2  # opening, questions, goodbye
    strong_score = engine.score_conversation(OFFER, strong, client=PracticeClient())
    weak_score = engine.score_conversation(OFFER, weak, client=PracticeClient())
    assert engine.qualifies(strong_score, 60) and not engine.qualifies(weak_score, 60)
    assert all("Practice mode" in d.reason for d in strong_score.dimensions)
    for messages, score in [(strong, strong_score), (weak, weak_score)]:  # every finished lead gets a brief
        assert engine.write_brief(OFFER, messages, score, client=PracticeClient()).summary_lines


def test_sample_data_uses_the_six_items_and_real_quotes():
    data = json.loads(SAMPLE_FILE.read_text(encoding="utf-8"))
    for record in data["leads"]:
        messages = [Message(**m) for m in record["messages"]]
        if record["score"]:
            score = ScoreResult(**record["score"])
            assert [d.name for d in score.dimensions] == DIMENSIONS, record["name"]
            for d in score.dimensions:
                assert not d.quote or engine.quote_is_real(d.quote, messages), (record["name"], d.quote)
        for quote in (record["brief"] or {}).get("key_quotes", []):
            assert engine.quote_is_real(quote, messages), (record["name"], quote)


def test_too_short_conversation_is_not_enough_information():
    short = [Message(role="ai", text="Why now?"), Message(role="lead", text="Not sure.")]
    score = engine.score_conversation(OFFER, short, client=PracticeClient())
    assert not score.enough_information
    assert engine.band(score) == "Not enough information"


def test_brief_with_fake_ai_only_keeps_real_quotes():
    score = engine.score_conversation(OFFER, MESSAGES, client=PracticeClient())
    brief = engine.write_brief(OFFER, MESSAGES, score, client=PracticeClient())
    assert len(brief.summary_lines) == 3
    assert brief.key_quotes and all(engine.quote_is_real(q, MESSAGES) for q in brief.key_quotes)


def test_a_catch_all_choice_is_dropped_because_the_screen_adds_other():
    assert engine.tidy_suggestions(["Next month", "Other", "Something else…", "Not sure yet"]) == [
        "Next month", "Not sure yet"]
