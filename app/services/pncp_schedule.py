from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo


def next_daily_run(run_time: str, timezone: str, now: datetime | None = None) -> datetime:
    current = (now or datetime.now(UTC)).astimezone(ZoneInfo(timezone))
    hour, minute = (int(part) for part in run_time.split(":"))
    candidate = datetime.combine(current.date(), time(hour, minute), ZoneInfo(timezone))
    if candidate <= current:
        candidate += timedelta(days=1)
    return candidate.astimezone(UTC)
