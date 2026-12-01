# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **The owner** of a small coaching or service business that sells a high-ticket offer through social posts. Wants a bird's-eye view: how many people clicked, chatted, qualified, booked, showed up and bought, and where they are lost.
- **The closer** who takes the sales calls. Wants the day's upcoming calls and, for each person, a one-page brief, the score and the chat, then records the result after the call.
- **The lead**: someone who tapped the business's social post. Never signs in. Chats with an AI assistant, then either books a call or is told politely that it isn't the right fit right now.
- **The class** watching the demo (the real audience for this build): a presenter signs in and out to switch views.

## Product Purpose

Sunsettr is an AI setter. It chats with a lead from a social post, covers five signals (financial readiness, decision-making ability, intent, timing, urgency), scores six items (those five plus fit with the offer), decides in code whether the lead qualifies, books qualified leads onto the closer's calendar, and writes the closer a brief for every finished chat. Success for the demo: the class follows one lead from a social post to a booked call, then sees that lead appear in the closer's appointments and in the owner's numbers.

## Positioning

The score is checked, not trusted: every quote the AI cites is verified against the lead's own words, arithmetic and the qualify decision are plain code, and the owner can see whether higher scores actually close more often.

## Operating Context

- Three views. **Lead simulation** (no sign-in): a phone on screen that opens on a made-up business's social post, then the chat, then booking or a polite ending. **Closer**: one Appointments page (calls by day on the left, the chosen person's brief, score and chat on the right; Past calls beside it). **Owner**: Overview, All leads, Lead file, Offer, Settings.
- Sign-in screen with two demo accounts (owner, closer) until Google sign-in is configured; "See it as a lead" opens the simulation. Signing out returns to it. No role toggle.
- Shown on a projector and a laptop in class; the lead view must also work on a real phone.
- Practice mode (no API key) runs a fixed script and says so on screen. Sample data fills the dashboards and is labelled as sample data.

## Capabilities and Constraints

- Stack is fixed: Python + Streamlit for every screen (AGENTS.md). Design goes through `.streamlit/config.toml`, Streamlit components and the CSS/HTML Streamlit allows.
- Calendar and email are simulated until Calvin's Google Calendar and Gmail code plugs into `booking.py`. Hosting is Calvin's.
- The lead's progress bar never names the signals. The chat never asks about income, savings or debt.

## Brand Commitments

Sunsettr: cream paper, ink text and ink buttons, pink and orange accents, DM Sans with heavy tight headings, square corners, matching the class deck (plan D5). The made-up business inside the phone (Maya Coaching in `offer.json`) is generic and carries no real social platform's branding (D7).

## Evidence on Hand

- `offer.json`: the demo business and offer. `sample_data.json`: invented sample leads, always labelled as sample data.
- No real customers, testimonials or results exist; nothing on screen may suggest otherwise.

## Product Principles

1. A working tool first: each view answers its user's question in the first screen.
2. Honest numbers: small samples are visible, sample data is labelled, the AI's quotes are checked.
3. Code decides, the AI suggests: qualify, totals and bands are computed, never generated.
4. One story across views: the journey track shows the same lead's progress everywhere.

## Accessibility & Inclusion

Status and chart meaning are never colour alone (icon plus word, labels, table views). Text meets 4.5:1 on its surface.
