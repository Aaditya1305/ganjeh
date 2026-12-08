from datetime import datetime, timedelta

import pytest

from ganjeh_core.jalali import TEHRAN
from ganjeh_core.reminders import has_trigger, parse_reminder

# Tuesday 17 Azar 1405, 10:00 Tehran
NOW = datetime(2026, 12, 8, 10, 0, tzinfo=TEHRAN)


def local(text: str) -> tuple[datetime, str]:
    parsed = parse_reminder(text, NOW)
    assert parsed is not None, text
    return parsed.due_at.astimezone(TEHRAN), parsed.text


def test_day_and_month_name_in_the_future() -> None:
    due, what = local("۲۵ آذر یادم بنداز قسط وام رو بدم")
    assert due == datetime(2026, 12, 16, 9, 0, tzinfo=TEHRAN)
    assert what == "قسط وام رو بدم"


def test_past_day_and_month_rolls_to_next_year() -> None:
    due, _ = local("۵ آذر یادم بنداز تولد سارا")
    assert due.date() == datetime(2027, 11, 26).date()  # 5 Azar 1406


def test_explicit_date_and_evening_time() -> None:
    due, what = local("1405/10/01 ساعت ۸:۳۰ شب یادآوری کن جلسه")
    assert due == datetime(2026, 12, 22, 20, 30, tzinfo=TEHRAN)
    assert what == "جلسه"


@pytest.mark.parametrize(
    ("text", "delta"),
    [
        ("۲ ساعت دیگه یادم بنداز زنگ بزنم", timedelta(hours=2)),
        ("نیم ساعت بعد یادم بنداز", timedelta(minutes=30)),
        ("سه روز دیگر یادآوری کن", timedelta(days=3)),
        ("یه هفته دیگه یادم بنداز", timedelta(weeks=1)),
        ("10 دقیقه دیگه یادم بنداز چای", timedelta(minutes=10)),
    ],
)
def test_relative_expressions(text: str, delta: timedelta) -> None:
    due, _ = local(text)
    assert due == NOW + delta


def test_tomorrow_defaults_to_nine() -> None:
    due, what = local("فردا یادم بنداز نون بخرم")
    assert due == datetime(2026, 12, 9, 9, 0, tzinfo=TEHRAN)
    assert what == "نون بخرم"


def test_day_after_tomorrow_with_zwnj() -> None:
    due, _ = local("پس‌فردا ساعت ۱۱ صبح یادم بنداز")
    assert due == datetime(2026, 12, 10, 11, 0, tzinfo=TEHRAN)


def test_tonight_defaults_to_nine_pm() -> None:
    due, _ = local("امشب یادم بنداز دارو")
    assert due == datetime(2026, 12, 8, 21, 0, tzinfo=TEHRAN)


def test_weekday_is_next_occurrence() -> None:
    due, _ = local("شنبه یادم بنداز")
    assert due.date() == datetime(2026, 12, 12).date()
    due, _ = local("سه‌شنبه ساعت ۱۰ یادم بنداز")  # today is Tuesday -> next week
    assert due == datetime(2026, 12, 15, 10, 0, tzinfo=TEHRAN)


def test_bare_afternoon_hour_and_time_passed_today() -> None:
    due, _ = local("ساعت ۵ یادم بنداز")
    assert due == datetime(2026, 12, 8, 17, 0, tzinfo=TEHRAN)
    due, _ = local("ساعت ۹ صبح یادم بنداز")
    assert due == datetime(2026, 12, 9, 9, 0, tzinfo=TEHRAN)


def test_without_time_expression_returns_none() -> None:
    assert parse_reminder("یادم بنداز یه چیزی", NOW) is None


def test_invalid_date_returns_none() -> None:
    assert parse_reminder("1404/12/30 یادم بنداز", NOW) is None


def test_result_is_utc_and_naive_now_rejected() -> None:
    parsed = parse_reminder("فردا یادم بنداز", NOW)
    assert parsed is not None
    assert parsed.due_at.utcoffset() == timedelta(0)
    with pytest.raises(ValueError, match="aware"):
        parse_reminder("فردا", datetime(2026, 1, 1))


def test_has_trigger() -> None:
    assert has_trigger("فردا یادم بنداز")
    assert has_trigger("/remind فردا")
    assert not has_trigger("یادداشت معمولی")
