"""The three AI tasks (chat, score, brief), their prompts, and the checks in plain code.

Each task builds a prompt, calls llm.ask_ai(), and then checks the answer with
ordinary Python. The AI does the judging and writing; the code does the
arithmetic and makes sure every quote really came from the lead.
"""

import json
import re

import llm
from models import DIMENSIONS, SIGNALS, Brief, ChatTurn, DimensionScore, Message, Offer, ScoreResult

MAX_QUESTIONS = 8  # after this many AI questions (the opening one counts) the next message is the goodbye
MAX_SUGGESTIONS = 3  # at most this many answer choices under each AI question
CATCH_ALL_ANSWERS = {"other", "something else", "none of these", "none of the above"}  # the screen adds "Other"
MIN_LEAD_WORDS = 25  # fewer words than this from the lead = not enough to score
# The goodbye the code uses when it ends the chat itself because the AI kept asking questions.
FINAL_REPLY = "Thank you, that is everything I wanted to ask. Thanks for taking the time to chat."
# Tappable answers for the opening question, which is written in code rather than by the AI.
OPENING_SUGGESTIONS = ["I lost a big client and income dropped",
                       "My income swings too much month to month",
                       "Just curious after seeing your post"]

GUARDRAILS = """Rules you must always follow:
- Never ask about income, salary, savings, debt, credit or whether the lead can afford it.
  Ask about money only in these ways: whether they have set a budget aside for solving this problem,
  whether they have paid to solve it before, or what result would make it worth paying for.
- Never ask about or use age, gender, race, religion, health, disability, family status or nationality.
- Use only what is written in the conversation and in the offer. Never invent facts or prices.
- Never promise or guarantee results. Do not say or hint that the program or the closer will help,
  fix or solve the lead's problem. You may acknowledge what they said, and nothing more.
- Write plain text with no markdown."""


def opening_message(offer: Offer, lead_name: str) -> Message:
    """The first chat message. Written in code (not by the AI) so the AI disclosure is always there."""
    first_name = lead_name.split()[0]
    return Message(
        role="ai",
        text=(
            f"Hi {first_name}! I'm an AI assistant working with {offer.closer_name} at {offer.business_name}. "
            f"I'm not a person. I'll ask a few short questions about what you're looking for, "
            "and you can ask me anything about the program. To start: what made you look into this now?"
        ),
    )


def transcript(messages: list[Message]) -> str:
    """The conversation as plain text, one line per message, for the prompts."""
    return "\n".join(f"{m.role.upper()}: {' '.join(m.text.split())}" for m in messages)


def _plain_name(name: str) -> str:
    """A name with case, spaces, dashes and underscores evened out ("Decision_Making" -> "decision making")."""
    return re.sub(r"[\s_-]+", " ", name).strip().lower()


# ---------- Task 1: the chat ----------

