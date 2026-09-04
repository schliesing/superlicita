from datetime import date, timedelta


def easter_sunday(year: int) -> date:
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    month_offset = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * month_offset) // 451
    month = (h + month_offset - 7 * m + 114) // 31
    day = ((h + month_offset - 7 * m + 114) % 31) + 1
    return date(year, month, day)


def brazil_federal_public_service_non_working_days(year: int) -> set[date]:
    """Return national holidays plus federal public-service closures.

    Carnival and Corpus Christi are included because federal procurement
    sessions follow the public-service calendar, even when those dates are
    classified as optional closures instead of statutory national holidays.
    """
    easter = easter_sunday(year)
    fixed = {
        (1, 1),
        (4, 21),
        (5, 1),
        (9, 7),
        (10, 12),
        (11, 2),
        (11, 15),
        (11, 20),
        (12, 25),
    }
    holidays = {date(year, month, day) for month, day in fixed}
    holidays.update(
        {
            easter - timedelta(days=48),
            easter - timedelta(days=47),
            easter - timedelta(days=2),
            easter + timedelta(days=60),
        }
    )
    return holidays


def is_business_day(day: date, local_holidays: set[date] | None = None) -> bool:
    holidays = brazil_federal_public_service_non_working_days(day.year) | (
        local_holidays or set()
    )
    return day.weekday() < 5 and day not in holidays


def business_day_window(
    start: date, count: int, local_holidays: set[date] | None = None
) -> tuple[date, date]:
    if count < 1:
        raise ValueError("A quantidade de dias úteis deve ser positiva.")
    cursor = start
    remaining = count
    while True:
        if is_business_day(cursor, local_holidays):
            remaining -= 1
            if remaining == 0:
                return start, cursor
        cursor += timedelta(days=1)
