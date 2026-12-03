"""Shared screen pieces: the Sunsettr look, the lead's phone, tiles, charts and lead rows.

Pages use these for anything that repeats (contract.md, section 6). How each piece looks is
written down in DESIGN.md; the container keys styled here are listed there too.
"""

import html
import re
from datetime import date, datetime
from typing import Literal

import altair as alt
import pandas as pd
import streamlit as st

import engine
import llm
import metrics
import storage
from models import JOURNEY, OUTCOME_LABELS, Lead, Message, Offer, ScoreResult

# ---------- Tokens (DESIGN.md, "Colors"; the theme half lives in .streamlit/config.toml) ----------

INK = "#24201e"        # text, buttons, borders
INK_2 = "#565049"      # secondary text
MUTED = "#6a665f"      # captions, axis labels
FAINT = "#8f877b"      # outlines of things not reached yet (3.5:1 on cream)
RULE = "#ded8cc"       # hairlines, gridlines, empty tracks
PANEL = "#f1ece2"      # quiet panels, the AI's chat bubble
WARM = "#faf4e8"       # sidebar, info surfaces
CREAM = "#fffdf7"      # the page
SCREEN = "#ffffff"     # the phone's screen: a different world from the page
PINK = "#f5469d"       # the signature: journey track, the one thing a chart is about, lead progress
BERRY = "#b73073"      # text-safe pink: links, "down" changes
PINK_TINT = "#fbe3ee"  # selected rows
ORANGE = "#f69d37"     # the wordmark only
EMBER = "#b8651f"      # the one chart series hue (validated with PINK on cream)
GREEN = "#1a6b43"      # "up" changes and good status text

