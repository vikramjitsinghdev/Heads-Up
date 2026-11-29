"""Time helpers. Everything the agent reasons about is in Halifax local time."""
from __future__ import annotations

import re
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

# On Windows, zoneinfo needs the `tzdata` package (see requirements.txt).
HALIFAX = ZoneInfo("America/Halifax")


def parse_dt(value: str) -> datetime:
    """Parse an ISO timestamp and convert it to Halifax time."""
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=HALIFAX)
    return dt.astimezone(HALIFAX)


def local_dt(day: date, at: time) -> datetime:
    """Combine a date and a wall-clock time into an aware Halifax datetime (DST-safe)."""
    return datetime.combine(day, at, tzinfo=HALIFAX)


def parse_hhmm(value: str) -> time:
    hours, minutes = value.split(":")
    return time(int(hours), int(minutes))


def same_phone(a: str, b: str) -> bool:
    """'+1 902-555-0123' and '+19025550123' are the same number: compare digits, country code optional."""
    da, db = (re.sub(r"\D", "", x) for x in (a, b))
    da, db = (d[1:] if len(d) == 11 and d.startswith("1") else d for d in (da, db))
    return bool(da) and da == db


def clock_12h(dt: datetime) -> str:
    """'8:00 AM', '2:30 PM': how times are written anywhere a person reads them."""
    return f"{dt.hour % 12 or 12}:{dt.minute:02d} {'AM' if dt.hour < 12 else 'PM'}"


def short_time(t: time) -> str:
    """15:15 -> '3:15', 17:00 -> '5:00' (Gloria's calendar style, no am/pm)."""
    hour = t.hour % 12 or 12
    return f"{hour}:{t.minute:02d}"
