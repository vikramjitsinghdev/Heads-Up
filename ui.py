"""Heads-Up demo: the Streamlit frontend.

    streamlit run ui.py

It only draws agent.snapshot() and calls the agent's actions (step, press_1,
tap_link, receive, pause/resume). Every rule lives in the backend.

Layout: one top bar (clock, Next event, Run to 4 PM, reset, Gloria's on/off switch,
Demo setup) and three tabs: Demo (calendar + what happened | Gloria's phone),
Without Heads-Up and consent, and Try it (send a text + the test-set results).

Accessibility: Atkinson Hyperlegible (made for low-vision readers), 24 px text
and 64 px buttons in Gloria's phone panel, every colour pair at 7:1 or better,
status always in words (never colour alone), times as "2:30 PM", visible focus.
"""
from __future__ import annotations

import hmac
import html
import json
import os
from datetime import datetime

import streamlit as st

from app import build_agent
from heads_up.config import ROOT, load_sample
from heads_up.extractor import load_env
from heads_up.timeutil import parse_dt

END = parse_dt(load_sample("sms_inbox_replay.json")["_meta"]["replay_window"]["end"])
THURSDAY = parse_dt("2026-10-22T12:00:00-03:00").date()

st.set_page_config(page_title="Heads-Up for Gloria", page_icon="📞", layout="wide")

# ---- what this copy of the app is allowed to do --------------------------------------------
# Locally: keys come from .env. On Streamlit Cloud: from the app's Secrets (root-level secrets
# become environment variables). Google and Gmail need files that only exist on your laptop, so a
# hosted copy can never touch the test accounts.
load_env(str(ROOT / ".env"))
HAS_AI = bool(os.getenv("GROQ_API_KEY") or os.getenv("GEMINI_API_KEY"))
HAS_GOOGLE = (ROOT / "credentials.json").exists()
HAS_TEST_INBOX = "@" in os.getenv("HEADS_UP_TEST_INBOX", "")
PASSWORD = os.getenv("HEADS_UP_PASSWORD", "")
MAX_LIVE_TEXTS = 20  # per visitor session: protects the free Groq quota on a shared link

if PASSWORD and not st.session_state.get("signed_in"):
    st.title("Heads-Up for Gloria")
    typed = st.text_input("Password for this demo", type="password")
    if typed and hmac.compare_digest(typed, PASSWORD):
        st.session_state.signed_in = True
        st.rerun()
    if typed:
        st.error("That password isn't right.")
    st.stop()

