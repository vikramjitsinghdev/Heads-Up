# Changelog

How Heads-Up was built, day by day. The README has the current state; this file keeps the history.

**Nov 24, 2026**
- Pitch approved. Reviewer feedback: Gloria prefers calls, so an email could go unseen. The contact plan is now **call-first**, with email as the written record. Work plan written.
- Built the rules engine (`rules.py`, `dates.py`, `extraction.py`, `calendar_store.py`). All 22 sample texts pass offline, checked by action **and** reason code; breaking a rule on purpose makes a real case fail.
- Added `scope` and `change_count` to the LLM's JSON form, so code can refuse series edits (T05) and catch two changes in one text (T18).
- Added the 7 AM–9 PM plausibility check for AM/PM misreads.
- Built `extractor.py`: strict JSON-schema call to Groq, plain-JSON retry, Gemini backup; texts are passed as data inside `<text>` tags. Switched from Llama 3.3 70B (shut down on Groq in Aug 2026) to `openai/gpt-oss-120b`.
- Added `scripts/eval_llm.py` to score the real model, and updated the sample data (profile, replay timeline, test timings) for the call-first ladder.
- 61 offline tests passing.
- First live eval with `openai/gpt-oss-120b`: **22/22** texts handled correctly end to end, **0** edits when unclear, **0** edits from unknown senders, 94.8% of fields read exactly as expected. Every misread was caught by code.
- Built the call-first ladder (`escalation.py`, `confirm.py`, `notifier.py`): quiet hours, an urgent "call now" rule, a retry call, the large-print record email, and the family request. Pressing 1 or tapping the one-time "Got it" link cancels the rest. Tested against the T01/T13 timings and both Thursday branches in `replay_timeline.json`, word for word.
- Prompt fix: `old_time` is only filled in when the text states it (T03).
- 79 offline tests passing.
- Built the Google Calendar adapter (`google_calendar.py`): same interface as the test calendar, lists one Halifax day with `singleEvents=True` so each repeat is its own occurrence, and patches only that occurrence (it refuses if Google ever reports a series edit). `seed_calendar.py` loads the sample calendar onto the test account, updating the events `setup_google.py` made instead of duplicating them. `try_google_edit.py` runs Michelle's text against the real calendar, with `--reset` to undo.
- 85 offline tests passing.
- Built the orchestrator (`heads_up/agent.py`) and entry point (`app.py`): one object runs the inbox on a simulated clock, sends each text through the rules, applies edits, runs each change's call ladder, and exposes `snapshot()` for the frontend. Works offline (saved readings + in-memory calendar) or live (Groq + test Google Calendar). `python app.py` replays the whole of Thursday in the terminal.
- 98 offline tests passing.
- Built the Streamlit demo (`ui.py`). Gloria's phone panel shows the ringing call with a large **Press 1** button, the large-print email with **Got it**, reminders and "I wasn't sure" notes. Beside it: what Heads-Up did, Thursday's calendar, every text with its decision and step-by-step reasons, Thursday without Heads-Up, a box to send new test texts, the live test results, and Gloria's consent settings. Designed for an older reader: Atkinson Hyperlegible, 24 px text and 64 px buttons in her panel, colour pairs at 7:1 or better, status always in words, times as "2:30 PM".

**Nov 24, 2026 (evening): eval check and cleanup**
- The second live eval run (after the `old_time` prompt fix) scored **20/22**, still with 0 wrong edits. Two misses, both safe: T17 came back with fields missing, which showed Groq had refused strict schema mode and the extractor had silently fallen back to plain JSON mode; T16 ("one day next week, I'll let you know which") was read as not a change. Fixes: a strict-mode-compatible schema (`anyOf` for the nullable category), one corrective retry when fields are missing, the mode used is now recorded and reported by the eval, and the prompt says vague requests still count as plan changes.
- Demo UI forced to a light theme (`.streamlit/config.toml`) so form fields and expanders stay readable when the browser is in dark mode.
- `tests/` is tracked again so reviewers can run the test set.
- 102 offline tests passing.

