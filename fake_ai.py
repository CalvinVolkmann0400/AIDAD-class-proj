"""A scripted stand-in for the real AI ("practice mode").

It is used when there is no API key, and by the tests, so the app can be built
and tried without calling Google. It has the same generate() method as
llm.GeminiClient, but it only returns fixed, pre-written answers. The app
labels this clearly on screen so nobody mistakes it for real AI output.

The practice chat: the opening message (written by engine.opening_message) asks
why now, and each lead answer after that covers the next signal in SIGNAL_ORDER.
After five answers all five signals are known and the chat ends. Every question
comes with suggested replies: some full answers and one short, unsure one, so a
presenter can play either a strong lead or a weak one by tapping.

The practice score is a rule of thumb, not a judgement. The answer that covered
each signal is scored on how much the lead said:
  no answer                                   0
  an unsure answer ("not sure", "maybe"...) under 8 words   1
  any other answer under 4 words              2
  4 to 7 words                                4
  8 words or more                             5
Fit with the offer is the rounded average of the five. So full answers come out
around 80 (qualified at the default threshold of 60) and short or unsure ones
around 20, which the code also marks as not enough information (under 25 words).
"""

import json

from models import DIMENSIONS, SIGNALS

# Which signal each lead answer covers, in the order the practice chat asks about them.
SIGNAL_ORDER = ["urgency", "intent", "financial readiness", "decision-making ability", "timing"]
assert sorted(SIGNAL_ORDER) == sorted(SIGNALS)

# The question after each lead answer, with the replies the lead can tap.
SCRIPTED_QUESTIONS = [
    ("Thanks for sharing that. What result would you most want from this?",
     ["Two or three new clients every month", "A full calendar booked three months ahead",
      "Not sure yet, just looking around"]),
    ("Got it. Have you paid for anything to solve this before, or set a budget aside for it?",
     ["Yes, I paid for a course last year", "I've set a budget aside for this", "Not really, no budget yet"]),
    ("Thanks. Is anyone else part of this decision, or is it up to you?",
     ["Just me, I run the business alone", "My business partner and I decide together",
      "Maybe, I'd have to ask around"]),
    ("And how soon would you want to get started?",
     ["Within the next two weeks", "In one to three months", "Maybe next year, no plans before"]),
]
GOODBYE = "Thank you, that is everything I need. Thanks for taking the time to chat."
UNSURE_WORDS = ["not sure", "don't know", "dont know", "no idea", "maybe", "not really", "no plans",
                "just browsing", "just looking", "just curious", "whatever", "idk"]


def practice_score(answer: str | None) -> int:
    """Score one answer with the rule of thumb described at the top of this file."""
    if not answer:
        return 0
    words = len(answer.split())
    if words < 8 and any(phrase in answer.lower() for phrase in UNSURE_WORDS):
        return 1
    if words < 4:
        return 2
    return 4 if words < 8 else 5


def short_quote(answer: str) -> str:
    """The first 25 words of an answer: still the lead's own words, so the quote check passes."""
    return " ".join(answer.split()[:25])


class PracticeClient:
    def generate(self, model: str, system: str, prompt: str, schema: dict) -> str:
        """Return a canned JSON answer that fits the shape that was asked for."""
        lead_lines = [line[6:] for line in prompt.splitlines() if line.startswith("LEAD: ")]
        shape = schema.get("title")

        if shape == "ChatTurn":
            known = SIGNAL_ORDER[:len(lead_lines)]  # each answer so far covered one more signal
            asked = len(lead_lines) - 1  # how many scripted questions were used so far
            if asked < len(SCRIPTED_QUESTIONS):
                question, options = SCRIPTED_QUESTIONS[asked]
                return json.dumps({"reply": question, "suggested_replies": options,
                                   "signals_known": known, "done": False})
            return json.dumps({"reply": GOODBYE, "suggested_replies": [], "signals_known": known, "done": True})

        if shape == "ScoreResult":
            answers = dict(zip(SIGNAL_ORDER, lead_lines))  # the answer that covered each signal
            points = {signal: practice_score(answers.get(signal)) for signal in SIGNALS}
            points["fit with the offer"] = round(sum(points.values()) / len(SIGNALS))
            longest = max(lead_lines, key=len) if lead_lines else ""
            dimensions = []
            for name in DIMENSIONS:
                quote = answers.get(name) or (longest if name == "fit with the offer" else "")
                dimensions.append({
                    "name": name,
                    "score": points[name],
                    "reason": "Practice mode: a rule of thumb based on how much the lead wrote, not a real judgement.",
                    "quote": short_quote(quote) if points[name] else "",
                })
            return json.dumps({"enough_information": bool(lead_lines), "dimensions": dimensions})

        if shape == "Brief":
            return json.dumps(
                {
                    "summary_lines": [
                        "Practice mode: this brief is a fixed template, not written by a real AI.",
                        f"The lead sent {len(lead_lines)} messages in the chat.",
                        "Add your API key to get a real brief.",
                    ],
                    "key_quotes": [short_quote(line) for line in lead_lines[:3]],
                    "unknowns": ["Everything a real AI would notice is missing in practice mode."],
                    "opening_line": "Thanks for making time today. What would you most like to get out of this call?",
                }
            )

        return json.dumps({"ok": True})  # used by the connection test shape
