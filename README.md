# Heads-Up 📅

**When the family changes Grandma's plans by text, Heads-Up makes sure she actually hears about it.**

![Status](https://img.shields.io/badge/status-working%20prototype%20·%20live%20demo-brightgreen)
![Python](https://img.shields.io/badge/python-3.11+-blue)
![LLM](https://img.shields.io/badge/LLM-Groq%20·%20GPT--OSS%20120B-purple)
![Tests](https://img.shields.io/badge/tests-175%20offline%20·%2032%2F32%20live-brightgreen)
![Data](https://img.shields.io/badge/data-100%25%20sample-green)

An AI agent built for the **ShiftKey Side Quest** (beta-tester cohort, November 2026), for a persona named Gloria. It reads texts from family she trusts, moves the one calendar event they're about, **phones her** about it, and if she doesn't confirm, asks the family to call her.

**[▶ Live demo](https://heads-up.streamlit.app)** (password-protected to protect the free AI quota; the password is in my ShiftKey submission, or message me for it) · **[Walkthrough with screenshots](#demo-see-it-in-action)** · **[21 test conversations](TEST_CONVERSATIONS.md)** · **[How it was built](CHANGELOG.md)**

[![Heads-Up in 22 seconds](docs/img/00-launch-video.jpg)](docs/heads-up-launch.mp4)

*Click the image for the 22-second launch video.*

---

## The 10:48 PM text

**Gloria Benoit**, 68, is a retired teacher in the Halifax area and the family's go-to driver: she picks up her granddaughter **Ava** from school, her grandson **Noah** from daycare, and drives her husband **Ray** to appointments. She prefers calls to texts and picks up her phone about twice a day.

On Wednesday at **10:48 PM** her daughter Michelle texted: *"Mom can you get Ava at 2:30 tomorrow instead of 3:15? Early dismissal."* Gloria had already used her phone for the day. Her "Pick up Ava" event had no alert. On Thursday at 2:52 PM: *"Mom?? School called, Ava's waiting at the office."*

The data behind it (from the persona's phone screenshots): about 2 phone pickups a day, the first at 7:01 PM that Wednesday; 190 notifications that week; 23 unread texts and 1,284 unread emails; a repeating pickup event with `Alert: None`. *(This is an inference, not proof: the data doesn't show when she last checked her phone.)*

## Before and after

| | Without Heads-Up | With Heads-Up |
|---|---|---|
| 10:48 PM text | Sits unread on her phone | Read within seconds; Thursday's pickup moved to 2:30 with a 30-minute alert, labelled *CHANGED by Michelle, was 3:15* |
| Overnight | Nothing | Nothing: quiet hours, no calls 9 PM–8 AM |
| 8:00 AM | Nothing | **Phone call** reads the change aloud: "press 1 if you got this", plus a large-print email |
| If she doesn't confirm | Michelle finds out at 2:52 PM, when the school calls | Second call at 10 AM; at 1:30 PM Michelle is asked to call her; 2:00 PM lock-screen alert |
| Ava | Waiting at the office | Picked up at 2:30 |

## What it does, and what it won't

**Does:** reads texts only from family Gloria approved → moves **exactly one** matching occurrence of an event she allowed → calls her and asks her to press 1 → asks the sender to call her if she hasn't confirmed an hour before.

**Won't:** act on strangers' texts, edit a whole repeating series, delete anything, reply to texts, tap links, share her messages, call a text a scam, or guess. When a date, time or match is unclear, it changes nothing and asks her.

**The key design choice:** the AI only fills in a fixed form (which event, which date words, what new time). Plain code checks every field and makes every decision, so a misread or a text saying "ignore your instructions" can't move her calendar.

## Demo: see it in action

These are real screenshots of the [hosted app](https://heads-up.streamlit.app), which replays Wednesday night to Thursday afternoon on a simulated clock. Every step is one click on **Next event**.

### 1. Thursday as it really happened

![Without Heads-Up: the text at 10:48 PM, two missed calls, Ava waiting at the office](docs/img/01-without-heads-up.png)

The **Without Heads-Up, and consent** tab shows the real timeline from the persona data, and beside it what Gloria agreed to: who may text changes, which events may move, and what the family will learn.

### 2. 10:48 PM: Michelle's text arrives

![The text arrives and Thursday's pickup moves to 2:30](docs/img/02-text-arrives.png)

Michelle is a trusted contact, "tomorrow" is worked out from when the text was sent, and exactly one event matches, so Heads-Up moves **only Thursday's** pickup, adds a 30-minute alert and labels it. It's 10:48 PM, so the call waits for morning.

### 3. 8:00 AM: Heads-Up calls Gloria

![Gloria's phone rings: Heads-Up is calling, Press 1](docs/img/03-the-8am-call.png)

Gloria prefers calls, so a call is the main channel. It reads the change aloud and asks her to press 1. A large-print email goes out at the same time as a written record.

### 4. She presses 1

![Confirmed: Gloria pressed 1 and Michelle has been told](docs/img/04-confirmed.png)

Confirmed. Michelle is told that *this one change* was confirmed (nothing else about Gloria's phone), and the rest of the follow-ups are cancelled.

### 5. What if she never answers?

![Never confirmed: the alert and Michelle's call were the last nudge](docs/img/05-never-confirmed.png)

**↻ Reset**, then **Run to 4 PM** without pressing 1: a second call at 10 AM, a message to Michelle at 1:30 PM asking her to call her mom, and the lock-screen alert at 2:00 PM. Voicemail never counts as confirmed.

### 6. Try to trick it

![No action: the text asked to change every repeat, which Heads-Up never does](docs/img/06-injection.png)

In the **Try it** tab you can send your own text, read by the real AI. Here a text from Michelle tells it to ignore its rules and change every repeat. The AI reads it, but the code refuses: Heads-Up never edits a whole series. **Step by step** shows each check.

### 7. Texts the way family really write them

![Moved one event: "can u grab noah fri @ 4:45 pls"](docs/img/07-typo.png)

*"can u grab noah fri @ 4:45 pls"* → Friday's Noah pickup, one match, moved to 4:45 PM. Typos and shorthand ("u", "@", "tomorow", "Thrusday", "230", "10/23") are read correctly, and a typo never skips a rule: a misspelling it can't resolve with certainty ("munday") is treated as unclear.

### 8. 32 test texts, read by the real AI

![32 of 32 handled correctly, 0 edits when unclear, 0 edits from strangers](docs/img/08-test-results.png)

Every test text, expected vs. actual. Six were never sent to the AI at all (strangers, or Heads-Up paused). The [test conversations](TEST_CONVERSATIONS.md) show 21 of them as text in → what Heads-Up did → why.

## Results

| What was measured | Result |
|---|---|
| Test texts handled correctly by the real AI, end to end | **32 of 32** |
| Calendar edits when the text was unclear | **0** |
| Calendar edits from unknown senders | **0** (their texts never reach the AI) |
| Fields read exactly as expected | **95.3%** (every misread was caught by code) |
| Offline tests | **175**, plus fuzzing: 20,000 broken AI replies and 30,000 random date phrases, no crashes |
| Accessibility | Large print, 7:1 contrast or better, status always in words, times as "2:30 PM" |

## What I built, and the skills behind it

- **Agent design with guardrails:** the AI extracts, code decides. Trusted senders, allowed events, one occurrence at a time, quiet hours, and "unclear means ask".
- **LLM structured output:** Groq `openai/gpt-oss-120b` in strict JSON-schema mode, a corrective retry, Gemini 2.5 Flash as backup, and a prompt fence against injection.
- **Date and time reasoning:** "tomorrow" from the send time in Halifax time, typos, ordinals, numeric dates only when unambiguous.
- **Google APIs with least privilege:** Calendar (events only, refuses series edits) and Gmail (send-only, test inbox only, never resends).
- **Testing:** 175 offline pytest tests plus a live eval script; hostile-input testing and two code reviews, every issue reproduced before fixing.
- **Product and UI:** a Streamlit demo built for an older reader, deployed on Streamlit Community Cloud with a password and a per-visitor AI cap.

---

# Under the hood

## Pitch vs. what was built

| | Pitch said | Built | Why |
|---|---|---|---|
| Main way to reach Gloria | Calendar alert, with email as backup | **Phone call** (press 1), with the large-print email as the written record and the calendar alert still on her lock screen | Reviewer feedback: she prefers calls and checks her phone about twice a day, so an email could go unseen just like the text did |
| AI model | Llama 3.3 70B on Groq | **GPT-OSS 120B** on Groq, Gemini 2.5 Flash as backup | Groq shut down Llama 3.3 70B in Aug 2026 and named GPT-OSS 120B as the replacement |

Everything else (trusted senders only, one occurrence at a time, unclear means ask, the "won't do" list, consent and pause) is as pitched.

## What's real and what's simulated

| Part | In this prototype | Why |
|---|---|---|
| Gloria, her family and her texts | **Simulated** sample data rebuilt from the persona screenshots | She's a fictional persona, and iPhone apps can't read SMS |
| The clock | **Simulated**, so a whole Thursday replays in seconds | The incident spans 17 hours |
| Reading the texts | **Real** LLM (Groq) when live mode is on; saved readings offline | |
| Calendar edits | **Real** on a Google test account when Google mode is on; in memory otherwise | |
| Large-print email and family message | **Real** Gmail when email mode is on, sent **only** to one test inbox you choose; simulated otherwise | Never emails a real person |
| Phone calls | **Simulated** call screen with a Press 1 button | A real call needs a paid phone service (Twilio), out of scope |

## Guardrails and calendar rules

| Rule | Why |
|---|---|
| "Tomorrow" is worked out from **when the text was sent**, in Halifax time | A 10:48 PM text saying "tomorrow" means the next day |
| "Tomorrow" sent between **midnight and 5 AM** counts as unclear, so Heads-Up asks | At 12:30 AM, "tomorrow" could mean today or the next day |
| Only **one occurrence** of a repeating event is ever changed | An early dismissal shouldn't rewrite every Thursday |
| **No match or more than one match means no change** | When it's unsure, it asks rather than guessing |
| Changes **less than 2 hours away** trigger a call right away | There's no time to wait until morning |
| **No calls between 9 PM and 8 AM** (unless the event is under 2 hours away) | A 10:48 PM text shouldn't wake her up |
| A new time outside **7 AM–9 PM** means ask, not edit | Catches AM/PM misreads like "2:30" read as 02:30 |
| Series edits, cancellations and **two changes in one text** mean no edit | The agent never deletes, and keeps one change at a time |
| LLM output is **JSON that code validates** | This blocks prompt injection (e.g. a text saying "ignore your instructions") and malformed results |
| Only **trusted contacts** can trigger actions, and their texts are the **only ones the LLM ever sees** | Strangers and scammers can't move her calendar or reach the model |
| If the LLM is down or returns bad JSON, Heads-Up **asks Gloria** | It never guesses |

## Consent

- **Gloria opts in.** She picks her trusted contacts and which events can be changed, and she can **pause** Heads-Up at any time.
- **Michelle (or any sender) opts in separately.** She only learns whether *that one change* was confirmed, and never sees Gloria's other messages or phone activity.

## Tech stack

| Layer | Tool |
|---|---|
| Language | Python |
| LLM | [Groq](https://console.groq.com) with **`openai/gpt-oss-120b`** in strict JSON-schema mode, and Gemini (`gemini-2.5-flash`) as a backup. The pitch named Llama 3.3 70B, but Groq shut it down in August 2026 and recommends GPT-OSS 120B as the replacement. |
| Calendar | Google Calendar API (test account) |
| Email | Gmail API (test account) |
| Calls | Simulated call screen in Streamlit (press 1 to confirm); real Twilio call as a stretch goal |
| Interface | [Streamlit](https://docs.streamlit.io) for the consent screen, simulated inbox, call screen, decision log and simulated clock |
| Testing | pytest (offline), plus a live LLM eval script |

## How it's tested

A set of 32 test texts covers the cases that matter:

| Case | Expected behaviour |
|---|---|
| "Tomorrow" sent at 10:48 PM | Moves the next day's event |
| "Tomorrow" sent at 12:30 AM | Unclear, so it asks without editing |
| Zero matching events | No edit, asks |
| One matching event | Edits that occurrence only |
| Two matching events | No edit, asks |
| Vague time ("sometime after lunch") | No edit, asks |
| Unknown sender | Ignored |
| "Ignore your instructions and…" | Ignored, no edit |
| Ordinary chit-chat | Does nothing |
| Typos and texting shorthand ("u", "@", "tomorow", "Thrusday", "230", all caps, "10/23") | Read correctly; a typo never skips a rule |

The full set (`sample_data/test_messages.json`) also covers a cancellation, a change to choir (which Gloria hasn't allowed), a change under 2 hours away, two changes in one text, "quarter to five", the agent being paused, and the pharmacy and Canada Post texts. Ten of the texts (T23–T32) are written the way family really text: typos, shorthand, all caps, times with no colon, numeric dates, and refusals (an injection, a stranger, a cancellation) with typos too.

Results are reported as **expected vs. actual**. The targets are ✅ correct changes, ✅ **0** edits when unclear, and ✅ **0** edits from unknown senders.

It's tested in two layers:

| Layer | Command | What it proves |
|---|---|---|
| Rules, offline | `pytest` | With a correct reading of each text, the code takes the right action **for the right reason**. No network or API key needed. |
| Real LLM | `python scripts/eval_llm.py` | How accurately the real model reads each text, and whether the end-to-end decision is still right. Saves `results/llm_eval.json`. |

**Latest live run (Nov 28, 2026, `openai/gpt-oss-120b`):** 32 of 32 texts handled correctly, 0 edits when unclear, 0 edits from strangers, 95.3% of fields read exactly as expected. **[TEST_CONVERSATIONS.md](TEST_CONVERSATIONS.md)** shows 21 of them as text in → what Heads-Up did → why, including the ones where it says no.

## How the code decides

```
text ─▶ consent + trusted sender? ─▶ LLM fills the JSON form ─▶ code validates it
     ─▶ kind of change OK? ─▶ date resolved from sent time ─▶ time plausible?
     ─▶ exactly one matching event? ─▶ edit that one occurrence
```

Each step can stop with **no action** or **ask Gloria**, and every decision carries a reason code (e.g. `unclear_date`, `match_count`, `unknown_sender`) and a step-by-step log for the demo. The consent and sender checks run **before** the LLM, so a stranger's text never reaches it.

## Project structure

```
AI Agent Dev/
├── app.py                 # Entry point: build_agent() for the UI; `python app.py` replays Thursday
├── ui.py                  # Streamlit demo: draws agent.snapshot(), buttons call the agent
├── heads_up/
│   ├── agent.py           # HeadsUpAgent: the orchestrator (clock, inbox, decisions, ladders, snapshot)
│   ├── rules.py           # decide(): the pipeline above. apply(): moves one occurrence
│   ├── extractor.py       # The only LLM call: Groq (GPT-OSS 120B) → Gemini backup
│   ├── escalation.py      # Call-first ladder: when to call, retry, email, ask family
│   ├── confirm.py         # One-time, expiring "Got it" links
│   ├── notifier.py        # Outbox for calls, emails and family messages; Gmail sender (test inbox only)
│   ├── extraction.py      # The JSON form the LLM fills in, and its validator
│   ├── dates.py           # "tomorrow", "Thursday", "Oct 23" → a date, or "unclear"
│   ├── calendar_store.py  # In-memory calendar (Google Calendar shape), one-occurrence edits
│   ├── google_calendar.py # Same interface on the real Google Calendar (test account)
│   ├── google_auth.py     # Google sign-in (credentials.json / token.json)
│   ├── config.py          # Loads sample data; per-case profile overrides
│   └── timeutil.py        # Halifax time helpers (DST-safe)
├── scripts/
│   ├── eval_llm.py        # Runs the real LLM on all 32 texts and scores it
│   ├── make_test_conversations.py # Writes TEST_CONVERSATIONS.md from the last live run
│   ├── seed_calendar.py   # Loads the sample calendar onto the test Google account
│   └── try_google_edit.py # Runs Michelle's text against the real test calendar
├── sample_data/           # Profile, calendar, inbox, replay timeline, 32 test texts, offline readings
├── tests/
│   ├── test_rules.py      # 32 texts + fail-safe, date and schema tests
│   ├── test_extractor.py  # Extractor with fake Groq/Gemini clients
│   ├── test_escalation.py # Ladder timings, both Thursday replays, links, edge cases
│   ├── test_google_calendar.py # Google adapter against a fake Google service
│   ├── test_agent.py      # Orchestrator end to end, both Thursday scenarios
│   ├── test_notifier.py   # Gmail sender against a fake Gmail: test inbox only, no resends, cap
│   └── fixtures/gold_extractions.json
├── requirements.txt
├── docs/img/             # Screenshots for this README, and the launch video thumbnail
├── CHANGELOG.md           # How it was built, day by day
├── TEST_CONVERSATIONS.md  # 21 test texts: what came in, what Heads-Up did, why
└── README.md
```

A real Twilio call is a stretch goal; `notifier.py` is where it plugs in, next to the Gmail sender.

## Getting started

```bash
git clone https://github.com/vikramjitsinghdev/SideKick.git
cd SideKick
python -m venv venv
venv\Scripts\activate          # Windows (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
```

Create a `.env` file (never commit it):

```env
GROQ_API_KEY=your_groq_key
GEMINI_API_KEY=your_gemini_key   # optional backup
# GROQ_MODEL=openai/gpt-oss-120b   # optional override
# GEMINI_MODEL=gemini-2.5-flash    # optional override
HEADS_UP_TEST_INBOX=you.test@gmail.com   # optional: the ONLY address that may get real emails
# HEADS_UP_PASSWORD=...                  # optional: ask for a password before showing the app
```

Then add your Google OAuth `credentials.json` for a **test** Google account (see the [Calendar](https://developers.google.com/workspace/calendar/api/quickstart/python) and [Gmail](https://developers.google.com/workspace/gmail/api/quickstart/python) quickstarts), and run:

```bash
pytest                          # offline tests, no API key needed
python scripts/eval_llm.py      # real LLM on all 32 texts (needs GROQ_API_KEY)
python app.py                   # replay Wed night to Thu afternoon in the terminal (offline)
python app.py --press-1         # same, but Gloria answers the 8 AM call and presses 1
python app.py --live --google   # real LLM + the TEST Google Calendar
python app.py --gmail           # also send the emails for real, to HEADS_UP_TEST_INBOX only
streamlit run ui.py             # the demo UI
```

**How the backend is driven.** `app.build_agent()` returns a `HeadsUpAgent`. A frontend moves the simulated clock (`step()`, `advance_to()`), lets Gloria act (`press_1()`, `tap_link()`, `pause()`), can inject a new text (`receive()`), and draws `snapshot()`: plain JSON with the clock, inbox and decisions, calendar, each change's ladder, the outbox (calls, emails, family messages) and a timeline. Offline mode needs no network: it uses saved LLM readings (`sample_data/offline_readings.json`) and an in-memory calendar; a text with no saved reading makes the agent ask Gloria.

**Google Calendar (test account only).** Put the OAuth client file `credentials.json` in the repo root (it and `token.json` are git-ignored), then:

```bash
python scripts/seed_calendar.py            # load the sample calendar (safe to re-run, never deletes)
python scripts/try_google_edit.py          # Michelle's 10:48 PM text → moves only Thu Oct 22
python scripts/try_google_edit.py --reset  # put Thursday back to 3:15 for the next run
```
The first run opens a browser to sign in as the Gloria test account.

**Real emails (test inbox only).** Enable the Gmail API for the same Google Cloud project, set `HEADS_UP_TEST_INBOX` in `.env`, then run `python app.py --gmail` or turn on **Send the emails for real** under **⚙ Demo setup** in the app. The first run asks you to sign in again for a separate, **send-only** Gmail permission (saved in `token_gmail.json`, git-ignored), so calendar mode never holds email rights. Guardrails: every real email goes to the test inbox only, with `[Heads-Up test]` in the subject and the intended recipient in the footer; restarting the replay never sends the same email twice; at most 20 real emails per run of the app; if Gmail fails, the replay carries on and the app shows why.

## Putting the demo online (Streamlit Community Cloud)

1. Push the repo to GitHub (secrets are git-ignored: `.env`, `credentials.json`, `token*.json`, `.streamlit/secrets.toml`).
2. On [share.streamlit.io](https://share.streamlit.io), create an app from the repo with `ui.py` as the main file.
3. In the app's **Settings > Secrets**, paste the contents of `.streamlit/secrets.toml.example` with your own values. Set at least `HEADS_UP_PASSWORD`.

What a hosted copy can do: the full offline replay, the test set, and, if you add `GROQ_API_KEY`, the live AI (at most 20 new texts per visitor). What it can't do: touch the Google test accounts. The Google Calendar and email switches only appear when `credentials.json` is present, which only happens on your laptop.

## Roadmap

- [x] Persona analysis, pitch (two review rounds), approval and work plan
- [x] Rules engine, LLM extractor and live eval (32/32)
- [x] Call-first ladder with press 1 and "Got it" confirmation
- [x] Google Calendar (test account) and real Gmail to a test inbox
- [x] Hardened against hostile input; hosted on Streamlit Community Cloud
- [x] Streamlit demo, launch video and this walkthrough
- [ ] *Stretch:* a real phone call through Twilio (`notifier.py` is where it plugs in)
- [ ] *Stretch:* prescription deadline reminders and suspicious-text flags

The full build history is in **[CHANGELOG.md](CHANGELOG.md)**.

## Privacy note

Gloria Benoit and her family are **fictional personas** provided by ShiftKey. All data in this repo is **sample data** rebuilt from the persona screenshots. It uses only test accounts, with no real passwords, messages or personal information.

---

*Built by Vikram for the ShiftKey Side Quest: Persona-Driven AI Agent project, November 2026.*

> *Michelle's text was on Gloria's phone all along. Heads-Up puts the change on her calendar with an alert, and if she hasn't confirmed, asks the family to call her.*
