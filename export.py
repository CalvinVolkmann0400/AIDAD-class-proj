"""Getting data out of the app: a lead's brief as a text file, and all leads as a spreadsheet file.

Both functions only build text. The pages hand that text to a download button.
"""

import csv
import io

import engine
from models import DIMENSIONS, Lead, Offer

OUTCOMES = {"pending": "No result yet", "closed": "Showed and closed",
            "not_closed": "Showed, did not close", "no_show": "No-show"}


def brief_as_text(lead: Lead, offer: Offer) -> str:
    """The pre-call brief as plain text, ready to print or paste into an email."""
    lines = [
        f"PRE-CALL BRIEF: {lead.name}",
        f"For {offer.closer_name}, {offer.business_name} ({offer.offer_name})",
        f"Call: {lead.call_time or 'not booked yet'}",
        "",
    ]
    if lead.score:
        total = f"{engine.total_score(lead.score)} / 100" if lead.score.enough_information else "no score"
        lines += [f"LEAD SCORE: {total} ({engine.band(lead.score)})"]
        if lead.qualified is not None:
            lines += [f"QUALIFIED TO BOOK: {'yes' if lead.qualified else 'no'}"]
        lines += [f"  {d.name.capitalize()}: {d.score}/5. {d.reason}" for d in lead.score.dimensions]
        lines += [""]
    if lead.brief:
        lines += ["SUMMARY"] + [f"  - {line}" for line in lead.brief.summary_lines] + [""]
        lines += ["KEY QUOTES FROM THE LEAD"] + [f'  "{quote}"' for quote in lead.brief.key_quotes] + [""]
        lines += ["STILL UNKNOWN (ASK ON THE CALL)"] + [f"  - {item}" for item in lead.brief.unknowns] + [""]
        lines += ["SUGGESTED OPENING LINE", f"  {lead.brief.opening_line}", ""]
    return "\n".join(lines)


def leads_as_csv(leads: list[Lead]) -> str:
    """Every lead as one row of a CSV file, which opens in Excel or Google Sheets."""
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["Lead", "Email", "Opened the chat", "Messages from lead", "Chat finished", "Score (0-100)",
                     "Band", "Qualified"] + [name.capitalize() for name in DIMENSIONS]
                    + ["Call time", "Call result", "Sample data"])
    for lead in leads:
        scored = lead.score is not None
        enough = scored and lead.score.enough_information
        writer.writerow(
            [lead.name, lead.email, lead.created_at, sum(m.role == "lead" for m in lead.messages),
             "yes" if lead.chat_done else "no",
             engine.total_score(lead.score) if enough else "",
             engine.band(lead.score) if scored else "",
             {True: "yes", False: "no", None: ""}[lead.qualified]]
            + ([d.score for d in lead.score.dimensions] if scored else [""] * len(DIMENSIONS))
            + [lead.call_time, OUTCOMES[lead.outcome] if lead.call_time else "", "yes" if lead.is_sample else "no"]
        )
    return output.getvalue()
