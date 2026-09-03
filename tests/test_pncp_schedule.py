from datetime import UTC, datetime

from app.services.pncp_schedule import next_daily_run


def test_next_daily_run_uses_brasilia_time() -> None:
    now = datetime(2026, 9, 3, 9, 0, tzinfo=UTC)  # 06:00 em Brasília
    assert next_daily_run("07:00", "America/Sao_Paulo", now) == datetime(
        2026, 9, 3, 10, 0, tzinfo=UTC
    )


def test_next_daily_run_moves_to_tomorrow_after_schedule() -> None:
    now = datetime(2026, 9, 3, 11, 0, tzinfo=UTC)  # 08:00 em Brasília
    assert next_daily_run("07:00", "America/Sao_Paulo", now) == datetime(
        2026, 9, 4, 10, 0, tzinfo=UTC
    )
