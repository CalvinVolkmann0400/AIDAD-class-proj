"""The lead simulation: what a lead sees, inside a phone on screen. No sign-in.

The steps, in order (docs/overhaul/contract.md, section 8):
  1. A made-up business's social post. Tapping its link counts one click (once per visit).
  2. Welcome: name, email and the privacy note.
  3. The chat with the AI: a progress bar, and for each question a few answers to tap plus an "Other"
     box for typing their own.
  4. When the chat ends: the score, the qualify gate (plain code), and the brief for the closer.
  5. Qualified: pick a time, book it, and see the confirmation.
  6. Not qualified: a polite "not the right fit right now" ending, with no booking.

The lead's code sits in the address bar (?lead=<code>), so a refresh carries on where it was.
"""

import secrets
from datetime import date, datetime

import streamlit as st

import booking
import engine
import llm
import storage
import ui
from models import Lead, Message

offer = storage.load_offer()
token = st.session_state.get("lead_token", "new")
lead = storage.get_lead_by_token(token) if token != "new" else None
if lead is not None:
    st.query_params.from_dict({"lead": lead.token})  # so refreshing the page keeps the same lead

PRIVACY_NOTE = (f"Your answers are saved and shared with {offer.closer_name} to prepare for your call. "
                "This chat is run by an AI service, so please leave out sensitive details such as "
                "health or bank information.")
DEFAULT_POST = (f"Want results from {offer.offer_name}? Tap below for a short chat to see if it's a fit.")


# ---------- What the buttons do ----------

def restart() -> None:
    """The presenter's "Restart simulation": a brand-new visitor, starting at the social post."""
    st.session_state.lead_token = "new"
    for key in ("visit", "suggestions", "receipt", "slot_taken", "answer_given"):
        st.session_state.pop(key, None)
    st.query_params.from_dict({"lead": "new"})


def leave() -> None:
    """Back to the sign-in screen."""
    st.session_state.role = None
    st.session_state.lead_token = "new"
    st.session_state.pop("visit", None)
    st.query_params.clear()


def tap_link() -> None:
    """The lead tapped the post's link: count one click for this visit (a refresh does not count again)."""
    st.session_state.visit = st.session_state.get("visit") or secrets.token_urlsafe(6)
    storage.add_click(visit=st.session_state.visit)  # the top of the owner's funnel
    st.query_params.from_dict({"lead": "new", "v": st.session_state.visit})


def finish(lead: Lead) -> bool:
    """After the last message: score the chat, decide in code whether the lead qualifies, then save."""
    if lead.score is None:
        lead.score = engine.score_conversation(offer, lead.messages)
    lead.qualified = engine.qualifies(lead.score, storage.qualify_threshold())
    storage.save_lead(lead)
    return True


# ---------- The steps inside the phone ----------

def post_step() -> None:
    if ui.social_post(offer.business_name, offer.social_post or DEFAULT_POST, key="post"):
        tap_link()
        st.rerun()


def welcome_step() -> None:
    st.markdown(f"**{offer.business_name}**")
    st.write(f"Our AI assistant has a few short questions so {offer.closer_name} can prepare. "
             "It takes about three minutes.")
    with st.form("welcome", border=False):
        name = st.text_input("Your first and last name", max_chars=60)
        email = st.text_input("Email, for your call confirmation", max_chars=120)
        st.caption(PRIVACY_NOTE)
        started = st.form_submit_button("Start", type="primary", width="stretch")
    if not started:
        return
    if not name.strip():
        st.warning("Please add your name to start.")
        return
    if email.strip() and "@" not in email:
        st.warning("That email address looks incomplete.")
        return
    new = storage.save_lead(Lead(
        token=secrets.token_urlsafe(6),  # a random code that becomes this lead's personal link
        name=name.strip(), email=email.strip(), source=llm.ai_source(), call_time="",
        created_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
        messages=[engine.opening_message(offer, name.strip())],
    ))
    st.session_state.lead_token = new.token
    st.query_params.from_dict({"lead": new.token})
    st.rerun()


def suggestions_for(lead: Lead) -> list[str]:
    """The replies to offer under the AI's latest message (they are kept for this browser tab only)."""
    if len(lead.messages) == 1:
        return engine.OPENING_SUGGESTIONS
    saved = st.session_state.get("suggestions", {})
    return saved.get("options", []) if saved.get("at") == (lead.token, len(lead.messages)) else []


def take_answer(lead: Lead) -> None:
    """Save the answer the lead just tapped or typed (ui.answer_choices left it in session state)."""
    answer = st.session_state.pop("answer_given", None)
    if answer and lead.messages[-1].role == "ai":  # only one answer per question
        lead.messages.append(Message(role="lead", text=answer))
        storage.save_lead(lead)
        st.session_state.retry_chat = True  # tells the code below to ask the AI for a reply


def phone_layout() -> tuple:
    """The two parts of the phone screen during and after the chat: the conversation, then the bottom.

    Every step draws the same two parts in the same order. While the AI works, Streamlit keeps
    showing anything from the previous screen that has not been redrawn yet, so a changing layout
    would leave old answer boxes and messages flickering on screen. The bottom is an st.empty()
    slot: it is cleared the moment the page starts redrawing, so old answer choices never linger.
    """
    return st.container(), st.empty()