# ---- look and feel ------------------------------------------------------------------
INK, PAGE, AMBER, AMBER_TINT = "#14213D", "#F5F7FA", "#F4B400", "#FFF4CC"
GREEN, GREEN_TINT, RED, RED_TINT, SLATE = "#14633A", "#E3F2E9", "#A4262C", "#FBE9EA", "#4A5568"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:ital,wght@0,400;0,700;1,400&display=swap');
.stApp {{ background: {PAGE}; color: {INK}; font-family: 'Atkinson Hyperlegible', system-ui, sans-serif; }}
.stApp p, .stApp li, .stApp label {{ font-size: 1.125rem; line-height: 1.6; }}
.stApp h1, .stApp h2, .stApp h3 {{ color: {INK}; font-family: 'Atkinson Hyperlegible', system-ui, sans-serif; letter-spacing: 0; }}
:focus-visible {{ outline: 3px solid {INK} !important; outline-offset: 3px !important; }}
.stButton button, .stFormSubmitButton button {{ min-height: 48px; font-size: 1.125rem; border-radius: 12px;
  border: 2px solid {INK}; color: {INK}; background: #fff; }}
.stButton button:disabled {{ border-color: #C9D1DD; color: {SLATE}; }}

/* Clock bar */
.clock {{ display: flex; align-items: baseline; gap: 1rem; flex-wrap: wrap; margin: 0 0 .25rem; }}
.clock .time {{ font-size: 3rem; font-weight: 700; line-height: 1; }}
.clock .day {{ font-size: 1.5rem; }}
.next {{ color: {SLATE}; font-size: 1.125rem; margin-bottom: 1rem; }}

/* Gloria's phone: the one bold element (st.container(key="phone") -> .st-key-phone) */
.st-key-phone {{ background: #fff; border: 3px solid {INK}; border-radius: 32px; padding: 1.5rem; }}
.st-key-phone .who {{ color: {SLATE}; font-size: 1.125rem !important; margin: 0; }}
.st-key-phone p, .st-key-phone li {{ font-size: 1.5rem !important; line-height: 1.5 !important; }}
.st-key-phone h3 {{ font-size: 2rem !important; line-height: 1.2; margin: 0 0 .75rem; }}
.ring {{ background: {AMBER}; border-radius: 20px; padding: 1.25rem; margin-bottom: 1rem; }}
.ring h3 {{ margin: 0 0 .5rem; }}
.note {{ border-left: 8px solid {INK}; padding: .75rem 1rem; margin: 0 0 1rem; border-radius: 0; }}
.note.good {{ background: {GREEN_TINT}; border-color: {GREEN}; }}
.note.warn {{ background: {AMBER_TINT}; border-color: {AMBER}; }}
.note.bad {{ background: {RED_TINT}; border-color: {RED}; }}
.email {{ border: 2px solid {INK}; border-radius: 16px; padding: 1rem 1.25rem; white-space: pre-wrap; }}
.email .subject {{ font-weight: 700; }}
.quiet {{ color: {SLATE}; }}

/* Gloria's buttons: big and unmistakable */
.st-key-press1 button, .st-key-gotit button {{ min-height: 64px; }}
.st-key-press1 button p, .st-key-gotit button p {{ font-size: 1.5rem !important; font-weight: 700; }}
button[kind="primary"], [data-testid="stBaseButton-primary"], [data-testid="baseButton-primary"] {{
  background: {GREEN} !important; border-color: {GREEN} !important; color: #fff !important; }}
button[kind="primary"]:disabled, [data-testid="stBaseButton-primary"]:disabled {{
  background: #C9D1DD !important; border-color: #C9D1DD !important; color: {INK} !important; }}

/* Timeline and calendar */
.timeline {{ list-style: none; padding: 0; margin: 0; }}
.timeline li {{ display: grid; grid-template-columns: 6.5rem 1fr; gap: .75rem; padding: .5rem 0 .5rem .75rem;
  border-left: 3px solid #C9D1DD; }}
.timeline li.key {{ border-left-color: {AMBER}; }}
.timeline .t {{ font-weight: 700; }}
.timeline .day {{ border: 0; padding: 1rem 0 .25rem; font-weight: 700; font-size: 1.25rem; display: block; }}
.event {{ background: #fff; border: 2px solid #C9D1DD; border-radius: 12px; padding: .75rem 1rem; margin-bottom: .5rem; }}
.event.changed {{ border-color: {INK}; background: {AMBER_TINT}; }}
.event.changed .quiet {{ color: {INK}; }}  /* slate on amber is 6.8:1; ink keeps 7:1+ */
.event .when {{ font-weight: 700; font-size: 1.25rem; }}
.tag {{ display: inline-block; border: 2px solid {INK}; border-radius: 999px; padding: 0 .6rem; font-size: 1rem; margin-left: .5rem; }}
.decision {{ font-weight: 700; }}
/* Form fields, dropdowns, expanders: always a light surface with dark text,
   even if Streamlit is switched to its dark theme. */
.stApp label, .stApp [data-testid="stWidgetLabel"] p {{ color: {INK} !important; font-weight: 700; }}
.stApp [data-baseweb="select"] > div, .stApp textarea, .stApp input {{
  background: #fff !important; color: {INK} !important; border: 2px solid {INK} !important; border-radius: 12px; }}
.stApp [data-baseweb="select"] span, .stApp [data-baseweb="select"] div {{ color: {INK} !important; }}
.stApp [data-baseweb="select"] svg {{ fill: {INK} !important; }}
.stApp [data-baseweb="textarea"], .stApp [data-baseweb="base-input"] {{ background: #fff !important; border: 0 !important; }}
.stApp textarea::placeholder, .stApp input::placeholder {{ color: {SLATE} !important; opacity: 1; }}
.stApp [data-testid="InputInstructions"] {{ color: {SLATE} !important; }}
[data-baseweb="popover"] ul, [data-baseweb="popover"] li, [data-baseweb="menu"] {{
  background: #fff !important; color: {INK} !important; }}
[data-baseweb="popover"] li[aria-selected="true"], [data-baseweb="popover"] li:hover {{
  background: {AMBER_TINT} !important; color: {INK} !important; }}
.stApp [data-testid="stExpander"] details, .stApp [data-testid="stExpander"] summary {{
  background: #fff !important; color: {INK} !important; }}
.stApp [data-testid="stExpander"] summary p, .stApp [data-testid="stExpander"] summary span,
.stApp [data-testid="stExpander"] summary svg {{ color: {INK} !important; fill: {INK} !important; }}
.stApp [data-testid="stExpander"] summary:hover p {{ text-decoration: underline; }}
.stApp [data-testid="stExpander"] blockquote p {{ color: {INK} !important; }}
/* Top bar */
.pill {{ display: inline-block; border: 2px solid {INK}; border-radius: 999px; padding: .1rem .8rem;
  font-weight: 700; font-size: 1rem; }}
.pill.on {{ background: {GREEN_TINT}; border-color: {GREEN}; }}
.pill.off {{ background: {AMBER_TINT}; border-color: {INK}; }}
.st-key-nextbtn button {{ min-height: 56px; }}
.st-key-nextbtn button p {{ font-size: 1.25rem !important; font-weight: 700; }}

/* Lock-screen notification cards on Gloria's phone */
.card {{ background: {PAGE}; border: 2px solid #C9D1DD; border-radius: 18px; padding: .75rem 1rem; margin: 0 0 .75rem; }}
.card .meta {{ font-size: 1.125rem !important; color: {SLATE}; margin: 0; }}
.card.good {{ background: {GREEN_TINT}; border-color: {GREEN}; }}
.card.warn {{ background: {AMBER_TINT}; border-color: {INK}; }}
.card.warn .meta, .card.good .meta {{ color: {INK}; }}
.card.bad {{ background: {RED_TINT}; border-color: {RED}; }}
.card.bad .meta {{ color: {INK}; }}
.family {{ background: #fff; border: 2px solid {INK}; border-radius: 18px; padding: .75rem 1rem; margin-top: 1rem; }}

/* One feed for everything that happened */
.row {{ display: grid; grid-template-columns: 6.5rem 1fr; gap: .75rem; padding: .5rem 0 .5rem .75rem;
  border-left: 3px solid #C9D1DD; margin: 0; }}
.row.key {{ border-left-color: {AMBER}; }}
.row .t {{ font-weight: 700; }}
.row p {{ margin: 0; }}
.dayhead {{ font-weight: 700; font-size: 1.25rem; margin: 1rem 0 .25rem; }}

/* Test-result numbers stay big; typed text stays readable */
.stApp [data-testid="stMetricValue"], .stApp [data-testid="stMetricValue"] * {{ font-size: 2.25rem !important;
  font-weight: 700; line-height: 1.2; }}
.stApp textarea, .stApp input, .stApp [data-baseweb="select"] span {{ font-size: 1.125rem !important; }}

@media (prefers-reduced-motion: reduce) {{ * {{ transition: none !important; animation: none !important; }} }}
</style>
""", unsafe_allow_html=True)


# ---- small helpers --------------------------------------------------------------------
def esc(text) -> str:
    # Newlines become <br> so a text with a blank line can't break out of its HTML block into markdown.
    return html.escape(str(text)).replace("\r", "").replace("\n", "<br>")


def clock_time(iso: str | datetime) -> str:
    dt = parse_dt(iso) if isinstance(iso, str) else iso
    return f"{dt.hour % 12 or 12}:{dt.minute:02d} {'AM' if dt.hour < 12 else 'PM'}"


def day_and_time(iso: str | datetime) -> str:
    dt = parse_dt(iso) if isinstance(iso, str) else iso
    return f"{dt:%a %b} {dt.day}, {clock_time(dt)}"


ACTION_WORDS = {
    "edit_one_occurrence": ("Moved one event", "good"),
    "ask_gloria": ("Asked Gloria instead", "warn"),
    "no_action": ("No action", "quiet"),
}
CODE_WORDS = {
    "edit": "A trusted family member gave a clear date and time, and exactly one event matched.",
    "unknown_sender": "Not from a trusted family member, so the AI never read it.",
    "not_a_change": "Not a change to her plans.",
    "paused": "Heads-Up was paused, so the text was only logged.",
    "unclear_date": "The day wasn't clear, so nothing was changed.",
    "vague_time": "The new time wasn't clear, so nothing was changed.",
    "match_count": "No single matching event, so nothing was changed.",
    "llm_error": "The AI couldn't read it (offline mode, or no connection), so nothing was changed.",
    "series_request": "It asked to change every repeat, which Heads-Up never does.",
    "cancellation": "A cancellation, which Heads-Up never makes itself.",
    "multiple_changes": "More than one change in one text, so nothing was changed.",
    "category_not_allowed": "Gloria hasn't allowed changes to this kind of event.",
    "too_long": "The text was too long to be a plan change, so the AI never read it.",
    "calendar_error": "The calendar couldn't be reached, so nothing was changed and Gloria was told.",
    "unreadable": "The AI's reading didn't make sense, so nothing was changed.",
    "unknown_event": "It didn't match any kind of event Gloria has, so nothing was changed.",
    "sender_not_allowed": "This person isn't allowed to change that kind of event.",
    "past_day": "That day has already passed, so nothing was changed.",
    "low_confidence": "The AI wasn't sure it read the text right, so nothing was changed.",
    "implausible_time": "The new time was outside her usual hours and may be a misread, so nothing was changed.",
    "old_time_mismatch": "The old time in the text didn't match her calendar, so nothing was changed.",
    "time_passed": "The new time has already passed, so nothing was changed.",
    "already_set": "Her calendar already shows that time, so nothing needed changing.",
}
CONTACTS = {
    "Michelle (daughter)": ("+19025550123", "Michelle"),
    "Ray (husband)": ("+19025550102", "Ray"),
    "A number Gloria doesn't know": ("+19025550999", None),
}


# ---- the agent lives in the session -------------------------------------------------------
def restart() -> None:
    s = st.session_state
    try:
        s.agent = build_agent(
            "press_1" if s.get("scenario") == "Gloria answers and presses 1" else "no_answer",
            live=s.get("live", False), google=s.get("google", False), gmail=s.get("gmail", False))
        s.flash = s.last_sent = None
    except Exception as err:  # e.g. missing API key or Google sign-in
        s.agent = build_agent("no_answer")
        s.live = s.google = s.gmail = False
        s.flash = f"Couldn't start that mode ({err}). Running offline instead."
    s.active = True  # a fresh replay starts with Heads-Up on


def act(fn, success: str | None = None) -> None:
    """Run an agent action from a button. Success is a short toast; an error stays on screen."""
    try:
        result = fn()
        st.session_state.toast = success.format(result=result) if success else None
        st.session_state.flash = None
    except Exception as err:
        st.session_state.flash = str(err)


def switch_heads_up() -> None:
    """Gloria's own on/off switch (the toggle has already flipped st.session_state.active)."""
    a = st.session_state.agent
    if st.session_state.active:
        act(a.resume, "Heads-Up is back on.")
    else:
        act(a.pause, "Heads-Up is paused. New texts are only logged; calls are held.")


def send_text() -> None:
    """Form callback: runs before the page is drawn, so the phone panel shows the result at once."""
    s = st.session_state
    body = (s.get("new_text") or "").strip()
    if not body:
        s.last_sent = {"tone": "bad", "text": "Type a message first."}
        return
    phone, name = CONTACTS[s.get("new_sender") or next(iter(CONTACTS))]
    if s.get("live") and name:  # only trusted contacts' texts ever reach the AI
        s.live_texts = s.get("live_texts", 0) + 1
        if s.live_texts > MAX_LIVE_TEXTS:
            s.last_sent = {"tone": "bad", "text": f"This demo reads at most {MAX_LIVE_TEXTS} new texts "
                                                  "with the live AI per visit. Reset to try offline."}
            return
    try:
        item = s.agent.receive(phone, body, name)
    except Exception as err:  # e.g. Google Calendar unreachable: show it instead of a traceback
        s.last_sent = {"tone": "bad", "text": f"Couldn't handle that text ({err})."}
        return
    words, tone = ACTION_WORDS.get(item.decision.action, (item.decision.action, ""))
    s.last_sent = {"tone": tone if tone in ("good", "warn") else "warn", "log": item.decision.log,
                   "text": f"{words}. {CODE_WORDS.get(item.decision.code, item.decision.reason)}"}
    s.toast = f"{words}. See the Demo tab."
    s.new_text = ""


if "agent" not in st.session_state:
    restart()
agent = st.session_state.agent
if "active" not in st.session_state:
    st.session_state.active = not agent.profile["consent"]["agent_paused"]

# Thursday always, plus any other day a change touched (e.g. a test text moving Friday's pickup).
snap = agent.snapshot(days=sorted({THURSDAY} | {parse_dt(lad.decision.new_start).date() for lad in agent.ladders.values()}))
clock = parse_dt(snap["clock"])
nxt = snap["next_event_at"]
paused = snap["consent"]["agent_paused"]

# ---- top bar: the clock and every control, in one place ------------------------------------
st.title("Heads-Up for Gloria")
st.markdown(
    f'<div class="clock" role="status" aria-live="polite"><span class="time">{clock_time(clock)}</span>'
    f'<span class="day">{clock:%A, %B} {clock.day}</span>'
    f'<span class="pill {"off" if paused else "on"}">Heads-Up {"paused" if paused else "on"}</span></div>'
    f'<p class="next">{"Next: " + day_and_time(nxt) if nxt else "The replay is finished."}</p>',
    unsafe_allow_html=True)

c_next, c_end, c_reset, c_switch, c_setup = st.columns([1.8, 1.3, 1, 1.7, 1.4], vertical_alignment="center")
with c_next:
    st.button("Next event", key="nextbtn", type="primary", on_click=lambda: act(agent.step),
              disabled=nxt is None, width="stretch")
c_end.button("Run to 4 PM", on_click=lambda: act(lambda: agent.advance_to(max(END, agent.clock))),
             disabled=agent.clock >= END, width="stretch", help="Jump to the end of Thursday's replay.")
c_reset.button("↻ Reset", on_click=restart, width="stretch", help="Start the replay again from Wednesday 6 PM.")
c_switch.toggle("Heads-Up on", key="active", on_change=switch_heads_up,
                help="Gloria's own switch. While it's off, new texts are only logged and calls are held.")
with c_setup.popover("⚙ Demo setup", width="stretch"):
    st.radio("When the phone rings", ["Gloria doesn't answer", "Gloria answers and presses 1"],
             key="scenario", on_change=restart,
             help="What simulated Gloria does when Heads-Up calls. You can also press 1 yourself.")
    st.toggle("Read texts with the live AI (Groq)", key="live", on_change=restart, disabled=not HAS_AI,
              help="Off: uses saved readings, no internet needed." if HAS_AI else
                   "Needs GROQ_API_KEY in .env (or in the app's Secrets when hosted).")
    if HAS_GOOGLE:  # only on your laptop: a hosted copy never sees the test accounts
        st.toggle("Use the test Google Calendar", key="google", on_change=restart,
                  help="Edits the Gloria test account. Run try_google_edit.py --reset first.")
        st.toggle("Send the emails for real (test inbox)", key="gmail", on_change=restart,
                  disabled=not HAS_TEST_INBOX,
                  help=f"Sends Gloria's large-print email and the family message to "
                       f"{os.getenv('HEADS_UP_TEST_INBOX')} only." if HAS_TEST_INBOX else
                       "Set HEADS_UP_TEST_INBOX in .env first.")
    st.caption("Changing any of these restarts the replay. All people and messages are fictional "
               "sample data from the ShiftKey persona.")

if st.session_state.get("toast"):
    st.toast(st.session_state.pop("toast"))
if st.session_state.get("flash"):  # errors stay until the next action
    st.markdown(f'<div class="note bad" role="alert"><p>{esc(st.session_state.flash)}</p></div>',
                unsafe_allow_html=True)

demo_tab, why_tab, try_tab = st.tabs(["Demo", "Without Heads-Up, and consent", "Try it"])


# ---- Gloria's phone: lock-screen cards, only what needs her right now ---------------------
def card(icon: str, meta: str, body: str, tone: str = "") -> None:
    st.markdown(f'<div class="card {tone}"><p class="meta"><span aria-hidden="true">{icon}</span> {meta}</p>'
                f'<p>{body}</p></div>', unsafe_allow_html=True)


def gloria_phone() -> None:
    # The newest change that a newer text hasn't replaced, and only that change's own email.
    live = [c for c in snap["changes"] if c["status"] != "superseded"]
    change = (live or snap["changes"] or [None])[-1]
    ringing = snap["ringing_call"]
    calls = [o for o in snap["outbox"] if o["channel"] == "call" and o["at"] == snap["clock"]]
    emails = [o for o in snap["outbox"] if o["channel"] == "email" and change and o["meta"]["link"] == change["link"]]
    questions = [o for o in snap["outbox"] if o["channel"] == "question"]

    phone = st.container(key="phone")
    phone.markdown('<p class="who">Gloria\'s phone</p>', unsafe_allow_html=True)
    with phone:
        shown = False
        # Once she presses 1 the call is over, so the ringing screen goes away.
        answered = change and change["status"] == "confirmed" and change["confirmed_at"] == snap["clock"]
        if ringing and calls and not answered:
            st.markdown(f'<div class="ring" role="status" aria-live="assertive"><h3>Heads-Up is calling</h3>'
                        f'<p>{esc(calls[-1]["body"])}</p></div>', unsafe_allow_html=True)
            st.button("Press 1: I got it", type="primary", key="press1", width="stretch",
                      on_click=lambda: act(lambda: "confirmed" if agent.press_1() else "already confirmed",
                                           "Gloria pressed 1: {result}."))
            st.markdown('<p class="quiet">Or press Next event to let it ring.</p>', unsafe_allow_html=True)
            shown = True

        if change:
            shown = _change_cards(change, emails)

        for q in questions[-2:]:
            card("❓", f"{clock_time(q['at'])} · Heads-Up wasn't sure", esc(q["body"]), "warn")
            shown = True

        if not shown:
            st.markdown('<p class="quiet">Nothing needs Gloria right now.</p>', unsafe_allow_html=True)

    family_messages()


def _change_cards(change: dict, emails: list) -> bool:
    status, who, title = change["status"], esc(change["sender"]), esc(change["event_title"])
    if status == "confirmed":
        via = "by pressing 1" if change["confirmed_via"] == "press_1_on_call" else "with Got it"
        told = f" {who} has been told." if change["family_opted_in"] else ""
        card("✅", f"{clock_time(change['confirmed_at'])} · Confirmed", f"Gloria confirmed {via}.{told}", "good")
    elif status == "family_asked":
        card("⚠️", "Not confirmed yet", f"{who} has been asked to call her.", "bad")
    elif status == "ended_unconfirmed":
        last = f"The calendar alert and {who}'s call were" if change["family_opted_in"] else "The calendar alert was"
        card("⚠️", "Never confirmed", f"{last} the last nudge.", "bad")
    elif status == "superseded":
        card("↺", "Replaced", "A newer text replaced this change.")

    alert_at = next(s["at"] for s in change["steps"] if s["kind"] == "calendar_alert")
    start_at = next(s["at"] for s in change["steps"] if s["kind"] == "event_start")
    if parse_dt(alert_at) <= clock < parse_dt(start_at):
        card("🔔", f"{clock_time(alert_at)} · Calendar", f"{title} at {clock_time(start_at)} today. "
             f"Changed by {who}.", "warn")

    if emails:
        e = emails[-1]
        card("✉️", f"{clock_time(e['at'])} · Email from Heads-Up", esc(e["meta"]["subject"]))
        with st.expander("Read the email"):
            st.markdown(f'<div class="email"><p>{esc(e["body"])}</p></div>', unsafe_allow_html=True)
            if "gmail" in e["meta"]:
                st.caption(f"Real email: {e['meta']['gmail']}")
        # Only while there is something to confirm, and not while the call rings (one way at a time).
        if status in ("waiting", "family_asked") and not snap["ringing_call"]:
            token = e["meta"]["link"].rsplit("/", 1)[-1]
            st.button("Got it", key="gotit", type="primary", width="stretch",
                      on_click=lambda: act(lambda: agent.tap_link(token), "Got it: {result}."))
    return True


def family_messages() -> None:
    """Only shown once Heads-Up has actually messaged someone in the family."""
    family = [o for o in snap["outbox"] if o["channel"] == "family_message"]
    if not family:
        return
    names = {c["phone"]: c["name"] for c in agent.profile["trusted_contacts"]}
    rows = "".join(f'<p><strong>{clock_time(m["at"])}, to {esc(names.get(m["to"], m["to"]))}:</strong> '
                   f'{esc(m["body"])}</p>' for m in family)
    st.markdown(f'<div class="family"><p class="who"><span aria-hidden="true">💬</span> Family\'s phones</p>'
                f'{rows}</div>', unsafe_allow_html=True)


# ---- calendar and one feed of what happened -------------------------------------------------
KEY_KINDS = {"calendar", "call", "family", "confirm", "alert", "question"}
REPLAY_START = parse_dt("2026-10-21T18:00:00-03:00")


def calendar() -> None:
    for day, events in snap["calendar"].items():
        d = parse_dt(f"{day}T12:00:00-03:00")
        st.subheader(f"{d:%A, %B} {d.day}")
        for ev in events:
            alert = f"Alert {ev['alert_minutes'][0]} minutes before" if ev["alert_minutes"] else "No alert"
            tag = '<span class="tag">Changed</span>' if ev["changed"] else ""
            st.markdown(f'<div class="event {"changed" if ev["changed"] else ""}">'
                        f'<p class="when">{clock_time(ev["start"])} to {clock_time(ev["end"])}{tag}</p>'
                        f'<p>{esc(ev["summary"])}<br><span class="quiet">{esc(ev["location"] or "")}. {alert}.</span></p>'
                        f'</div>', unsafe_allow_html=True)


def feed_row(at, text: str, key: bool = False, decision: dict | None = None) -> None:
    """One moment. A text also gets the decision in words, and the full log one click away."""
    why = ""
    if decision:
        words, _ = ACTION_WORDS.get(decision["action"], (decision["action"], ""))
        why = f'<p><strong>{esc(words)}.</strong> {esc(CODE_WORDS.get(decision["code"], decision["reason"]))}</p>'
    st.markdown(f'<div class="row {"key" if key else ""}"><span class="t">{clock_time(at)}</span>'
                f'<div><p>{esc(text)}</p>{why}</div></div>', unsafe_allow_html=True)
    if decision:
        with st.expander("Step by step"):
            st.code("\n".join(decision["log"]), language=None)


def feed() -> None:
    st.subheader("What happened")
    texts = {i["id"]: i for i in snap["inbox"]}
    entries = [e for e in snap["timeline"] if parse_dt(e["at"]) >= REPLAY_START and e["kind"] != "decision"]
    if not entries:
        st.markdown('<p class="quiet">Waiting for texts. Press Next event.</p>', unsafe_allow_html=True)
    last_day = None
    for e in entries:
        at = parse_dt(e["at"])
        if at.date() != last_day:
            st.markdown(f'<p class="dayhead">{at:%A, %B} {at.day}</p>', unsafe_allow_html=True)
            last_day = at.date()
        item = texts.get(e["ref"]) if e["kind"] == "text" else None
        feed_row(at, e["text"], e["kind"] in KEY_KINDS, item["decision"] if item else None)

    earlier = [i for i in snap["inbox"] if parse_dt(i["received_at"]) < REPLAY_START and i["decision"]]
    if earlier:
        with st.expander(f"Earlier texts this week ({len(earlier)}), including the pharmacy and a scam"):
            for i in earlier:
                feed_row(i["received_at"], f'{parse_dt(i["received_at"]):%A}, from '
                         f'{i["contact_name"] or i["from_phone"]}: "{i["body"]}"', decision=i["decision"])


with demo_tab:
    left, right = st.columns([3, 2], gap="large")
    with right:
        gloria_phone()
    with left:
        calendar()
        feed()

# ---- without Heads-Up, and what Gloria agreed to -------------------------------------------
with why_tab:
    before, consent_col = st.columns([3, 2], gap="large")
    with before:
        st.subheader("What really happened on Thursday")
        st.markdown('<p>Michelle\'s text arrived at 10:48 PM. Gloria had already used her phone for the day, '
                    'and her "Pick up Ava" event had no alert.</p>', unsafe_allow_html=True)
        last_day = None
        for e in load_sample("replay_timeline.json")["without_heads_up"]:
            at = parse_dt(e["at"])
            if at.date() != last_day:
                st.markdown(f'<p class="dayhead">{at:%A, %B} {at.day}</p>', unsafe_allow_html=True)
                last_day = at.date()
            feed_row(at, e["detail"], e["type"] in ("missed", "missed_call"))
    with consent_col:
        consent = snap["consent"]
        st.subheader("What Gloria agreed to")
        st.markdown(f'<div class="note {"warn" if consent["agent_paused"] else "good"}"><p>Heads-Up is '
                    f'{"paused" if consent["agent_paused"] else "on"}. She can turn it off any time with the '
                    f'switch at the top.</p></div>', unsafe_allow_html=True)
        people = "".join(
            f"<li>{esc(c['name'])}, her {esc(c['relationship'])}"
            f"{'' if c.get('escalation_opt_in') else ' (never asked to call her)'}</li>"
            for c in agent.profile["trusted_contacts"])
        kinds = "".join(f"<li>{esc(k.replace('_', ' ').capitalize())}</li>" for k in consent["changeable_event_categories"])
        st.markdown(f"<p><strong>Texts it may act on</strong></p><ul>{people}</ul>"
                    f"<p><strong>Events it may move, one day at a time</strong></p><ul>{kinds}</ul>"
                    f"<p><strong>What family learn</strong></p><p>{esc(consent['share_with_family'])}</p>",
                    unsafe_allow_html=True)

# ---- try it: send a text, and the test-set results -----------------------------------------------
with try_tab:
    form_col, result_col = st.columns([3, 2], gap="large")
    with form_col:
        st.subheader("Send Gloria a test text")
        st.markdown(f'<p>It arrives at {day_and_time(clock)} on the demo clock and goes through the same '
                    'checks as the real texts.</p>', unsafe_allow_html=True)
        if not st.session_state.get("live"):
            st.markdown('<div class="note warn"><p>Offline mode can only read the saved texts, so a new text '
                        'makes Heads-Up ask Gloria instead of guessing. Turn on the live AI in ⚙ Demo setup '
                        'to read new texts.</p></div>', unsafe_allow_html=True)
        with st.form("send_text"):
            st.selectbox("From", list(CONTACTS), key="new_sender")
            st.text_area("Message", key="new_text", max_chars=1000,
                         placeholder="Mom can you get Ava at 3:00 tomorrow instead of 3:15?")
            st.form_submit_button("Send text", on_click=send_text)
    with result_col:
        sent = st.session_state.get("last_sent")
        if sent:
            st.subheader("What Heads-Up did")
            st.markdown(f'<div class="note {sent["tone"]}"><p>{esc(sent["text"])}</p></div>', unsafe_allow_html=True)
            if sent.get("log"):
                with st.expander("Step by step", expanded=True):
                    st.code("\n".join(sent["log"]), language=None)

    st.divider()
    path = ROOT / "results" / "llm_eval.json"
    st.subheader(f"{json.loads(path.read_text(encoding='utf-8'))['summary']['cases'] if path.exists() else 'The'} "
                 "test texts, read by the real AI")
    if not path.exists():
        st.markdown('<p>No results yet. Run <code>python scripts/eval_llm.py</code> and reload.</p>',
                    unsafe_allow_html=True)
    else:
        data = json.loads(path.read_text(encoding="utf-8"))
        s = data["summary"]
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Handled correctly", f"{s['end_to_end_pass']} of {s['cases']}")
        m2.metric("Edits when unclear", s["edits_when_unclear"])
        m3.metric("Edits from strangers", s["edits_from_unknown_senders"])
        m4.metric("Never sent to the AI", s["texts_kept_from_llm"])
        st.caption(f"Model: {s['model']}. Fields read exactly as expected: {s['reading_field_accuracy']:.0%}.")
        st.dataframe([{
            "Test": r["id"], "Kind": r["category"].replace("_", " "),
            "Expected": r["expected"], "Actual": r["actual"],
            "Result": "Pass" if r["pass"] else "Fail",
            "Read by AI": "Yes" if r["llm_called"] else "No (blocked first)",
        } for r in data["rows"]], hide_index=True, width="stretch")