BRAND_CSS = f"""<style>
  /* ---- Type and browser surfaces ---- */
  h1, h2, h3 {{ letter-spacing: -0.035em; text-wrap: balance; }}
  h4, h5, h6 {{ letter-spacing: -0.015em; }}
  ::selection {{ background: {PINK_TINT}; color: {INK}; }}
  :focus-visible {{ outline: 2px solid {INK} !important; outline-offset: 2px; }}
  blockquote {{ border-left: 2px solid {RULE} !important; color: {INK_2}; }}
  .wordmark {{ font-weight: 850; letter-spacing: -0.06em; font-size: 1.6rem; line-height: 1; }}
  .eyebrow {{ font-size: 0.8125rem; font-weight: 600; color: {MUTED}; margin: 0; letter-spacing: 0; }}
  .muted {{ color: {MUTED}; }}
  .empty {{ color: {INK_2}; background: {WARM}; padding: 14px 16px; font-size: 0.9375rem; }}
  .empty strong {{ display: block; color: {INK}; margin-bottom: 2px; }}
  .vg-tooltip {{ font-family: 'DM Sans', sans-serif !important; background: {INK} !important;
                color: {CREAM} !important; border: 0 !important; border-radius: 0 !important;
                padding: 6px 10px !important; font-size: 0.8125rem !important; }}
  .vg-tooltip td.key {{ color: #cfc8bc !important; }}

  /* ---- Bars: score bars in ink; the lead's progress bar in pink ---- */
  .bar {{ background: {RULE}; height: 6px; width: 100%; }}
  .bar > div {{ background: {INK}; height: 6px; }}
  .bar-label {{ font-size: 0.875rem; margin: 0 0 4px 0; }}
  .lead-progress {{ display: flex; align-items: center; gap: 10px; }}
  .lp-track {{ flex: 1; background: {RULE}; height: 6px; border-radius: 3px; overflow: hidden; }}
  .lp-fill {{ background: {PINK}; height: 6px; border-radius: 3px; transition: width 220ms cubic-bezier(.16,1,.3,1); }}
  .lp-label {{ font-size: 0.8125rem; color: {INK_2}; white-space: nowrap; font-weight: 600; }}

  /* ---- The journey track: the one signature ---- */
  .journey {{ display: block; }}
  .journey ol {{ display: flex; list-style: none; margin: 0; padding: 0; }}
  .journey li {{ flex: 1; position: relative; display: flex; flex-direction: column; align-items: center;
                gap: 6px; margin: 0; padding: 0; min-width: 0; }}
  .journey li + li::before {{ content: ""; position: absolute; top: 5px; right: 50%; width: 100%; height: 2px;
                             background: {RULE}; }}
  .journey li.on + li.on::before {{ background: {PINK}; }}
  .journey .dot {{ width: 12px; height: 12px; border-radius: 50%; background: {CREAM};
                  border: 1.5px solid {FAINT}; position: relative; z-index: 1; box-sizing: border-box; }}
  .journey li.on .dot {{ background: {PINK}; border-color: {PINK}; }}
  .journey li.now .dot {{ box-shadow: 0 0 0 3px {CREAM}, 0 0 0 4.5px {PINK}; }}
  .journey .jname {{ font-size: 0.6875rem; color: {MUTED}; white-space: nowrap; }}
  .journey li.now .jname {{ color: {INK}; font-weight: 700; }}
  .journey-compact {{ display: inline-flex; align-items: center; gap: 8px; font-size: 0.8125rem; color: {INK_2}; }}
  .journey-compact .jdots {{ display: inline-flex; gap: 3px; }}
  .journey-compact i {{ width: 8px; height: 8px; border-radius: 50%; border: 1.5px solid {FAINT};
                       box-sizing: border-box; display: inline-block; }}
  .journey-compact i.on {{ background: {PINK}; border-color: {PINK}; }}
  @media (max-width: 520px) {{
    .journey .jname {{ display: none; }}
    .journey li.now .jname {{ display: block; }}
  }}

  /* ---- Stat tiles and the hero number ---- */
  .tile {{ border: 1px solid {RULE}; background: {CREAM}; padding: 14px 16px; height: 100%; box-sizing: border-box;
          display: flex; flex-direction: column; gap: 6px; }}
  .tile-label {{ font-size: 0.875rem; font-weight: 600; color: {INK_2}; }}
  .tile-main {{ display: flex; align-items: flex-end; justify-content: space-between; gap: 12px; }}
  .tile-value {{ font-size: 1.875rem; font-weight: 800; letter-spacing: -0.03em; line-height: 1; color: {INK}; }}
  .tile-change {{ font-size: 0.8125rem; display: flex; align-items: center; gap: 4px; color: {MUTED}; }}
  .tile-change.good {{ color: {GREEN}; }}
  .tile-change.bad {{ color: {BERRY}; }}
  .tile-change .vs {{ color: {MUTED}; }}
  .tile-change {{ flex-wrap: wrap; column-gap: 4px; row-gap: 0; }}
  .tile-change span {{ white-space: nowrap; }}
  .tile-change svg {{ flex: none; }}
  .tile.hero {{ border: 0; border-top: 2px solid {INK}; padding: 16px 0 4px; background: transparent; gap: 8px; }}
  .tile.hero .tile-label {{ font-size: 1rem; color: {INK}; font-weight: 700; }}
  .tile.hero .tile-value {{ font-size: 4rem; letter-spacing: -0.045em; }}
  .tile.hero .tile-change {{ font-size: 0.9375rem; }}
  .spark circle.hit {{ fill: transparent; }}
  .spark circle.hit:hover + circle {{ r: 4.5; }}

  /* ---- Rows: a lead, an appointment, a next call ---- */
  [class*="st-key-row_"] {{ border-bottom: 1px solid {RULE}; padding: 10px 8px; gap: 12px; }}
  [class*="st-key-row_sel_"] {{ background: {PINK_TINT}; border-bottom-color: {INK}; }}
  /* The text block takes the free width and may shrink, so a long detail wraps and "Open" stays on the row. */
  [class*="st-key-row_"] > [data-testid="stElementContainer"]:has(.row-main) {{ flex: 1 1 0 !important;
                                                                               min-width: 0 !important; }}
  .row-main {{ display: flex; flex-direction: column; gap: 3px; min-width: 0; }}
  .row-title {{ font-weight: 700; color: {INK}; overflow-wrap: anywhere; }}
  .row-detail {{ font-size: 0.875rem; color: {INK_2}; overflow-wrap: anywhere; }}

  /* ---- Chat bubbles (in the phone and in the lead file) ---- */
  [class*="st-key-bubble_"] {{ border-radius: 18px; padding: 9px 14px; width: fit-content !important;
                               max-width: 85%; gap: 0; }}
  [class*="st-key-bubble_"] p {{ margin: 0; font-size: 0.9375rem; line-height: 1.45; }}
  [class*="st-key-bubble_ai_"] {{ background: {PANEL}; border-bottom-left-radius: 6px; }}
  [class*="st-key-bubble_lead_"] {{ background: {INK}; border-bottom-right-radius: 6px; margin-left: auto; }}
  [class*="st-key-bubble_lead_"] * {{ color: {CREAM} !important; }}

  /* ---- Answer choices: compact rows at the bottom of the phone, then the "Other" box ---- */
  [class*="st-key-answers_"], [class*="st-key-replies_"] {{ gap: 5px; }}
  [class*="st-key-replies_"] button {{ border: 1px solid {RULE}; background: {SCREEN}; min-height: 0;
                                       padding: 5px 12px; justify-content: flex-start; text-align: left; }}
  [class*="st-key-replies_"] button > div {{ justify-content: flex-start; }}
  [class*="st-key-replies_"] button p {{ font-size: 0.875rem; line-height: 1.35; text-align: left; }}
  [class*="st-key-replies_"] button:hover {{ background: {PINK_TINT}; border-color: {INK}; color: {INK}; }}
  [class*="st-key-other_"] [data-testid="stForm"] {{ padding: 0; }}
  [class*="st-key-other_"] input {{ padding-top: 6px; padding-bottom: 6px; font-size: 0.875rem; }}
  [class*="st-key-other_"] button {{ min-height: 0; padding: 5px 12px; }}

  /* ---- The generic social post inside the phone ---- */
  .st-key-post_card {{ border: 1px solid {RULE}; border-radius: 14px; padding: 12px; background: {SCREEN}; gap: 10px; }}
  .st-key-post_card button {{ border-radius: 10px; }}
  .post-head {{ display: flex; align-items: center; gap: 10px; }}
  .post-avatar {{ width: 38px; height: 38px; border-radius: 50%; background: {PANEL}; color: {INK};
                 display: grid; place-items: center; font-weight: 800; font-size: 0.875rem; flex: none; }}
  .post-name {{ font-weight: 700; font-size: 0.9375rem; line-height: 1.2; }}
  .post-meta {{ font-size: 0.75rem; color: {MUTED}; }}
  .post-caption {{ font-size: 0.9375rem; line-height: 1.45; margin: 0; overflow-wrap: anywhere; }}
  .post-preview {{ border-radius: 10px; background: {WARM}; padding: 12px; display: flex; flex-direction: column; gap: 2px; }}
  .post-preview b {{ font-size: 0.9375rem; }}
  .post-preview span {{ font-size: 0.8125rem; color: {INK_2}; }}
  .post-actions {{ display: flex; gap: 18px; color: {INK_2}; font-size: 0.8125rem; align-items: center; }}
  .post-actions span {{ display: inline-flex; gap: 5px; align-items: center; }}

  /* ---- Booking card and the two endings ---- */
  .st-key-booking_card {{ border: 1px solid {INK}; border-radius: 14px; padding: 14px; background: {SCREEN}; gap: 10px; }}
  .st-key-booking_card button {{ border-radius: 999px; }}
  .st-key-booking_card [data-testid="stButton"] button {{ border-radius: 10px; }}
  [class*="st-key-ending_"] {{ border-radius: 14px; padding: 18px 16px; gap: 6px; }}
  .st-key-ending_booked {{ background: {PINK_TINT}; }}
  .st-key-ending_not_fit {{ background: {PANEL}; }}
  .ending-head {{ display: flex; align-items: center; gap: 10px; }}
  .ending-head h3 {{ font-size: 1.25rem; margin: 0; padding: 0; }}
  .ending-body {{ font-size: 0.9375rem; line-height: 1.5; margin: 0; }}
  .ending-detail {{ font-size: 0.8125rem; color: {INK_2}; display: flex; gap: 6px; align-items: flex-start; margin: 4px 0 0; }}
  .ending-detail svg {{ flex: none; margin-top: 2px; }}

  /* ---- Sign-in screen ---- */
  .st-key-sign_in {{ max-width: 440px; margin: 6vh auto 0; border: 1px solid {INK}; background: {CREAM};
                    padding: 32px 28px; gap: 14px; box-shadow: 0 18px 40px -24px rgba(36,32,30,.35); }}
  .st-key-sign_in h1 {{ font-size: 1.75rem; }}
  .st-key-lead_link button {{ text-decoration: underline; text-underline-offset: 3px; color: {BERRY}; }}
  @media (max-width: 480px) {{ .st-key-sign_in {{ padding: 24px 18px; margin-top: 2vh; }} }}

  /* ---- Closer: two-pane Appointments ---- */
  .st-key-appointments_list {{ gap: 0; }}
  .st-key-appointment_detail {{ gap: 14px; }}
  @media (min-width: 900px) {{
    .st-key-appointments_list {{ max-height: calc(100vh - 9rem); overflow-y: auto; padding-right: 4px; }}
    .st-key-appointment_detail {{ border-left: 1px solid {RULE}; padding-left: 28px; }}
  }}

  /* ---- The brief beside its score; stacked (score first) when the space is narrow ---- */
  [class*="st-key-brief_layout"] {{ container-type: inline-size; }}
  @container (max-width: 820px) {{
    [class*="st-key-brief_layout"] [data-testid="stHorizontalBlock"] {{ flex-wrap: wrap; }}
    [class*="st-key-brief_layout"] [data-testid="stColumn"] {{ width: 100% !important; flex: 1 1 100% !important;
                                                    min-width: 100% !important; }}
    [class*="st-key-brief_layout"] [data-testid="stColumn"]:last-child {{ order: -1; }}
  }}

  /* ---- Owner overview grid ---- */
  .st-key-overview_filters {{ padding-bottom: 8px; border-bottom: 1px solid {RULE}; align-items: flex-end; }}
  .st-key-overview_hero {{ margin-bottom: 6px; }}
  .st-key-overview_kpis {{ gap: 10px; }}
  .st-key-overview_kpis > [data-testid="stElementContainer"] {{ flex: 1 1 170px; min-width: 150px; }}
  .st-key-overview_funnel, .st-key-overview_weekly, .st-key-overview_bands,
  .st-key-overview_recent, .st-key-overview_next_calls {{ border-top: 1px solid {INK}; padding-top: 14px; }}
  .st-key-overview_attention {{ background: {WARM}; padding: 16px; gap: 8px; }}
  [class*="st-key-chart_"] {{ gap: 4px; }}
  .chart-takeaway {{ font-size: 1.0625rem; font-weight: 700; letter-spacing: -0.015em; line-height: 1.3;
                    margin: 0; padding: 0; color: {INK}; text-wrap: balance; }}
  /* Streamlit pulls markdown up by 1rem to hide a trailing paragraph margin; these blocks have none. */
  [data-testid="stMarkdownContainer"]:has(.rich),
  [class*="st-key-bubble_"] [data-testid="stMarkdownContainer"] {{ margin-bottom: 0; }}
</style>"""