def chat_step(lead: Lead) -> None:
    take_answer(lead)  # first, so the answer is saved and its choices are gone before anything is drawn
    conversation, bottom = phone_layout()
    with conversation:
        ui.progress_bar(engine.chat_progress(lead.signals_known))
        ui.show_chat(lead.messages)
        if lead.messages[-1].role == "ai":  # the AI asked something: offer the choices and the "Other" box
            with bottom.container():
                ui.answer_choices(suggestions_for(lead), key=f"s{len(lead.messages)}", answer_key="answer_given")
            return
        if st.session_state.pop("retry_chat", False):
            turn = ui.run_ai_step("AI is thinking…", lambda: engine.next_chat_turn(offer, lead.messages),
                                  "retry_chat")
            if turn:
                lead.messages.append(Message(role="ai", text=turn.reply))
                lead.signals_known, lead.chat_done = turn.signals_known, turn.done
                storage.save_lead(lead)
                st.session_state.suggestions = {"at": (lead.token, len(lead.messages)),
                                                "options": turn.suggested_replies}
                st.rerun()  # redraw with the new message in place
        else:
            st.warning("The assistant has not replied to your last message yet.")
            st.button("Get the reply", key="get_reply", icon=":material/refresh:",
                      on_click=ui.ask_for_retry, args=("retry_chat",))


def booking_step(lead: Lead) -> None:
    provider = booking.get_provider()
    if st.session_state.pop("slot_taken", None):
        st.warning("Someone took that time a moment ago. Please pick another.")
    chosen = ui.booking_card(provider.free_slots(date.today()), key="booking",
                             title=f"Pick a time for your call with {offer.closer_name}")
    st.caption(f"Times are in {storage.CALL_TIMEZONE}.")
    if not chosen:
        return
    try:
        provider.book(lead, chosen)
    except booking.SlotTaken:
        st.session_state.slot_taken = True
        st.rerun()
    st.session_state.receipt = (lead.token, provider.send_confirmation(lead, offer))
    st.rerun()


def ending_step(lead: Lead) -> None:
    first_name = lead.name.split()[0]
    if lead.call_time:
        saved = st.session_state.get("receipt")
        # After a refresh the receipt is rebuilt from the saved lead (the email is not sent again).
        simulated = " (simulated)" if booking.get_provider().name == "Simulated" else ""
        receipt = saved[1] if saved and saved[0] == lead.token else (
            f"Confirmation sent to {lead.email}{simulated}" if lead.email else "")
        ui.ending_card("booked", "You're booked",
                       f"Thanks, {first_name}. {offer.closer_name} will call you on "
                       f"{ui.nice_time(lead.call_time)} ({storage.CALL_TIMEZONE}).", receipt)
    else:
        ui.ending_card("not_fit", "Thanks for chatting",
                       f"Thanks, {first_name}. From your answers, {offer.offer_name} doesn't look like the "
                       "right fit right now, so we won't book a call. We've noted what you shared and wish "
                       "you well.")


def after_chat(lead: Lead) -> None:
    """The chat is over: run the gate, write the brief, then book or end politely."""
    conversation, bottom = phone_layout()  # the same layout as the chat, so nothing jumps or lingers
    with conversation:
        ui.progress_bar(1.0)
        ui.show_chat(lead.messages)
    with bottom.container():
        if lead.score is None or lead.qualified is None:
            if not ui.run_ai_step("Checking your answers…", lambda: finish(lead), "retry_finish"):
                return
        if lead.brief is None and not st.session_state.get(f"brief_tried_{lead.token}"):
            st.session_state[f"brief_tried_{lead.token}"] = True
            try:  # the closer's brief, for every lead; the lead never sees it
                with st.spinner("Saving your answers…"):
                    lead.brief = engine.write_brief(offer, lead.messages, lead.score)
                    storage.save_lead(lead)
            except llm.AIError:
                pass  # the closer and the owner get a "Generate now" button instead
        if lead.qualified and not lead.call_time:
            booking_step(lead)
        else:
            ending_step(lead)


# ---------- The page ----------

ui.practice_banner()
with ui.phone_frame("phone"):
    # The screen comes first and the footer under it, but the footer is drawn before the screen's
    # content. Otherwise it would fade out every time the page waits for the AI.
    screen = st.container(key="phone_screen")
    st.caption("Powered by")
    ui.wordmark()
with screen:
    if lead is None and not st.query_params.get("v"):
        post_step()
    elif lead is None:
        st.session_state.visit = st.query_params["v"]  # the same visit after a refresh
        welcome_step()
    elif not lead.chat_done:
        chat_step(lead)
    else:
        after_chat(lead)

with st.container(horizontal=True, horizontal_alignment="center"):
    st.button("Restart simulation", key="restart_simulation", type="tertiary", icon=":material/restart_alt:",
              on_click=restart, help="Start again as a new visitor, from the social post.")
    st.button("Sign in", key="leave_simulation", type="tertiary", icon=":material/login:", on_click=leave,
              help="Back to the sign-in screen for the owner and the closer.")
