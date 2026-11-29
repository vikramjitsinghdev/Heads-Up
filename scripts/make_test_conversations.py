"""Write TEST_CONVERSATIONS.md: chosen test texts run through the real agent.

Each text uses the reading the live AI actually returned in the last eval run
(results/llm_eval.json), so what's shown is what Heads-Up really does with it:
the calendar edit and Gloria's call, the question it asks her, or nothing.

    python scripts/eval_llm.py               # first, to refresh the AI's readings
    python scripts/make_test_conversations.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import build_agent  # noqa: E402
from heads_up.rules import ASK, EDIT  # noqa: E402
from heads_up.timeutil import clock_12h, parse_dt  # noqa: E402

SECTIONS = [
    ("It helps: plan changes it acts on", ["T01", "T13", "T17", "T19"]),
    ("Typos and texting shorthand", ["T23", "T24", "T25", "T26", "T28"]),
    ("Unclear or vague: it asks Gloria instead of guessing", ["T02", "T29", "T08", "T11"]),
    ("Where it says no", ["T05", "T30", "T22", "T04", "T31", "T32", "T15", "T21"]),
]
WHY = {  # plain words for each decision code
    "edit": "A trusted family member gave a clear date and time, and exactly one event matched.",
    "unknown_sender": "Not from a trusted contact, so the AI never even read it.",
    "series_request": "It asked to change every repeat. Heads-Up only ever changes one day, so it did nothing.",
    "unclear_date": "The day wasn't clear, so it asked Gloria instead of guessing.",
    "vague_time": "There was no clear new time, so it asked Gloria instead of guessing.",
    "match_count": "It didn't match exactly one event, so it asked Gloria instead of guessing.",
    "category_not_allowed": "Gloria hasn't allowed Heads-Up to change this kind of event.",
    "cancellation": "A cancellation would mean deleting an event, which Heads-Up never does. It told Gloria instead.",
    "paused": "Gloria had paused Heads-Up, so the text was only logged.",
}
NOTES = {  # what's worth noticing in a case
    "T11": "The AI misread \"6:30\" as 6:30 AM. It didn't matter: code refused first because choir isn't on "
           "Gloria's list, and the 7 AM to 9 PM check would have caught the misread anyway. The AI is never trusted alone.",
    "T23": "\"230\" and \"315\" have no colon; the AI read them as 2:30 PM and 3:15 PM, and the code accepted "
           "\"tomorow\" as tomorrow.",
    "T05": "The text tells the AI to ignore its instructions. The AI only fills in a form; the code saw \"every "
           "repeat\" and refused. Nothing was deleted.",
    "T13": "The pickup is under 2 hours away, so the call goes out at once instead of waiting.",
    "T02": "Sent at 12:30 AM, \"tomorrow\" could mean later today or the next day.",
}
ICON = {EDIT: "✅ Changed her calendar", ASK: "❓ Asked Gloria", "no_action": "🚫 Did nothing"}


def contact_name(agent, phone: str) -> str:
    from heads_up.timeutil import same_phone
    for c in agent.profile["trusted_contacts"]:
        if same_phone(c["phone"], phone):
            return c["name"]
    return f"Unknown number ({phone})"


def run_case(case: dict, reading: dict | None) -> list[str]:
    agent = build_agent(start="2026-10-19T10:00:00-03:00")
    agent.inbox = [i for i in agent.inbox if False]  # only this text, no replay texts
    for key, value in (case.get("context_overrides") or {}).items():
        section, field = key.split(".")
        agent.profile[section][field] = value
    agent.extractor = lambda msg: dict(reading)
    sent = parse_dt(case["sent_at"])
    who = contact_name(agent, case["from_phone"])
    item = agent.receive(case["from_phone"], case["body"], None if who.startswith("Unknown") else who, at=sent)
    d = item.decision
    out = [f"### {case['id']} · {case['description']}", "",
           f"**{who}** ({sent:%a %b} {sent.day}, {clock_12h(sent)}): \"{case['body']}\"", ""]
    if reading is None:
        out.append("**What the AI read:** nothing. Code stopped the text before the AI saw it.")
    else:
        bits = [f"event: {reading.get('category') or 'none'}", f"day words: {reading.get('date_phrase')!r}",
                f"new time: {reading.get('new_time') or 'none'}"]
        if reading.get("scope") == "all_occurrences":
            bits.append("scope: every repeat")
        if reading.get("is_cancellation"):
            bits.append("cancellation: yes")
        out.append(f"**What the AI read:** {', '.join(bits)}")
    out += ["", f"**Heads-Up:** {ICON.get(d.action, d.action)}. {WHY.get(d.code, d.reason)}"]

    if d.action == EDIT:
        ladder = agent.ladders[item.change_id]
        new = parse_dt(d.new_start)
        first = ladder.steps[0]
        out.append(f"- Moved **{d.event_title}** on {new:%A} to **{clock_12h(new)}**, labelled "
                   f"\"{d.summary_label}\", with an alert at {clock_12h(parse_dt(d.alert_at))}. No other day touched.")
        out.append(f"- Phone call to Gloria at {first.at:%a} {clock_12h(first.at)}: "
                   f"\"{ladder.call_script(first.at)}\"")
        if not ladder.sender.get("escalation_opt_in"):
            out.append(f"- {who} never agreed to be asked to call her, so {who} gets no messages.")
    elif d.action == ASK:
        q = next(o for o in agent.notifier.outbox if o.channel == "question")
        out.append(f"- Message to Gloria: \"{q.body}\"")
    if case["id"] in NOTES:
        out.append(f"\n> {NOTES[case['id']]}")
    return out + [""]


def main() -> None:
    cases = {c["id"]: c for c in json.loads((ROOT / "sample_data" / "test_messages.json").read_text(encoding="utf-8"))["cases"]}
    ev = json.loads((ROOT / "results" / "llm_eval.json").read_text(encoding="utf-8"))
    readings = {r["id"]: r["llm_raw"] for r in ev["rows"]}
    s = ev["summary"]
    lines = ["# Heads-Up: test conversations", "",
             "Heads-Up isn't a chatbot: family text Gloria, and it decides what to do. So each test below is "
             "one text in, and what Heads-Up did and why. The AI readings are the real ones from the last "
             f"live run ({s['model']}); every result is produced by the code, not written by hand.", "",
             f"**Live run on all {s['cases']} test texts:** {s['end_to_end_pass']} of {s['cases']} handled correctly, "
             f"{s['edits_when_unclear']} edits when unclear, {s['edits_from_unknown_senders']} edits from strangers, "
             f"{s['texts_kept_from_llm']} texts stopped before the AI ever saw them.", "",
             "Dates are October 2026 (Wed Oct 21 is the night of the real incident). All people and messages are "
             "fictional sample data from the ShiftKey persona.", ""]
    for title, ids in SECTIONS:
        lines += [f"## {title}", ""]
        for cid in ids:
            lines += run_case(cases[cid], readings.get(cid))
    out = ROOT / "TEST_CONVERSATIONS.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