# The phone: one rule set per key, because the key is the only handle Streamlit gives a container.
PHONE_CSS = """<style>
  .st-key-KEY { width: 100%; max-width: 390px; margin: 8px auto 24px; background: #ffffff;
                border: 10px solid #24201e; border-radius: 46px; padding: 40px 16px 22px;
                min-height: 700px; position: relative; gap: 12px;
                box-shadow: 0 30px 50px -28px rgba(36,32,30,.45), 0 2px 6px rgba(36,32,30,.12); }
  .st-key-KEY::before { content: ""; position: absolute; top: 10px; left: 50%; transform: translateX(-50%);
                        width: 92px; height: 22px; border-radius: 12px; background: #24201e; }
  .st-key-KEY input, .st-key-KEY textarea, .st-key-KEY [data-baseweb="input"],
  .st-key-KEY [data-baseweb="textarea"], .st-key-KEY [data-testid="stChatInput"] > div { border-radius: 12px; }
  .st-key-KEY [data-testid="stButton"] button { border-radius: 12px; }
  /* The screen fills the phone above the footer, and the answer choices sit at its bottom. */
  .st-key-KEY > :has(.st-key-KEY_screen), .st-key-KEY_screen { flex: 1 1 auto; display: flex; flex-direction: column; }
  .st-key-KEY_screen > :has([class*="st-key-answers_"]),
  .st-key-KEY_screen > [class*="st-key-answers_"] { margin-top: auto; }
  @media (max-width: 480px) {
    .st-key-KEY { border-width: 6px; border-radius: 30px; padding: 32px 10px 14px; min-height: 0;
                  margin-top: 0; box-shadow: none; }
    .st-key-KEY::before { top: 7px; width: 70px; height: 16px; }
  }
</style>"""


def brand() -> None:
    """Add the brand styling to the page. Called once at the top of every page by app.py."""
    st.html(BRAND_CSS)


def wordmark() -> None:
    """The Sunsettr wordmark: "sun" in orange, "settr." in pink."""
    st.html(f'<div class="wordmark" role="img" aria-label="Sunsettr"><span style="color:{ORANGE}">sun</span>'
            f'<span style="color:{PINK}">settr.</span></div>')


def eyebrow(text: str) -> None:
    """A small, quiet context label: who is signed in, or the name of a group of rows.

    Not a kicker above a heading (DESIGN.md, "Don'ts"): headings carry their own weight.
    """
    st.html(f'<p class="eyebrow">{html.escape(text)}</p>')


def bar(fraction: float, label: str = "") -> None:
    """A thin square bar (ink on a rule track), used for the six score items."""
    label_html = f'<p class="bar-label">{html.escape(label)}</p>' if label else ""
    width = max(0.0, min(1.0, fraction))
    st.html(f'{label_html}<div class="bar" role="img" aria-label="{width:.0%}"><div style="width:{width:.0%}">'
            f'</div></div>')


def _rich(markup: str) -> None:
    """HTML that carries inline SVG. st.html strips SVG, so this goes through st.markdown instead.

    The markup must start with a block tag and contain no blank lines (so Markdown leaves it alone);
    dollar signs are escaped so Streamlit does not read them as maths.
    """
    st.markdown('<div class="rich">' + markup.replace("$", "&#36;") + "</div>", unsafe_allow_html=True)


def empty_state(title: str, body: str = "") -> None:
    """A quiet panel for "nothing here yet" that says what will appear and when."""
    body_html = f"<span>{html.escape(body)}</span>" if body else ""
    st.html(f'<div class="empty"><strong>{html.escape(title)}</strong>{body_html}</div>')


# ---------- Small formatting helpers ----------

def plain(text: str) -> None:
    """Show text as written. (Streamlit treats $...$ as maths, so dollar signs are escaped.)"""
    st.markdown(text.replace("$", "\\$"))


def percent(rate: float | None) -> str:
    """0.75 becomes "75%"; nothing to measure yet becomes a dash."""
    return "–" if rate is None else f"{rate:.0%}"


def money(amount: float | None) -> str:
    """3000 becomes "$3,000"; 12900 becomes "$12.9K"; nothing becomes a dash."""
    if amount is None:
        return "–"
    if abs(amount) >= 1_000_000:
        return f"${amount / 1_000_000:.1f}M".replace(".0M", "M")
    if abs(amount) >= 10_000:
        return f"${amount / 1_000:.1f}K".replace(".0K", "K")
    return f"${amount:,.0f}"


def format_value(value: float | None, kind: str) -> str:
    """A KPI value as people read it: "rate" as a percent, "money" in dollars, "count" as a whole number."""
    if value is None:
        return "–"
    if kind == "rate":
        return percent(value)
    if kind == "money":
        return money(value)
    return f"{value:,.0f}"


def nice_time(call_time: str) -> str:
    """ "2026-11-17 10:00" becomes "Tue 17 Nov, 10:00"."""
    if not call_time:
        return "No call booked"
    return datetime.strptime(call_time, "%Y-%m-%d %H:%M").strftime("%a %d %b, %H:%M")