def next_chat_turn(offer: Offer, messages: list[Message], client=None) -> ChatTurn:
    """Ask the AI for its next chat message, given everything said so far.

    Besides the reply, the AI suggests a few answers the lead can tap and reports which of the
    five signals the conversation has covered. The code then tidies both and enforces the
    question limit.
    """
    asked = sum(1 for m in messages if m.role == "ai")
    must_finish = asked >= MAX_QUESTIONS
    if must_finish:
        progress = "You have asked all your questions. This message must be the final one: set done to true."
    else:
        progress = f"You have asked {asked} of at most {MAX_QUESTIONS} questions."

    system = f"""You are an AI assistant for {offer.business_name}. You are chatting by text with a lead
who is interested in {offer.offer_name}. You work with {offer.closer_name} (the closer). Never claim to be human.

Your goal is to learn five things about the lead, called signals:
- financial readiness: how prepared they are to invest in solving this (ask only in the ways the money
  rule below allows)
- decision-making ability: whether they can make this decision themselves, or who else is part of it
- intent: what problem they want solved and how serious they are about solving it
- timing: when they would want to start
- urgency: why they want to act now

How to chat:
- Read the whole conversation first, then ask about a signal that is still unknown. A signal is known
  once the lead's own words answer it, even partly or in passing.
- In every message before the final one, briefly react to what the lead just said, then ask one short
  question. At most three sentences in total.
- If the lead asks a question, answer it using ONLY the offer below. If the offer does not answer it,
  say you do not have that detail.
- suggested_replies: with every question, give exactly three answer choices the lead can tap instead of
  typing. The lead should read them and think "that's me". Each choice:
  - answers the exact question you just asked, in the lead's own voice, ten words at most;
  - states a concrete fact about their situation: a timeframe, an amount, a person, or what happened.
    Fit it to the offer's audience and to what the lead has already said;
  - is never vague. No feelings or attitudes such as "I'm interested", "It depends", "Tell me more",
    "Not sure" or "Just curious".
  The three must clearly differ and together cover the realistic range, from ready now to not ready.
  The not-ready choice is concrete too. For example, for "When would you want to start?":
  "Within the next two weeks", "In one to three months", "Not before next year".
  For "Who else is part of this decision?": "Just me, I run the business alone",
  "My business partner and I decide together", "I'd need my manager's sign-off".
  Choices about money follow the money rule below. Do not add a catch-all such as "Other" or
  "Something else": the screen always adds its own box for typing a different answer.
- signals_known: list every signal the conversation has covered so far, including those covered in
  earlier messages, using exactly the five names above.
- {progress}
- Set done to true only when all five signals are known, or when told this must be the final message.
  The final message is only a short thank-you for the lead's time. It must not mention a call, a booking,
  next steps, or whether the program suits them.

{GUARDRAILS}

THE OFFER:
{offer.model_dump_json(indent=2)}"""
    turn = llm.ask_ai(system, "THE CONVERSATION SO FAR:\n" + transcript(messages), ChatTurn, client)
    turn.signals_known = valid_signals(turn.signals_known)
    turn.suggested_replies = tidy_suggestions(turn.suggested_replies)
    if must_finish and not turn.done:
        # The AI ignored the limit, so its reply is probably another question: end with our own goodbye.
        turn.reply, turn.done = FINAL_REPLY, True
    if turn.done:
        turn.suggested_replies = []  # nothing to answer after the goodbye
    return turn


def valid_signals(names: list[str]) -> list[str]:
    """Keep only real signal names, in our own spelling and order, each once."""
    found = {_plain_name(name) for name in names}
    return [signal for signal in SIGNALS if _plain_name(signal) in found]


def tidy_suggestions(options: list[str]) -> list[str]:
    """Drop empty, repeated and catch-all suggestions, and keep at most MAX_SUGGESTIONS.

    A catch-all like "Other" is dropped because the screen always adds its own "Other" box.
    """
    tidy: list[str] = []
    for option in options:
        option = " ".join(option.split())
        if option.lower().strip(".…:! ") in CATCH_ALL_ANSWERS:
            continue
        if option and option.lower() not in [t.lower() for t in tidy]:
            tidy.append(option)
    return tidy[:MAX_SUGGESTIONS]


def chat_progress(signals_known: list[str]) -> float:
    """How far along the chat is, from 0 to 1: the share of the five signals already known."""
    return len(valid_signals(signals_known)) / len(SIGNALS)


# ---------- Task 2: the score ----------

def score_conversation(offer: Offer, messages: list[Message], client=None) -> ScoreResult:
    """Ask the AI to score the finished conversation, then check its work in code."""
    system = f"""You score a finished chat between an AI assistant and a sales lead, to help the closer
prepare. Score each dimension from 0 (no sign of it) to 5 (very strong), using ONLY what the LEAD wrote.

The six dimensions, in this order and with exactly these names:
- financial readiness: how prepared they are to invest in solving this, judged only from what they said
  about a budget set aside, money spent on the problem before, or what result would make it worth paying for
- decision-making ability: whether they can make this decision themselves
- intent: how clear and serious they are about solving the problem
- timing: how soon and how concretely they would start
- urgency: how strong their reason is to act now
- fit with the offer: how well the offer below matches what they need

For each dimension give a one-sentence reason and a quote. The quote must be copied character for
character from ONE lead message: no rewording, no "...", no added words. Keep it short: the one
sentence or part of a sentence that best shows the point, 25 words at most, never a whole long
message. If the lead said nothing relevant, give score 0 and an empty quote. Set enough_information to false if the lead said too
little to score fairly.

{GUARDRAILS}

THE OFFER:
{offer.model_dump_json(indent=2)}"""
    result = llm.ask_ai(system, "THE CONVERSATION:\n" + transcript(messages), ScoreResult, client)
    result.dimensions = tidy_dimensions(result.dimensions)
    check_quotes(result, messages)
    if not lead_said_enough(messages):
        result.enough_information = False
    return result


