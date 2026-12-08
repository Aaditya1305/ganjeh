"""Automatic tags: item kind, hashtags, link domain and a Persian topic lexicon.

Rules are transparent and offline. With an LLM configured, up to three
model-suggested tags are added on top.
"""

from __future__ import annotations

import logging
import re
from urllib.parse import urlsplit

from ganjeh_core.providers.llm import LLM, LLMError
from ganjeh_core.text import fold, tokenize

logger = logging.getLogger(__name__)

KIND_TAGS = {"link": "لینک", "voice": "ویس", "pdf": "pdf", "transaction": "تراکنش"}

TOPICS: dict[str, tuple[str, ...]] = {
    "مالی": (
        "بانک",
        "وام",
        "قسط",
        "حساب",
        "کارت",
        "واریز",
        "برداشت",
        "اقساط",
        "بورس",
        "سهام",
        "تومان",
        "ریال",
        "قبض",
        "بیمه",
        "مالیات",
        "چک",
        "سرمایه",
    ),
    "خرید": ("خرید", "سفارش", "قیمت", "تخفیف", "فروشگاه", "دیجیکالا", "سبد", "ارسال", "کالا"),
    "برنامه_نویسی": (
        "python",
        "پایتون",
        "کد",
        "برنامه",
        "github",
        "گیتهاب",
        "api",
        "docker",
        "javascript",
        "باگ",
        "سرور",
        "دیتابیس",
        "لینوکس",
        "linux",
        "git",
    ),
    "هوش_مصنوعی": (
        "هوش",
        "مصنوعی",
        "یادگیری",
        "ماشین",
        "مدل",
        "llm",
        "gpt",
        "شبکه",
        "عصبی",
        "ai",
        "داده",
    ),
    "آموزش": (
        "آموزش",
        "دوره",
        "کلاس",
        "درس",
        "دانشگاه",
        "امتحان",
        "کنکور",
        "مقاله",
        "پایان",
        "استاد",
        "تمرین",
        "جزوه",
    ),
    "سلامت": (
        "دکتر",
        "پزشک",
        "دارو",
        "بیمارستان",
        "نوبت",
        "مطب",
        "سلامت",
        "رژیم",
        "ویتامین",
        "آزمایش",
        "دندانپزشک",
        "درمان",
    ),
    "سفر": ("سفر", "بلیط", "هتل", "پرواز", "قطار", "ویزا", "پاسپورت", "تور", "رزرو", "مسافرت"),
    "کار": (
        "جلسه",
        "پروژه",
        "مدیر",
        "قرارداد",
        "رزومه",
        "مصاحبه",
        "حقوق",
        "شرکت",
        "تسک",
        "ددلاین",
        "مشتری",
    ),
    "آشپزی": ("دستور", "پخت", "غذا", "قاشق", "پیمانه", "فر", "سرخ", "آشپزی", "کیک", "خورش"),
    "کتاب": ("کتاب", "رمان", "نویسنده", "مطالعه", "کتابخوانی", "فصل"),
    "فیلم": ("فیلم", "سریال", "سینما", "کارگردان", "قسمت", "انیمیشن"),
    "ورزش": ("ورزش", "باشگاه", "تمرین", "دویدن", "فوتبال", "بدنسازی", "یوگا", "شنا"),
    "خانه": ("اجاره", "خانه", "آپارتمان", "تعمیر", "لوله", "برق", "اثاث", "صاحبخانه", "شارژ"),
}
_TOPIC_TERMS = {topic: {fold(w) for w in words} for topic, words in TOPICS.items()}
_HASHTAG = re.compile(r"#([^\s#.,!?،؛؟]+)")

TAG_SYSTEM = (
    "برای متن داده‌شده حداکثر سه برچسب کوتاه فارسی (هر کدام یک یا دو کلمه) پیشنهاد بده. "
    "فقط برچسب‌ها را با ویرگول جدا کن، بدون توضیح."
)


def hashtags(text: str) -> list[str]:
    return [m.group(1) for m in _HASHTAG.finditer(text)]


def domain_tag(url: str | None) -> str | None:
    if not url:
        return None
    host = (urlsplit(url).hostname or "").removeprefix("www.").removeprefix("m.")
    parts = host.split(".")
    return parts[-2] if len(parts) >= 2 else None


def topic_tags(text: str, limit: int = 2) -> list[str]:
    terms = tokenize(text)
    if not terms:
        return []
    bag = set(terms)
    needed = 1 if len(terms) < 80 else 2
    scores = {topic: len(bag & words) for topic, words in _TOPIC_TERMS.items()}
    ranked = sorted((t for t, s in scores.items() if s >= needed), key=lambda t: -scores[t])
    return ranked[:limit]


def rule_tags(kind: str, text: str, url: str | None = None) -> list[str]:
    tags: list[str] = []
    if kind in KIND_TAGS:
        tags.append(KIND_TAGS[kind])
    tags.extend(hashtags(text))
    if domain := domain_tag(url):
        tags.append(domain)
    tags.extend(topic_tags(text))
    return list(dict.fromkeys(tags))


async def auto_tags(kind: str, text: str, url: str | None, llm: LLM | None) -> list[str]:
    tags = rule_tags(kind, text, url)
    if llm is not None and len(text) > 40:
        try:
            raw = await llm.complete(TAG_SYSTEM, text[:3000], max_tokens=40)
            suggested = [t.strip(" #.\n") for t in re.split(r"[,،\n]", raw)]
            tags.extend(t for t in suggested if 0 < len(t) <= 24)
        except LLMError as exc:
            logger.warning("llm tags skipped: %s", exc)
    return list(dict.fromkeys(tags))[:8]