def score_label(lead: Lead) -> str:
    """One short line describing a lead's score."""
    if lead.score is None:
        return "Not scored yet" if lead.chat_done else "Chat not finished"
    if not lead.score.enough_information:
        return "Not enough information"
    return f"{engine.total_score(lead.score)} · {engine.band(lead.score)}"


# ---------- Status: always an icon and a word, never colour alone ----------

STATUS = {  # kind -> (badge colour from config.toml, Material icon)
    "good": ("green", ":material/check_circle:"),
    "warning": ("orange", ":material/schedule:"),
    "serious": ("red", ":material/error:"),
    "neutral": ("gray", ":material/remove_circle_outline:"),
    "info": ("blue", ":material/info:"),
}


def status_badge(kind: Literal["good", "warning", "serious", "neutral", "info"], text: str,
                 help: str | None = None) -> None:
    """A small status badge: icon plus word, in the reserved status colours."""
    color, icon = STATUS.get(kind, STATUS["neutral"])
    st.badge(text, icon=icon, color=color, help=help)


def outcome_badge(outcome: str) -> None:
    """The call result as a status badge."""
    kind = {"closed": "good", "not_closed": "neutral", "no_show": "serious"}.get(outcome, "warning")
    status_badge(kind, OUTCOME_LABELS.get(outcome, outcome))


def qualified_badge(qualified: bool | None) -> None:
    """Qualified / Not qualified / Not scored yet, as a status badge."""
    if qualified is None:
        status_badge("neutral", "Not scored yet")
    elif qualified:
        status_badge("good", "Qualified")
    else:
        status_badge("neutral", "Not qualified")


# ---------- Banners ----------

def practice_banner() -> None:
    """Say clearly when answers come from the fixed script instead of the real AI."""
    if not llm.has_api_key():
        st.info("No API key was found, so new AI answers come from a fixed script, not from a real AI.",
                title="Practice mode", icon=":material/science:")


def load_data() -> tuple[list[Lead], list[str]]:
    """The leads and link-click dates the dashboards should show.

    The owner can switch the sample data off in Settings; then only real leads and clicks are returned.
    """
    with_samples = storage.get_setting("show_samples", "yes") == "yes"
    return storage.list_leads(include_samples=with_samples), storage.click_dates(include_samples=with_samples)


def sample_note(leads: list[Lead]) -> None:
    """Mark a dashboard whose numbers include sample data, so nobody takes them for real results."""
    if any(lead.is_sample for lead in leads):
        st.badge("Sample data is on", icon=":material/info:", color="orange",
                 help="These numbers include the built-in sample leads. The owner can turn them off in Settings.")


# ---------- Running AI steps safely ----------

def ask_for_retry(flag: str) -> None:
    """Remember that the user pressed Try again, so the page reruns that AI step."""
    st.session_state[flag] = True


def run_ai_step(label: str, work, retry_flag: str):
    """Run one AI task with an "AI is thinking" spinner.

    Returns the result, or None if the AI failed. On failure it shows an honest
    error and a Try again button. It never crashes and never invents content.
    """
    try:
        with st.spinner(label, show_time=True):
            return work()
    except llm.AIError as error:
        st.error(str(error), title="The AI could not finish this step", icon=":material/error:")
        st.button("Try again", key=f"button_{retry_flag}", icon=":material/refresh:",
                  on_click=ask_for_retry, args=(retry_flag,))
        return None


def generate_missing(lead: Lead, offer: Offer) -> bool:
    """Ask the AI for the score and the brief if this lead does not have them yet, and save them.

    If the lead never went through the gate, it is run on the score (Qualified or not) and saved too.
    """
    if lead.score is None:
        lead.score = engine.score_conversation(offer, lead.messages)
        storage.save_lead(lead)
    if lead.qualified is None:  # the gate is plain code, so it is run here too if it never ran
        lead.qualified = engine.qualifies(lead.score, storage.qualify_threshold())
        storage.save_lead(lead)
    if lead.brief is None:
        lead.brief = engine.write_brief(offer, lead.messages, lead.score)
        storage.save_lead(lead)
    return True


# ---------- Moving between pages ----------

def open_lead(lead_id: int, view: str = "Brief") -> None:
    """Jump to the lead file page for one lead, showing the brief, the score or the chat log."""
    st.session_state.selected_lead = lead_id
    st.session_state.lead_view = view
    st.switch_page("app_pages/lead_file.py")


# ---------- The journey track (the signature) ----------

def journey_label(stage: int) -> str:
    """The journey stage as words, for tables and exports: "Booked (5 of 7)"."""
    stage = max(0, min(len(JOURNEY), int(stage)))
    return f"{JOURNEY[stage - 1]} ({stage} of {len(JOURNEY)})" if stage else f"Not started (0 of {len(JOURNEY)})"


def _journey_html(stage: int, compact: bool) -> str:
    total = len(JOURNEY)
    stage = max(0, min(total, int(stage)))
    current = JOURNEY[stage - 1] if stage else "Not started"
    aria = f"Journey: reached {current}, step {stage} of {total}"
    if compact:
        dots = "".join(f'<i class="{"on" if i < stage else ""}"></i>' for i in range(total))
        return (f'<span class="journey-compact" role="img" aria-label="{aria}">'
                f'<span class="jdots" aria-hidden="true">{dots}</span><span>{current}</span></span>')
    items = []
    for i, name in enumerate(JOURNEY):
        classes = " ".join(c for c in ("on" if i < stage else "", "now" if i == stage - 1 else "") if c)
        items.append(f'<li class="{classes}"><span class="dot"></span><span class="jname">{name}</span></li>')
    return f'<div class="journey" role="img" aria-label="{aria}"><ol aria-hidden="true">{"".join(items)}</ol></div>'


def journey_track(stage: int, compact: bool = False) -> None:
    """The seven dots, Clicked to Closed, filled in pink as far as the lead got.

    The stage name is always written out (under the current dot, or beside the compact dots),
    so the track never relies on colour alone. compact=True is for rows and lists.
    """
    st.html(_journey_html(stage, compact))


# ---------- Stat tiles ----------

_ARROW_UP = ('<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" '
             'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 19V5M5 12l7-7 7 7"/></svg>')
_ARROW_DOWN = ('<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" '
               'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12l7 7 7-7"/></svg>')
_FLAT = ('<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" '
         'stroke-linecap="round" aria-hidden="true"><path d="M5 12h14"/></svg>')


def _change_html(value: float | None, previous: float | None, kind: str, up_is_good: bool = True) -> str:
    if value is None or previous is None:
        return '<div class="tile-change">No earlier period to compare</div>'
    delta = value - previous
    if kind == "rate":
        amount = f"{abs(delta) * 100:.0f} pts"
        flat = round(abs(delta) * 100) == 0
    elif kind == "money":
        amount, flat = money(abs(delta)), abs(delta) < 0.5
    else:
        amount, flat = f"{abs(delta):,.0f}", abs(delta) < 0.5
    if flat:
        return f'<div class="tile-change">{_FLAT}<span>No change</span> <span class="vs">vs last period</span></div>'
    up = delta > 0
    tone = "good" if up == up_is_good else "bad"
    word = "Up" if up else "Down"
    return (f'<div class="tile-change {tone}">{_ARROW_UP if up else _ARROW_DOWN}<span>{word} {amount}</span> '
            f'<span class="vs">vs last period</span></div>')


