from datetime import date, datetime

import pytest
from bank_sms_ir import jalali_to_gregorian as reference_j2g

from ganjeh_core.jalali import (
    TEHRAN,
    JalaliDate,
    format_jalali,
    gregorian_to_jalali,
    is_leap,
    jalali_to_gregorian,
    month_bounds,
    month_length,
)

KNOWN = [
    (date(2026, 3, 21), JalaliDate(1405, 1, 1)),  # Nowruz 1405
    (date(2025, 3, 21), JalaliDate(1404, 1, 1)),
    (date(2025, 3, 20), JalaliDate(1403, 12, 30)),  # 1403 is leap
    (date(2026, 12, 8), JalaliDate(1405, 9, 17)),
    (date(2000, 1, 1), JalaliDate(1378, 10, 11)),
    (date(1979, 2, 11), JalaliDate(1357, 11, 22)),
]


@pytest.mark.parametrize(("greg", "jal"), KNOWN)
def test_known_dates_both_directions(greg: date, jal: JalaliDate) -> None:
    assert gregorian_to_jalali(greg) == jal
    assert jalali_to_gregorian(*jal) == greg


def test_round_trip_every_day_for_a_century() -> None:
    day = date(1950, 1, 1)
    while day < date(2060, 1, 1):
        assert jalali_to_gregorian(*gregorian_to_jalali(day)) == day
        day = date.fromordinal(day.toordinal() + 1)


def test_matches_bank_sms_ir_reference() -> None:
    for year in range(1395, 1415):
        for month in (1, 6, 7, 12):
            ours = jalali_to_gregorian(year, month, 1)
            assert reference_j2g(year, month, 1) == (ours.year, ours.month, ours.day)


def test_leap_years() -> None:
    assert is_leap(1403)
    assert not is_leap(1404)
    assert month_length(1403, 12) == 30
    assert month_length(1404, 12) == 29
    with pytest.raises(ValueError, match="invalid"):
        jalali_to_gregorian(1404, 12, 30)


def test_month_bounds_cover_whole_month() -> None:
    start, end = month_bounds(1405, 9)
    assert start == datetime(2026, 11, 22, tzinfo=TEHRAN)
    assert end == datetime(2026, 12, 22, tzinfo=TEHRAN)


def test_format_jalali_uses_persian_digits() -> None:
    text = format_jalali(datetime(2026, 12, 8, 9, 30, tzinfo=TEHRAN))
    assert text == "سه‌شنبه ۱۷ آذر ۱۴۰۵، ساعت ۰۹:۳۰"