def tidy_dimensions(found: list[DimensionScore]) -> list[DimensionScore]:
    """Put the six dimensions in our fixed order; any the AI left out gets an honest 0.

    The AI sometimes writes a name slightly differently ("decision_making_ability" for
    "decision-making ability"), so names are compared with spaces, dashes and underscores evened out.
    """
    by_name = {_plain_name(d.name): d for d in found}
    tidy = []
    for name in DIMENSIONS:
        missing = DimensionScore(name=name, score=0, reason="The AI did not score this dimension.", quote="")
        dimension = by_name.get(_plain_name(name)) or missing
        dimension.name = name  # always store our own spelling
        tidy.append(dimension)
    return tidy


def _simplify(text: str) -> str:
    """Lower-case, straighten curly quotes and squeeze spaces, so tiny differences do not matter."""
    text = text.lower().replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", text).strip(" \"'.,!?")


def quote_is_real(quote: str, messages: list[Message]) -> bool:
    """True only if the quote appears inside one of the lead's own messages."""
    wanted = _simplify(quote)
    if not wanted:
        return False
    return any(wanted in _simplify(m.text) for m in messages if m.role == "lead")


def check_quotes(result: ScoreResult, messages: list[Message]) -> None:
    """Mark each evidence quote as verified, and remove any quote the lead never said."""
    for dimension in result.dimensions:
        dimension.quote_verified = quote_is_real(dimension.quote, messages)
        if not dimension.quote_verified:
            dimension.quote = ""


def lead_said_enough(messages: list[Message]) -> bool:
    words = sum(len(m.text.split()) for m in messages if m.role == "lead")
    return words >= MIN_LEAD_WORDS


def total_score(result: ScoreResult) -> int:
    """Turn six scores of 0-5 (30 points at most) into one number from 0 to 100."""
    points = sum(d.score for d in result.dimensions)
    return round(points / (5 * len(DIMENSIONS)) * 100)


def qualifies(score: ScoreResult, threshold: int) -> bool:
    """The gate: may this lead book a call? Plain code, never the AI.

    A lead qualifies when they said enough to be scored and their total reaches the threshold
    (the qualify_threshold setting, 60 unless the owner changes it).
    """
    return score.enough_information and total_score(score) >= threshold


def band(result: ScoreResult) -> str:
    """The label shown next to the total."""
    if not result.enough_information:
        return "Not enough information"
    total = total_score(result)
    if total >= 80:
        return "Strong lead (80+)"
    if total >= 60:
        return "Good lead (60-79)"
    if total >= 40:
        return "Needs discovery (40-59)"
    return "Low priority (under 40)"


# ---------- Task 3: the closer's brief ----------

def write_brief(offer: Offer, messages: list[Message], score: ScoreResult, client=None) -> Brief:
    """Ask the AI to write the closer's one-page brief from the conversation and the score."""
    system = f"""You write a short pre-call brief for {offer.closer_name}, the closer at {offer.business_name},
about a lead who just finished a chat with the AI assistant.

Write:
- summary_lines: exactly three short lines (who the lead is and what they want; why now; how ready they are)
- key_quotes: two to four short quotes (one sentence each, 25 words at most) copied character for
  character from the LEAD's messages
- unknowns: the important things the lead did not say, which {offer.closer_name} should ask on the call
- opening_line: one natural sentence {offer.closer_name} could open the call with, built on the lead's own words

{GUARDRAILS}

THE OFFER:
{offer.model_dump_json(indent=2)}"""
    scores = json.dumps({d.name: d.score for d in score.dimensions})
    prompt = f"THE CONVERSATION:\n{transcript(messages)}\n\nTHE SCORES (0-5 each): {scores}"
    brief = llm.ask_ai(system, prompt, Brief, client)
    brief.key_quotes = [q for q in brief.key_quotes if quote_is_real(q, messages)]  # same quote check
    return brief