def _sparkline_svg(history: list[float | None], kind: str, width: int, height: int) -> str:
    """A small trend line, one point per week. A week with nothing to measure (None) is a gap in the line."""
    measured = [value for value in history if value is not None]
    if len(measured) < 2:
        return ""
    pad = 5
    low, high = min(measured), max(measured)
    span = (high - low) or 1
    step = (width - 2 * pad) / (len(history) - 1)
    coords = [None if v is None else
              (pad + i * step, height - pad - ((v - low) / span if high != low else 0.5) * (height - 2 * pad))
              for i, v in enumerate(history)]
    runs, run = [], []
    for point in coords + [None]:  # split the line wherever a week has no value
        if point is None:
            if len(run) > 1:
                runs.append(run)
            run = []
        else:
            run.append(point)
    lines = "".join(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in run)}" fill="none" '
                    f'stroke="{FAINT}" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round"/>'
                    for run in runs)
    last_index = max(i for i, v in enumerate(history) if v is not None)
    marks = []
    for i, (point, v) in enumerate(zip(coords, history)):
        if point is None:
            continue
        x, y = point
        weeks_ago = len(history) - 1 - i
        when = "This week" if weeks_ago == 0 else ("Last week" if weeks_ago == 1 else f"{weeks_ago} weeks ago")
        last = i == last_index
        marks.append(f'<g><title>{when}: {format_value(v, kind)}</title>'
                     f'<circle class="hit" cx="{x:.1f}" cy="{y:.1f}" r="10"/>'
                     f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{4 if last else 2.5}" fill="{EMBER if last else FAINT}" '
                     f'stroke="{CREAM}" stroke-width="2"/></g>')
    label = f"Trend over the last {len(history)} weeks"
    return (f'<svg class="spark" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" '
            f'aria-label="{label}">{lines}{"".join(marks)}</svg>')


def stat_tile(kpi, hero: bool = False) -> None:
    """One headline number: label, value, change vs the previous period, and a weekly sparkline.

    kpi is anything with label, value, previous, kind ("rate" | "count" | "money") and history
    (metrics.Kpi). hero=True draws the single big number a view leads with (one per view).
    Hover a sparkline point for that week's value.
    """
    kind = getattr(kpi, "kind", "count")
    value = getattr(kpi, "value", None)
    spark = _sparkline_svg(list(getattr(kpi, "history", []) or []), kind,
                           *((220, 64) if hero else (96, 34)))
    value_html = (f'<span class="tile-value">{format_value(value, kind)}</span>' if value is not None else
                  '<span class="tile-value">–</span>')
    nothing = '' if value is not None else '<div class="tile-change">Nothing to measure yet</div>'
    change = nothing or _change_html(value, getattr(kpi, "previous", None), kind)
    _rich(f'<div class="tile{" hero" if hero else ""}"><div class="tile-label">{html.escape(kpi.label)}</div>'
            f'<div class="tile-main">{value_html}{spark}</div>{change}</div>')


def kpi_row(kpis: list, key: str = "overview_kpis") -> None:
    """A row of stat tiles that wraps on narrow screens (two per row on a phone)."""
    with st.container(key=key, horizontal=True, wrap=True):
        for kpi in kpis:
            stat_tile(kpi)


# ---------- Charts (dataviz: one axis, hover values, a table view) ----------

def _styled(spec):
    """The house style for every Altair chart: DM Sans, recessive hairline axes, no frame."""
    spec = spec.properties(usermeta={"embedOptions": {"renderer": "svg"}})  # SVG text picks up DM Sans once loaded
    return (spec.configure(font=CHART_FONT, background="transparent", padding={"left": 2, "right": 8, "top": 6,
                                                                               "bottom": 2})
            .configure_view(stroke=None)
            .configure_axis(labelColor=MUTED, titleColor=INK_2, labelFontSize=12, titleFontSize=12,
                            titleFontWeight=600, gridColor=RULE, gridWidth=1, domainColor=RULE, tickColor=RULE,
                            labelPadding=6, labelLimit=240)
            .configure_text(font=CHART_FONT, fontSize=12, color=INK_2))


CHART_FONT = "'DM Sans', 'Source Sans', sans-serif"


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:40] or "chart"


def chart(spec, table, title: str, takeaway: str, key: str | None = None) -> None:
    """An Altair chart with hover values, its one-line takeaway as the heading, and a "Show as table" toggle.

    title says what is plotted (shown under the takeaway); table is the same numbers as a
    DataFrame or a list of dicts, already in words people read.
    """
    key = key or _slug(title)
    with st.container(key=f"chart_{key}"):
        st.html(f'<h4 class="chart-takeaway">{html.escape(takeaway)}</h4>')
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            st.caption(title.replace("$", "\\$"), width="stretch")
            as_table = st.toggle("Show as table", key=f"table_{key}", width="content")
        if as_table:
            st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch")
        else:
            st.altair_chart(_styled(spec), theme=None, width="stretch")


def _get(item, name: str, default=None):
    return item.get(name, default) if isinstance(item, dict) else getattr(item, name, default)