**Nov 28, 2026: review, hardening and real email**
- Code review and a whole-repo audit found and fixed: an impossible date ("Feb 30") crashing the agent; a second text about the same pickup leaving the first change's calls running (Gloria heard two times); the retry call landing in quiet hours (a call at 10:59 PM); the test-text form showing a traceback on errors; "Jan 5" sent in December pointing to the past; and a hardcoded 7 AM-9 PM message.
- Tested as a hostile user and fixed: pausing didn't stop calls already scheduled; texts that arrived while paused were silently lost (she's now told when she resumes); scam links were clickable in the dashboard; a blank line in a text could inject formatting; `</TEXT>` slipped past the prompt fence; Michelle's number in another format (`+1 902-555-0123`) was treated as a stranger; huge texts went to the AI; malformed AI replies were mislabelled. Fuzzing: 20,000 broken AI replies and 30,000 random date phrases, no crashes.
- Removed `setup_google.py` (replaced by `seed_calendar.py`; it also set Noah's pickup to the wrong time). Narrowed the calendar sign-in to calendar only.
- Added real Gmail sending to a single test inbox, and made the app safe to host: optional password, live AI capped per visitor, Google switches hidden when hosted.
- 135 offline tests passing.

**Nov 28, 2026 (evening): second review**
- An outside review found 11 issues; all were reproduced before fixing. Fixed: a sender who never opted in (Ray) was still asked to call Gloria and told when she confirmed; a calendar error dropped the text silently (it now asks Gloria); pausing cancelled calls for good (it now holds them, and turning Heads-Up back on reschedules them from that moment, so nothing fires twice); the "while paused" message listed strangers as family and missed trusted texts sent without a name; pressing 1 by hand left "no answer" in the timeline; the quiet-hours note never reached the timeline; the app showed only Thursday and had Michelle and Ava written into its messages; "Oct 22nd" and "October 22, 2026" weren't understood; a second change overwrote "was 3:15"; Google's series check ran after the edit (it now checks first).
- Also: stranger texts no longer count toward the live-AI limit, friendlier wording for every decision code, and the changed-event text is back above 7:1 contrast.
- 149 offline tests passing.

**Nov 28, 2026 (late): simpler demo screen**
- Rebuilt the Streamlit screen around three tabs: **Demo** (calendar and one "What happened" feed on the left, Gloria's phone as lock-screen cards on the right), **Without Heads-Up, and consent**, and **Try it** (send a test text, plus the 22-text results). The sidebar is gone: the clock, **Next event**, **Run to 4 PM**, **↻ Reset**, Gloria's **Heads-Up on** switch and a **⚙ Demo setup** menu sit in one top bar.
- Gloria's phone shows only what needs her: the ringing call with **Press 1**, then status, alert and email cards (the full email one click away). **Got it** only appears when there's something to confirm and no call is ringing. Family messages appear only once one is sent. Quick toasts confirm button presses; lasting status stays on screen in words.
- Each text in the feed shows its decision in one line, with the step-by-step log one click away. Earlier texts (the pharmacy and the scam) are in a collapsed list.
- Feed times are now written as "2:30 PM", not "14:30". Checked in a real browser and headlessly.

**Nov 28, 2026 (night): typo tests**
- Added 10 texts written the way family really text (T23–T32): "u", "@", "tomorow", "Thrusday", all caps, "230 instead of 315", "10/23", and refusals with typos. Four failed at first: the AI copies date words exactly, typos included, and the code didn't know "tomorow", "Thrusday", "tomorrow afternoon" or "10/23". Fixed in `dates.py` with a short list of texting spellings, a strict closest-match for misspelled weekdays (a tie like "munday" stays unclear), time-of-day words ignored, and numeric dates only when exactly one reading is real ("10/11" stays unclear). A weekday that disagrees with the date ("Thu 10/23") is unclear.
- Live run: 32 of 32. Added `scripts/make_test_conversations.py` and `TEST_CONVERSATIONS.md`.
- 175 offline tests passing.

**Nov 28, 2026 (late night): showcase**
- Made a 22-second launch video and rebuilt the README as a showcase: the story, a before-and-after table, an 8-step walkthrough with real screenshots of the hosted app, and results. The technical detail moved below, and this build history moved here from the README.
