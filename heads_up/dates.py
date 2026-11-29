"""Turn the sender's date words into a calendar date, or say it's unclear.

Rules (from the approved pitch):
- Dates are worked out from when the text was SENT, in Halifax time.
- "tomorrow" sent between midnight and 5 AM is unclear (could mean today or the next day).
- A weekday name means the next one within 7 days; the same weekday as today is unclear.
- "next <weekday>", "one day next week" and anything else vague is unclear.
"""
from __future__ import annotations

import re
from datetime import date, datetime, time, timedelta
from difflib import SequenceMatcher

WEEKDAY_NAMES = {
    "monday": 0, "mon": 0, "tuesday": 1, "tue": 1, "tues": 1, "wednesday": 2, "wed": 2,
    "thursday": 3, "thu": 3, "thur": 3, "thurs": 3, "friday": 4, "fri": 4, "saturday": 5, "sat": 5,
    "sunday": 6, "sun": 6,
}
MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}
UNCLEAR_TOMORROW = (time(0, 0), time(5, 0))

# How family actually text. The AI copies date words exactly, typos included, so code reads them.
ALIASES = {
    **dict.fromkeys(["tmrw", "tmr", "tmw", "2moro", "2morrow", "2mrw", "tomoz", "tomorow", "tommorow",
                     "tommorrow", "tomorrw", "tmrrw"], "tomorrow"),
    **dict.fromkeys(["tonite", "2nite", "tnite", "tonight"], "today"),
    **dict.fromkeys(["2day", "tdy"], "today"),
    "weds": "wednesday",
}
FILLER = {"on", "this", "the", "at", "in", "morning", "afternoon", "evening", "night"}
FULL_DAYS = [d for d in WEEKDAY_NAMES if len(d) > 4] + ["tomorrow"]


def _fix_typo(word: str) -> str:
    """'thrusday' -> 'thursday'. Only a clear winner counts: a tie (e.g. 'munday') stays unclear."""
    if word in WEEKDAY_NAMES or word in ALIASES or len(word) < 5 or not word.isalpha():
        return ALIASES.get(word, word)
    scores = sorted(((SequenceMatcher(None, word, d).ratio(), d) for d in FULL_DAYS), reverse=True)
    (best, name), (second, _) = scores[0], scores[1]
    return name if best >= 0.8 and best - second > 0.05 else word


def _numeric(phrase: str, today: date) -> date | None:
    """'10/23' or '10/23/2026'. Canada writes both month/day and day/month, so only accept it when
    exactly one reading is a real date (10/23 can only be October 23; 10/11 is unclear)."""
    m = re.search(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b", phrase)
    if not m:
        return None
    a, b, y = int(m[1]), int(m[2]), m[3]
    year = None
    if y:
        year = int(y) + (2000 if len(y) == 2 else 0)
        if year not in (today.year, today.year + 1):
            raise UnclearDate(f"{phrase!r}: year {year}")
    found = set()
    for month, day in ((a, b), (b, a)):
        try:
            d = date(year or today.year, month, day)
        except ValueError:
            continue
        if year is None and (today - d).days > 180:
            d = d.replace(year=today.year + 1)
        found.add(d)
    if len(found) != 1:
        raise UnclearDate(f"{phrase!r} could be more than one date" if found else f"{phrase!r} is not a real date")
    return found.pop()


class UnclearDate(ValueError):
    pass


def _words(phrase: str) -> list[str]:
    return [_fix_typo(w) for w in re.sub(r"[^\w\s-]", " ", phrase.lower()).split() if w not in FILLER]


def resolve(phrase: str | None, sent: datetime) -> date:
    if not phrase:
        raise UnclearDate("no date given")
    day = _resolve(phrase, sent)
    # "Thu 10/23" or "Thursday Oct 23": if the weekday and the date disagree, don't pick one.
    named = {WEEKDAY_NAMES[w] for w in _words(phrase) if w in WEEKDAY_NAMES}
    if named and named != {day.weekday()}:
        raise UnclearDate(f"{phrase!r}: the weekday and the date don't match")
    return day


def _resolve(phrase: str, sent: datetime) -> date:
    today = sent.date()
    numeric = _numeric(phrase.lower(), today)
    if numeric:
        return numeric
    words = _words(phrase)

    if words == ["today"]:
        return today
    if words == ["tomorrow"]:
        if UNCLEAR_TOMORROW[0] <= sent.time() < UNCLEAR_TOMORROW[1]:
            raise UnclearDate("'tomorrow' sent between midnight and 5 AM")
        return today + timedelta(days=1)
    if len(words) == 1 and words[0] in WEEKDAY_NAMES:
        ahead = (WEEKDAY_NAMES[words[0]] - today.weekday()) % 7
        if ahead == 0:
            raise UnclearDate("weekday named is today; could mean today or next week")
        return today + timedelta(days=ahead)

    # "Oct 22", "october 22nd", "22 oct", "October 22, 2026"; also "Fri Oct 23"
    words = [re.sub(r"^(\d{1,2})(st|nd|rd|th)$", r"\1", w) for w in words if w not in WEEKDAY_NAMES]
    year = None
    if len(words) == 3 and words[2] in (str(today.year), str(today.year + 1)):
        year, words = int(words[2]), words[:2]
    try:
        if len(words) == 2:
            for m, d in (words, words[::-1]):
                if m[:3] in MONTHS and d.isdigit():
                    day = date(year or today.year, MONTHS[m[:3]], int(d))
                    # "Jan 5" sent in late December means next January, not last.
                    if year is None and (today - day).days > 180:
                        day = day.replace(year=today.year + 1)
                    return day
        if len(words) == 1 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", words[0]):
            return date.fromisoformat(words[0])
    except ValueError:  # "Feb 30", "Oct 32": not a real day
        raise UnclearDate(f"{phrase!r} is not a real date") from None

    raise UnclearDate(f"can't pin down a date from {phrase!r}")