def funnel_chart(stages: list, takeaway: str | None = None, title: str = "People who reached each step",
                 key: str = "funnel") -> None:
    """The funnel as ranked horizontal bars in one hue, with the biggest leak in pink.

    stages: in order, each with name and count (metrics.Stage, or dicts). For metrics.Stage the
    rate and the leak come from metrics (a level with nothing to measure yet shows a dash and is
    never called the leak). For dicts, an optional rate is used, otherwise count / previous count.
    The takeaway defaults to a plain sentence about the biggest leak.
    """
    from_metrics = bool(stages) and all(isinstance(stage, metrics.Stage) for stage in stages)
    rows, leak_index, worst = [], None, None
    for i, stage in enumerate(stages):
        count = int(_get(stage, "count", 0) or 0)
        rate = _get(stage, "rate") if i else None
        if not from_metrics and i and rate is None and rows[-1]["People"]:
            rate = count / rows[-1]["People"]  # dicts without a rate: work it out from the step above
        if not from_metrics and i and rate is not None and (worst is None or rate < worst):
            leak_index, worst = i, rate
        rows.append({"Step": _get(stage, "name", f"Step {i + 1}"), "People": count, "kept": rate})
    if from_metrics:
        # A level nobody could reach yet (rate None) is never the leak: metrics.biggest_leak skips it.
        leak = metrics.biggest_leak(stages)
        if leak is not None:
            leak_index, worst = stages.index(leak), leak.rate
    if not rows or not any(row["People"] for row in rows):
        empty_state("No one has reached the funnel in this period", "Leads appear here once someone taps the link.")
        return
    for i, row in enumerate(rows):
        row["Leak"] = "Biggest drop" if i == leak_index else "Step"
        row["Kept from step above"] = "–" if row["kept"] is None else f"{row['kept']:.0%}"
    if takeaway is None:
        if leak_index is None:
            takeaway = f"{rows[-1]['People']} of {rows[0]['People']} reached the last step"
        else:
            takeaway = (f"Most people are lost between {rows[leak_index - 1]['Step'].lower()} and "
                        f"{rows[leak_index]['Step'].lower()}: {1 - worst:.0%} drop off")
    data = pd.DataFrame(rows)
    order = [row["Step"] for row in rows]
    base = alt.Chart(data).encode(
        y=alt.Y("Step:N", sort=order, title=None, axis=alt.Axis(domain=False, ticks=False, labelColor=INK_2,
                                                               labelFontSize=13)),
        x=alt.X("People:Q", axis=None, scale=alt.Scale(domainMin=0)),
        tooltip=[alt.Tooltip("Step:N"), alt.Tooltip("People:Q", format=","),
                 alt.Tooltip("Kept from step above:N")],
    )
    bars = base.mark_bar(size=20, cornerRadiusEnd=4).encode(
        color=alt.Color("Leak:N", scale=alt.Scale(domain=["Step", "Biggest drop"], range=[EMBER, PINK]), legend=None))
    labels = base.mark_text(align="left", dx=6, fontWeight=600, color=INK).encode(text=alt.Text("People:Q", format=","))
    spec = (bars + labels).properties(height=max(180, 36 * len(rows)), padding={"right": 48})
    table = [{"Step": r["Step"], "People": r["People"], "Kept from step above": r["Kept from step above"]}
             for r in rows]
    chart(spec, table, title, takeaway, key=key)


def _week_label(week) -> str:
    day = week if isinstance(week, date) else date.fromisoformat(str(week)[:10])
    return f"{day:%b} {day.day}"


def weekly_charts(weeks: list[dict], key: str = "weekly") -> None:
    """Week by week, as two small charts on the same weeks (never one chart with two scales).

    weeks: oldest first, each {"week": date, "leads": int, "close_rate": float | None}.
    metrics.weekly rows also work: "started" stands in for leads, closed / showed for close rate.
    """
    rows = []
    for week in weeks:
        leads = week.get("leads", week.get("started", 0)) or 0
        rate = week.get("close_rate")
        if rate is None and week.get("showed"):
            rate = week.get("closed", 0) / week["showed"]
        rows.append({"Week": _week_label(week["week"]), "Leads": int(leads), "Close rate": rate})
    if not rows:
        empty_state("No weeks to show yet")
        return
    order = [row["Week"] for row in rows]
    data = pd.DataFrame(rows)
    left, right = st.columns(2, gap="large")

    with left:
        if len(rows) >= 2:
            last, before = rows[-1]["Leads"], rows[-2]["Leads"]
            trend = "more than" if last > before else "fewer than" if last < before else "the same as"
            takeaway = f"{last} new leads this week, {trend} the {before} the week before"
        else:
            takeaway = f"{rows[-1]['Leads']} new leads this week"
        x = alt.X("Week:N", sort=order, title=None, axis=alt.Axis(labelAngle=0, domainColor=RULE, ticks=False))
        base = alt.Chart(data).encode(x=x)
        columns = base.mark_bar(size=22, cornerRadiusTopLeft=4, cornerRadiusTopRight=4, color=EMBER).encode(
            y=alt.Y("Leads:Q", title=None, axis=alt.Axis(tickMinStep=1, format="d", domain=False, ticks=False,
                                                         tickCount=4)),
            tooltip=[alt.Tooltip("Week:N", title="Week of"), alt.Tooltip("Leads:Q")])
        cap = base.transform_filter(alt.datum.Week == order[-1]).mark_text(dy=-8, fontWeight=600, color=INK).encode(
            y="Leads:Q", text="Leads:Q")
        chart((columns + cap).properties(height=220), [{"Week of": r["Week"], "Leads": r["Leads"]} for r in rows],
              "Leads per week, by the week they opened the chat", takeaway, key=f"{key}_leads")

    with right:
        measured = [row for row in rows if row["Close rate"] is not None]
        if not measured:
            takeaway = "No calls held in these weeks yet"
        elif len(measured) == 1:
            takeaway = f"Close rate was {measured[0]['Close rate']:.0%} in the week of {measured[0]['Week']}"
        else:
            first, last = measured[0]["Close rate"], measured[-1]["Close rate"]
            move = "rose" if last > first else "fell" if last < first else "held"
            takeaway = (f"Close rate {move} from {first:.0%} to {last:.0%}" if move != "held"
                        else f"Close rate held at {last:.0%}")
        hover = alt.selection_point(name=f"{key}_hover", on="pointerover", nearest=True, fields=["Week"],
                                    empty=False, clear="pointerout")
        x = alt.X("Week:N", sort=order, title=None, axis=alt.Axis(labelAngle=0, domainColor=RULE, ticks=False))
        y = alt.Y("Close rate:Q", title=None, scale=alt.Scale(domain=[0, 1]),
                  axis=alt.Axis(format=".0%", tickCount=4, domain=False, ticks=False))
        base = alt.Chart(data).encode(x=x)
        line = base.mark_line(color=EMBER, strokeWidth=2, strokeCap="round", strokeJoin="round").encode(y=y)
        dots = base.mark_point(filled=True, size=90, color=EMBER, stroke=CREAM, strokeWidth=2, opacity=1).encode(
            y=y).transform_filter("isValid(datum['Close rate'])")
        rule = base.mark_rule(color=FAINT, strokeWidth=1).encode(
            opacity=alt.when(hover).then(alt.value(1)).otherwise(alt.value(0)),
            tooltip=[alt.Tooltip("Week:N", title="Week of"),
                     alt.Tooltip("Close rate:Q", format=".0%", title="Close rate")]).add_params(hover)
        table = [{"Week of": r["Week"], "Close rate": percent(r["Close rate"])} for r in rows]
        chart((rule + line + dots).properties(height=220), table,
              "Close rate per week, of leads who showed up for their call", takeaway, key=f"{key}_close")


