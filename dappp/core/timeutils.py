"""Time helpers.

Rules used everywhere in the app:
- Timestamps are stored in the database as UTC ISO 8601 text, e.g. "2026-12-03T09:15:00+00:00".
  All values have the same format, so they can be compared as plain strings in SQL.
- A "day" always means a calendar day in the user's *local* time zone.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone


def now_utc() -> datetime:
    """Current time as an aware UTC datetime (whole seconds)."""
    return datetime.now(timezone.utc).replace(microsecond=0)


def local_today() -> date:
    """Today's date in local time."""
    return datetime.now().date()


def to_db(value: datetime | None) -> str | None:
    """Convert an aware datetime to the text stored in the database."""
    if value is None:
        return None
    if value.tzinfo is None:
        raise ValueError("Naive datetimes are not allowed, use an aware datetime.")
    return value.astimezone(timezone.utc).isoformat(timespec="seconds")


def from_db(text: str | None) -> datetime | None:
    """Parse a timestamp stored by :func:`to_db`."""
    return None if text is None else datetime.fromisoformat(text)


def day_to_db(day: date | None) -> str | None:
    """Store a date as 'YYYY-MM-DD'."""
    return None if day is None else day.isoformat()


def day_from_db(text: str | None) -> date | None:
    """Parse a 'YYYY-MM-DD' date."""
    return None if text is None else date.fromisoformat(text)


def local_date(moment: datetime) -> date:
    """Local calendar day that contains the given moment."""
    return moment.astimezone().date()


def local_datetime(day: date, clock_time: time) -> datetime:
    """Local wall-clock time on a given day, returned as aware UTC datetime."""
    return datetime.combine(day, clock_time).astimezone().astimezone(timezone.utc)


def day_start_utc(day: date) -> datetime:
    """Local midnight at the start of `day`, as aware UTC datetime."""
    return local_datetime(day, time.min)


def day_range_utc(first: date, last: date) -> tuple[datetime, datetime]:
    """UTC interval [start, end) that covers local days first..last (inclusive)."""
    return day_start_utc(first), day_start_utc(last + timedelta(days=1))


def iter_days(first: date, last: date):
    """Yield every date from first to last (inclusive)."""
    current = first
    while current <= last:
        yield current
        current += timedelta(days=1)


def split_by_local_day(start: datetime, end: datetime) -> dict[date, float]:
    """Split the interval [start, end) into seconds per local day.

    Example: 23:30-00:30 gives 1800 s for the first day and 1800 s for the next one.
    """
    result: dict[date, float] = {}
    cursor = start
    while cursor < end:
        day = local_date(cursor)
        boundary = min(day_start_utc(day + timedelta(days=1)), end)
        result[day] = result.get(day, 0.0) + (boundary - cursor).total_seconds()
        cursor = boundary
    return result


def format_clock(seconds: float) -> str:
    """Format seconds as a stopwatch: '4:07', '25:13' or '1:05:03'."""
    total = max(0, int(seconds))
    hours, rest = divmod(total, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def format_duration(seconds: float) -> str:
    """Human friendly duration: '45 min', '2 h 05 min'."""
    minutes = int(round(max(0.0, seconds) / 60))
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours} h {minutes:02d} min"
    return f"{minutes} min"
