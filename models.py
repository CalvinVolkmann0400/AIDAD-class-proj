"""Data shapes used across the app.

Each class below describes one kind of data (an offer, a chat message, a score...).
Pydantic checks that data really has the right fields and types, which matters most
for the JSON the AI sends back: if the AI's answer has the wrong shape, we find out
immediately instead of crashing later.
"""

from typing import Literal

from pydantic import BaseModel, Field

# The six things a lead is scored on. Each one is scored 0 to 5.
DIMENSIONS = [
    "financial readiness",
    "decision-making ability",
    "intent",
    "timing",
    "urgency",
    "fit with the offer",
]
# The first five are the "signals": the chat keeps going until it has learned all five.
SIGNALS = DIMENSIONS[:5]

# The journey track: the stages a lead can reach, in order. A lead reaches a stage only
# after reaching every stage before it.
JOURNEY = ["Clicked", "Chatted", "Finished", "Qualified", "Booked", "Showed", "Closed"]

# The result of a booked call, in the words the screens and the spreadsheet export use.
OUTCOME_LABELS = {"pending": "No result yet", "closed": "Showed and closed",
                  "not_closed": "Showed, did not close", "no_show": "No-show"}


class Offer(BaseModel):
    """What the business sells. Loaded from offer.json."""

    business_name: str
    closer_name: str
    offer_name: str
    who_it_is_for: str = ""
    included: list[str]
    price: str
    length: str
    price_amount: int = 0  # the full price in whole dollars, used for "revenue closed"
    social_post: str = ""  # the caption of the simulated social post the lead taps


class Message(BaseModel):
    """One chat message. role is "ai" or "lead"."""

    role: Literal["ai", "lead"]
    text: str


class ChatTurn(BaseModel):
    """What the AI returns for each step of the chat."""

    reply: str = Field(description="The next message to send to the lead.")
    suggested_replies: list[str] = Field(
        default=[], description="Up to three short answers the lead might give, in the lead's voice."
    )
    signals_known: list[str] = Field(
        default=[], description="Every signal the conversation has covered so far, including earlier ones."
    )
    done: bool = Field(description="True when the chat is finished and this reply is the goodbye.")


class DimensionScore(BaseModel):
    """The score for one dimension, with the AI's reason and its evidence."""

    name: str = Field(description="One of the six item names.")
    score: int = Field(ge=0, le=5, description="0 = no sign of it, 5 = very strong.")
    reason: str = Field(description="One short sentence explaining the score.")
    quote: str = Field(description="Exact words copied from one lead message, or empty if none.")
    # Filled in by our own code (not the AI) after checking the quote is real.
    quote_verified: bool = False


class ScoreResult(BaseModel):
    """What the AI returns when it scores a conversation."""

    enough_information: bool = Field(description="False if the lead said too little to score fairly.")
    dimensions: list[DimensionScore]


class Brief(BaseModel):
    """The one-page brief the closer reads before the call."""

    summary_lines: list[str] = Field(description="Exactly three short lines summarising the lead.")
    key_quotes: list[str] = Field(description="Up to four exact quotes from the lead.")
    unknowns: list[str] = Field(description="What the closer still does not know.")
    opening_line: str = Field(description="A suggested first sentence for the call.")


class Lead(BaseModel):
    """One lead: who they are, their chat, and (when ready) the score, brief and call outcome."""

    id: int | None = None  # the row number in the database (None until first saved)
    token: str  # the random code in this lead's personal chat link
    name: str
    created_at: str  # when they opened the chat, "YYYY-MM-DD HH:MM"
    source: str  # which AI ran the chat, for example "gemini-3.6-flash" or "practice"
    call_time: str  # when the sales call is booked, "YYYY-MM-DD HH:MM"
    messages: list[Message]
    chat_done: bool = False
    score: ScoreResult | None = None
    brief: Brief | None = None
    # pending = no result recorded yet; the other three are set by the closer after the call
    outcome: Literal["pending", "closed", "not_closed", "no_show"] = "pending"
    is_sample: bool = False  # True for the invented sample leads that fill the dashboards
    email: str = ""  # given on the welcome step; the booking confirmation goes here
    signals_known: list[str] = []  # the signals covered so far, so the progress bar survives a refresh
    qualified: bool | None = None  # None until scored; set by engine.qualifies, never by the AI
    booking_ref: str = ""  # the id the booking provider gave the call ("sim-..." when simulated)