def score_band_chart(bands: list[dict], key: str = "bands") -> None:
    """Does the score predict sales? Close rate per score band, bands in their natural order,
    with how many leads sit in each band printed beside it, so a thin sample shows.

    bands: metrics.rates_by_band rows ({"band", "leads", "close_rate", optional "calls_held"}).
    """
    rows = []
    for row in bands:
        rate, leads = row.get("close_rate"), int(row.get("leads", 0) or 0)
        rows.append({"Band": f"{row['band']} · {leads} lead{'s' if leads != 1 else ''}", "band": row["band"],
                     "Close rate": rate, "Plot": rate or 0, "Leads": leads,
                     "Calls held": row.get("calls_held"),
                     "Label": f"{rate:.0%}" if rate is not None else "no calls yet"})
    if not rows:
        empty_state("No scored leads yet")
        return
    scored = [r for r in rows if r["band"] in metrics.BANDS[:4]]  # never "Not enough information"
    held = sum((r["Calls held"] if r["Calls held"] is not None else r["Leads"]) for r in scored)
    measured = [r for r in scored if r["Close rate"] is not None]
    if held < 5 or len(measured) < 2:
        takeaway = "Too few calls held yet to tell whether the score predicts sales"
    else:
        top, bottom = measured[0], measured[-1]
        if top["Close rate"] > bottom["Close rate"]:
            takeaway = (f"Higher scores close more often: {top['Close rate']:.0%} for {top['band'].lower()} "
                        f"vs {bottom['Close rate']:.0%} for {bottom['band'].lower()}")
        else:
            takeaway = (f"The score is not predicting sales yet: {top['band'].lower()} closes at "
                        f"{top['Close rate']:.0%}, {bottom['band'].lower()} at {bottom['Close rate']:.0%}")
    order = [r["Band"] for r in rows]
    base = alt.Chart(pd.DataFrame(rows)).encode(
        y=alt.Y("Band:N", sort=order, title=None, axis=alt.Axis(domain=False, ticks=False, labelColor=INK_2,
                                                               labelFontSize=12)),
        x=alt.X("Plot:Q", title=None, scale=alt.Scale(domain=[0, 1]),
                axis=alt.Axis(format=".0%", tickCount=4, domain=False, ticks=False, grid=True)),
        tooltip=[alt.Tooltip("band:N", title="Band"), alt.Tooltip("Leads:Q"),
                 alt.Tooltip("Label:N", title="Close rate")],
    )
    bars = base.mark_bar(size=18, cornerRadiusEnd=4, color=EMBER)
    labels = base.mark_text(align="left", dx=6, fontWeight=600, color=INK).encode(text="Label:N")
    table = [{"Band": r["band"], "Leads": r["Leads"], "Calls held": r["Calls held"] if r["Calls held"] is not None
              else "–", "Close rate": percent(r["Close rate"])} for r in rows]
    chart((bars + labels).properties(height=max(160, 40 * len(rows)), padding={"right": 64}), table,
          "Close rate by score band, of leads who showed up", takeaway, key=key)


# ---------- Rows (owner's recent leads, closer's appointments, next calls) ----------

def lead_row(title: str, detail: str, stage: int, key: str, selected: bool = False,
             action: str = "Open") -> bool:
    """One list row: name, a detail line, the compact journey track, and an action button.

    Returns True when the action is pressed. selected=True tints the row (the closer's chosen lead).
    """
    with st.container(key=f"row_sel_{key}" if selected else f"row_{key}", horizontal=True,
                      vertical_alignment="center"):
        st.html(f'<div class="row-main"><div class="row-title">{html.escape(title)}</div>'
                f'<div class="row-detail">{html.escape(detail)}</div>{_journey_html(stage, True)}</div>',
                width="stretch")
        if selected:
            st.caption("Showing", width="content")
            return False
        return st.button(action, key=f"open_{key}", type="tertiary", icon=":material/arrow_forward:",
                         icon_position="right")


# ---------- The lead's phone ----------

def phone_frame(key: str = "phone"):
    """A container drawn as a phone (about 390px wide, centred). Use it as `with ui.phone_frame("phone"):`.

    On a real phone screen the frame thins out so the content keeps the width.
    """
    st.html(PHONE_CSS.replace("KEY", key))
    return st.container(key=key)


def progress_bar(fraction: float) -> None:
    """The lead's "almost done" bar. It fills as the chat covers what it needs and never names what that is."""
    fraction = max(0.0, min(1.0, float(fraction or 0)))
    words = ("Just getting started" if fraction == 0 else "A few questions in" if fraction < 0.5
             else "More than halfway" if fraction < 0.8 else "Almost done" if fraction < 1 else "All done")
    st.html(f'<div class="lead-progress" role="progressbar" aria-label="Chat progress" aria-valuemin="0" '
            f'aria-valuemax="100" aria-valuenow="{fraction * 100:.0f}" aria-valuetext="{words}">'
            f'<div class="lp-track"><div class="lp-fill" style="width:{fraction:.0%}"></div></div>'
            f'<span class="lp-label">{words}</span></div>')


def _give_answer(answer_key: str, text: str) -> None:
    if text and text.strip():
        st.session_state[answer_key] = text.strip()


def _give_typed_answer(answer_key: str, box_key: str) -> None:
    _give_answer(answer_key, st.session_state.get(box_key, ""))


def answer_choices(options: list[str], key: str, answer_key: str) -> None:
    """The lead's answer to the AI's latest question, multiple-choice style.

    Shows up to three answers to tap, one under the other, and always an "Other" box underneath
    where the lead can type their own answer instead.

    Tapping a choice or pressing Send runs a small function (a "callback") before the page is drawn
    again. It puts the answer in st.session_state[answer_key], so the page can save it and hide the
    choices straight away, instead of leaving them on screen while the AI writes its reply.
    """
    options = [option for option in options if option and option.strip()][:3]
    with st.container(key=f"answers_{key}", gap="small"):
        if options:
            with st.container(key=f"replies_{key}", gap="small"):
                for number, option in enumerate(options):
                    # "$" would start a maths formula in Streamlit's text, so it is escaped.
                    st.button(option.replace("$", "\\$"), key=f"reply_{key}_{number}", width="stretch",
                              on_click=_give_answer, args=(answer_key, option))
        # A form sends the box only when Send (or Enter) is pressed, not on every keystroke.
        with st.container(key=f"other_{key}"), st.form(f"form_{key}", border=False):
            with st.container(horizontal=True, vertical_alignment="center", gap="small"):
                st.text_input("Other", key=f"other_text_{key}", max_chars=500, label_visibility="collapsed",
                              placeholder="Other: type your own answer" if options else "Type your answer")
                st.form_submit_button("Send", key=f"other_send_{key}", icon=":material/send:",
                                      on_click=_give_typed_answer, args=(answer_key, f"other_text_{key}"))


_ICON = {
    "heart": '<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/>',
    "comment": '<path d="M4 5h16v11H9l-5 4z"/>',
    "share": '<path d="M14 5l6 6-6 6M20 11H9a5 5 0 0 0-5 5v2"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.7 2.7L16 10"/>',
    "wave": '<circle cx="12" cy="12" r="9"/><path d="M8.5 14.5c1 1 2.1 1.5 3.5 1.5s2.5-.5 3.5-1.5M9 9.5h.01M15 9.5h.01"/>',
    "mail": '<rect x="3" y="5" width="18" height="14"/><path d="M3 7l9 6 9-6"/>',
}


