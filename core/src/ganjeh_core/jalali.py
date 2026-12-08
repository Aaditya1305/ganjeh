"""Jalali (Solar Hijri) calendar arithmetic.

The 33-year arithmetic rule used here matches the official Iranian calendar
for 1300-1500 SH, which covers every date a personal archive will see. The
conversion is cross-checked against ``bank_sms_ir.jalali`` in the tests.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Final, NamedTuple
from zoneinfo import ZoneInfo

from ganjeh_core.text import to_persian_digits

TEHRAN: Final = ZoneInfo("Asia/Tehran")

MONTHS: Final[tuple[str, ...]] = (
    "فروردین",
    "اردیبهشت",
    "خرداد",
    "تیر",
    "مرداد",
    "شهریور",
    "مهر",
    "آبان",
    "آذر",
    "دی",
    "بهمن",
    "اسفند",
)

WEEKDAYS: Final[tuple[str, ...]] = (
    "دوشنبه",
    "سه‌شنبه",
    "چهارشنبه",
    "پنجشنبه",
    "جمعه",
    "شنبه",
    "یکشنبه",
)  # indexed by date.weekday()


class JalaliDate(NamedTuple):
    year: int
    month: int
    day: int


def gregorian_to_jalali(value: date) -> JalaliDate:
    """Convert a Gregorian date to Jalali."""
    gy, gm, gd = value.year, value.month, value.day
    cumulative = (0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334)
    gy2 = gy + 1 if gm > 2 else gy
    days = (
        355666
        + 365 * gy
        + (gy2 + 3) // 4
        - (gy2 + 99) // 100
        + (gy2 + 399) // 400
        + gd
        + cumulative[gm - 1]
    )
    jy = -1595 + 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        return JalaliDate(jy, 1 + days // 31, 1 + days % 31)
    return JalaliDate(jy, 7 + (days - 186) // 30, 1 + (days - 186) % 30)


def jalali_to_gregorian(year: int, month: int, day: int) -> date:
    """Convert a Jalali date to Gregorian; raises ValueError for invalid dates."""
    if not 1 <= month <= 12 or not 1 <= day <= month_length(year, month):
        raise ValueError(f"invalid Jalali date {year}/{month}/{day}")
    return _jalali_to_gregorian_unchecked(year, month, day)


def _jalali_to_gregorian_unchecked(year: int, month: int, day: int) -> date:
    jy = year + 1595
    days = -355668 + 365 * jy + (jy // 33) * 8 + ((jy % 33) + 3) // 4 + day
    days += (month - 1) * 31 if month < 7 else (month - 7) * 30 + 186
    gy = 400 * (days // 146097)
    days %= 146097
    if days > 36524:
        days -= 1
        gy += 100 * (days // 36524)
        days %= 36524
        if days >= 365:
            days += 1
    gy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        gy += (days - 1) // 365
        days = (days - 1) % 365
    return date(gy, 1, 1) + timedelta(days=days)


def is_leap(year: int) -> bool:
    """True when Esfand of ``year`` has 30 days."""
    esfand_30 = _jalali_to_gregorian_unchecked(year, 12, 30)
    return gregorian_to_jalali(esfand_30) == JalaliDate(year, 12, 30)


def month_length(year: int, month: int) -> int:
    if month <= 6:
        return 31
    if month <= 11:
        return 30
    return 30 if is_leap(year) else 29


def month_bounds(year: int, month: int) -> tuple[datetime, datetime]:
    """[start, end) of a Jalali month as Tehran-aware datetimes."""
    start = jalali_to_gregorian(year, month, 1)
    end = start + timedelta(days=month_length(year, month))
    return (
        datetime(start.year, start.month, start.day, tzinfo=TEHRAN),
        datetime(end.year, end.month, end.day, tzinfo=TEHRAN),
    )


def today_jalali(now: datetime | None = None) -> JalaliDate:
    moment = (now or datetime.now(TEHRAN)).astimezone(TEHRAN)
    return gregorian_to_jalali(moment.date())


def format_jalali(moment: datetime, *, with_time: bool = True) -> str:
    """'جمعه ۵ آذر ۱۴۰۵، ساعت ۰۹:۰۰' in Tehran time."""
    local = moment.astimezone(TEHRAN)
    jd = gregorian_to_jalali(local.date())
    text = f"{WEEKDAYS[local.weekday()]} {jd.day} {MONTHS[jd.month - 1]} {jd.year}"
    if with_time:
        text += f"، ساعت {local:%H:%M}"
    return to_persian_digits(text)
