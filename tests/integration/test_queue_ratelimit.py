from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from datetime import datetime

import pytest
from redis.asyncio import Redis

from ganjeh_core.crypto import generate_key
from ganjeh_core.jalali import TEHRAN
from ganjeh_core.queue import MAX_ATTEMPTS, JobQueue
from ganjeh_core.ratelimit import RateLimiter


@pytest.fixture
async def redis(redis_url: str) -> AsyncIterator[Redis]:
    client = Redis.from_url(redis_url)
    await client.flushdb()
    yield client
    await client.aclose()


@pytest.fixture
async def queue(redis: Redis) -> JobQueue:
    q = JobQueue(redis, generate_key(), stream=f"test:{uuid.uuid4().hex}")
    await q.ensure_group()
    await q.ensure_group()  # idempotent
    return q


async def test_round_trip_and_ack(queue: JobQueue, redis: Redis) -> None:
    await queue.enqueue("message", {"text": "رمز کارت ۱۲۳۴"})
    raw = await redis.xrange(queue.stream)
    assert "رمز".encode() not in raw[0][1][b"d"]  # encrypted at rest in Redis
    jobs = await queue.receive("w1", block_ms=100)
    assert len(jobs) == 1
    assert jobs[0].payload == {"text": "رمز کارت ۱۲۳۴"}
    await queue.ack(jobs[0])
    assert await redis.xlen(queue.stream) == 0
    assert await queue.receive("w1", block_ms=100) == []


async def test_retry_until_exhausted(queue: JobQueue) -> None:
    await queue.enqueue("flaky", {})
    for attempt in range(1, MAX_ATTEMPTS + 1):
        (job,) = await queue.receive("w1", block_ms=100)
        assert job.attempt == attempt
        retried = await queue.retry_or_drop(job)
        assert retried is (attempt < MAX_ATTEMPTS)
    assert await queue.receive("w1", block_ms=100) == []


async def test_crashed_worker_jobs_are_reclaimed(queue: JobQueue) -> None:
    await queue.enqueue("message", {"n": 1})
    (job,) = await queue.receive("dead-worker", block_ms=100)
    reclaimed = await queue.reclaim("w2", min_idle_ms=0)
    assert [j.id for j in reclaimed] == [job.id]


async def test_other_master_key_cannot_read_payloads(queue: JobQueue, redis: Redis) -> None:
    await queue.enqueue("message", {"x": 1})
    intruder = JobQueue(redis, generate_key(), stream=queue.stream)
    with pytest.raises(Exception, match=r".*"):
        await intruder.receive("w", block_ms=100)


async def test_first_time_dedup(queue: JobQueue) -> None:
    assert await queue.first_time("telegram:1")
    assert not await queue.first_time("telegram:1")
    assert await queue.first_time("bale:1")


async def test_token_bucket(redis: Redis) -> None:
    limiter = RateLimiter(redis)
    decisions = [await limiter.take("u1", capacity=3, refill_per_s=0.001) for _ in range(4)]
    assert [d.allowed for d in decisions] == [True, True, True, False]
    assert decisions[-1].retry_after_s > 0
    assert (await limiter.take("u2", capacity=3, refill_per_s=0.001)).allowed


async def test_daily_quota_resets_per_tehran_day(redis: Redis) -> None:
    limiter = RateLimiter(redis)
    day1 = datetime(2026, 12, 8, 23, 59, tzinfo=TEHRAN)
    day2 = datetime(2026, 12, 9, 0, 1, tzinfo=TEHRAN)
    assert (await limiter.daily("u", 2, day1)).allowed
    assert (await limiter.daily("u", 2, day1)).allowed
    assert not (await limiter.daily("u", 2, day1)).allowed
    assert (await limiter.daily("u", 2, day2)).allowed