def _icon(name: str, size: int = 18) -> str:
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            f'{_ICON[name]}</svg>')


def social_post(business_name: str, caption: str, link_label: str = "Take the 2-minute chat",
                key: str = "post") -> bool:
    """The made-up business's social post that opens the simulation (generic, no real platform's look).

    Returns True when the lead taps the link. The page counts the click.
    """
    initials = "".join(word[0] for word in business_name.split()[:2]).upper() or "?"
    caption_html = html.escape(caption).replace("\n", "<br>")
    with st.container(key="post_card"):
        _rich(f'<div class="post-head"><div class="post-avatar" aria-hidden="true">{html.escape(initials)}</div>'
                f'<div><div class="post-name">{html.escape(business_name)}</div>'
                f'<div class="post-meta">2 h · Public</div></div></div>'
                f'<p class="post-caption">{caption_html}</p>'
                f'<div class="post-preview"><b>Is it a fit? Find out in a short chat</b>'
                f'<span>A few questions, then book a call if it makes sense</span></div>')
        tapped = st.button(link_label, key=f"{key}_link", type="primary", width="stretch",
                           icon=":material/chat_bubble:")
        _rich(f'<div class="post-actions"><span>{_icon("heart", 16)} 128</span>'
                f'<span>{_icon("comment", 16)} 14</span><span>{_icon("share", 16)} Share</span></div>')
    return tapped


def booking_card(slots: dict[str, list[str]], key: str = "booking", title: str = "Pick a time for your call"
                 ) -> str | None:
    """Days, then times, then Confirm. Returns "YYYY-MM-DD HH:MM" when the lead confirms, else None.

    slots: {"2026-12-03": ["10:00", "14:00"], ...} from booking.free_slots.
    """
    with st.container(key="booking_card"):
        st.markdown(f"**{title}**")
        days = [day for day, times in slots.items() if times]
        if not days:
            st.caption("No free times in the next few days. The team will email you to find one.")
            return None
        day = st.pills("Day", days, default=days[0], required=True, key=f"{key}_day",
                       format_func=lambda d: datetime.strptime(d, "%Y-%m-%d").strftime("%a %d %b"))
        time = st.pills("Time", slots.get(day or days[0], []), key=f"{key}_time_{day}")
        confirmed = st.button("Confirm call", key=f"{key}_confirm", type="primary", width="stretch",
                              disabled=not time, icon=":material/event_available:")
    return f"{day} {time}" if confirmed and day and time else None


def ending_card(kind: Literal["booked", "not_fit"], title: str, body: str, detail: str = "") -> None:
    """The last screen in the phone: "You're booked" (with the confirmation receipt) or a polite not-a-fit."""
    icon = _icon("check", 26) if kind == "booked" else _icon("wave", 26)
    detail_html = f'<p class="ending-detail">{_icon("mail", 15)} {html.escape(detail)}</p>' if detail else ""
    with st.container(key=f"ending_{kind}"):
        _rich(f'<div class="ending-head">{icon}<h3>{html.escape(title)}</h3></div>'
                f'<p class="ending-body">{html.escape(body)}</p>{detail_html}')


# ---------- Showing a lead's chat, score and brief ----------

def show_chat(messages: list[Message]) -> None:
    """Draw the conversation as bubbles: the AI on the left, the lead on the right."""
    for number, message in enumerate(messages):
        with st.container(key=f"bubble_{message.role}_{number}"):  # the key lets BRAND_CSS style it
            plain(message.text)


def _band_kind(score: ScoreResult) -> str:
    total = engine.total_score(score)
    return "good" if total >= 80 else "info" if total >= 60 else "warning" if total >= 40 else "neutral"


def show_score_header(score: ScoreResult) -> None:
    """The big number, the band (icon and word), and a warning when the lead said too little."""
    label = engine.band(score)
    if not score.enough_information:
        st.metric("Lead score", "No score")
        status_badge("neutral", label)
        st.warning("The lead said too little to score fairly, so no total is shown.", icon=":material/help:")
        return
    st.metric("Lead score", f"{engine.total_score(score)} / 100")
    status_badge(_band_kind(score), label)


def _score_card(dimension) -> None:
    st.markdown(f"**{dimension.name.capitalize()}** · {dimension.score}/5")
    bar(dimension.score / 5)
    plain(dimension.reason)
    if dimension.quote_verified:
        plain(f"> “{dimension.quote}”")
        st.caption(":material/check_circle: Quote found in the lead's messages")
    elif dimension.score > 0:
        st.caption(":material/warning: No verified quote. The AI's quote was not in the lead's "
                   "messages, so it was removed.")
    else:
        st.caption("No evidence in the conversation.")


def show_score_cards(score: ScoreResult) -> None:
    """One card per scored item, three to a row: score, reason and checked quote."""
    items = list(score.dimensions)
    for start in range(0, len(items), 3):
        row = items[start:start + 3]
        for column, dimension in zip(st.columns(3), row):
            with column.container(border=True, height="stretch"):
                _score_card(dimension)


def show_score_compact(score: ScoreResult) -> None:
    """The score in a narrow column: header plus one bar per scored item."""
    show_score_header(score)
    for dimension in score.dimensions:
        bar(dimension.score / 5, f"{dimension.name.capitalize()} · {dimension.score}/5")


def show_brief(lead: Lead, offer: Offer) -> None:
    """The one-page brief on the left and the score beside it.

    In a narrow space (the closer's Appointments pane, a phone) the score moves above the brief,
    so the total is never cut off (the brief_layout rule in BRAND_CSS).
    """
    with st.container(key=f"brief_layout_{lead.id}"):
        _brief_columns(lead, offer)


def _brief_columns(lead: Lead, offer: Offer) -> None:
    left, right = st.columns([2, 1], gap="medium")
    with left.container(border=True):
        st.subheader(f"Pre-call brief: {lead.name}")
        st.caption(f"For {offer.closer_name} · {offer.business_name} · {offer.offer_name}")
        plain("**Summary**\n\n" + "\n".join(f"- {line}" for line in lead.brief.summary_lines))
        plain("**Key quotes from the lead**\n\n" + "\n\n".join(f"> “{quote}”" for quote in lead.brief.key_quotes))
        plain("**Still unknown (ask on the call)**\n\n" + "\n".join(f"- {item}" for item in lead.brief.unknowns))
        st.markdown("**Suggested opening line**")
        st.info(lead.brief.opening_line.replace("$", "\\$"), icon=":material/record_voice_over:")
    with right.container(border=True):
        if lead.score is not None:
            show_score_compact(lead.score)
        else:
            st.caption("Not scored yet.")
