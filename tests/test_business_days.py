from datetime import date

from app.services.business_days import business_day_window, is_business_day


def test_business_day_window_skips_weekend_and_independence_day() -> None:
    start, end = business_day_window(date(2026, 9, 3), 3)
    assert start == date(2026, 9, 3)
    assert end == date(2026, 9, 8)
    assert is_business_day(date(2026, 9, 7)) is False


def test_business_day_window_honors_local_holidays() -> None:
    _, end = business_day_window(date(2026, 9, 3), 2, {date(2026, 9, 4)})
    assert end == date(2026, 9, 8)

