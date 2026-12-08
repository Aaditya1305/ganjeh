<div dir="rtl">

# راهنمای مشارکت در گنجه

ممنون که کمک می‌کنی! ([English](CONTRIBUTING.md))

## راه‌اندازی

```bash
uv sync --all-packages --group dev --group eval
uv run pre-commit install
```

تست‌های integration به PostgreSQL (با pgvector) و Redis نیاز دارند (README را ببین). اگر متغیرهای
`GANJEH_TEST_DATABASE_URL` و `GANJEH_TEST_REDIS_URL` تنظیم نشده باشند، این تست‌ها رد می‌شوند.

## قبل از ارسال Pull Request

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
```

- پیام کامیت‌ها با قالب Conventional Commits نوشته شوند، مثل `feat(bot): …` یا `fix(search): …`.
- هر رفتار جدید باید تست داشته باشد. برای تغییرات ربات، fixture هم برای تلگرام و هم برای بله لازم است.
- اگر جستجو را تغییر می‌دهی، اعداد ارزیابی قبل و بعد را در PR بگذار.
- محتوای پیام را هرگز لاگ نکن. توکن، شماره‌ی تلفن واقعی یا اطلاعات بانکی واقعی هم نباید در تست‌ها باشد.
- برای تصمیم‌های معماری یک ADR در `docs/adr/` بنویس.

## از کجا شروع کنم؟

issueهای دارای برچسب `good first issue` را ببین. اضافه‌کردن پرسش‌های فارسی واقعی‌تر به مجموعه‌ی ارزیابی
(`eval/build_dataset.py`) یکی از ارزشمندترین کمک‌هاست.

</div>
