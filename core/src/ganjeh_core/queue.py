"""A small, reliable job queue on Redis Streams with encrypted payloads.

* XADD/XREADGROUP/XACK give at-least-once delivery across several workers.
* Jobs that crash a worker stay pending and are re-claimed with XAUTOCLAIM.
* Failed jobs are retried with a capped attempt count, then dropped with a
  log line containing the job type and id only.
* Payloads hold message content, so they are AES-GCM encrypted with a key
  derived from the master key: Redis (and its RDB/AOF files) never stores
  readable user content. Acked entries are deleted (XDEL).
* Update de-duplication (messengers retry webhooks) uses SET NX with a TTL.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from redis.asyncio import Redis
from redis.exceptions import ResponseError

STREAM = "ganjeh:jobs"
GROUP = "workers"
MAX_ATTEMPTS = 3


@dataclass(frozen=True)
class Job:
    id: str
    type: str
    payload: dict[str, Any]
    attempt: int


class JobQueue:
    def __init__(self, redis: Redis, master_key: bytes, stream: str = STREAM) -> None:
        self.redis = redis
        self.stream = stream
        key = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=b"ganjeh/queue/v1").derive(
            master_key
        )
        self._aead = AESGCM(key)

    def _seal(self, data: dict[str, Any]) -> bytes:
        nonce = os.urandom(12)
        plain = json.dumps(data, ensure_ascii=False).encode()
        return nonce + self._aead.encrypt(nonce, plain, self.stream.encode())

    def _open(self, blob: bytes) -> dict[str, Any]:
        plain = self._aead.decrypt(blob[:12], blob[12:], self.stream.encode())
        result: dict[str, Any] = json.loads(plain)
        return result

    async def ensure_group(self) -> None:
        try:
            await self.redis.xgroup_create(self.stream, GROUP, id="0", mkstream=True)
        except ResponseError as exc:
            if "BUSYGROUP" not in str(exc):
                raise

    async def enqueue(self, job_type: str, payload: dict[str, Any], attempt: int = 1) -> str:
        blob = self._seal({"type": job_type, "payload": payload, "attempt": attempt})
        entry_id = await self.redis.xadd(self.stream, {"d": blob}, maxlen=100_000, approximate=True)
        return entry_id.decode() if isinstance(entry_id, bytes) else str(entry_id)

    def _decode(self, entry_id: Any, fields: dict[Any, Any]) -> Job:
        data = self._open(fields[b"d"] if b"d" in fields else fields["d"])
        job_id = entry_id.decode() if isinstance(entry_id, bytes) else str(entry_id)
        return Job(job_id, data["type"], data["payload"], int(data.get("attempt", 1)))

    async def receive(self, consumer: str, count: int = 1, block_ms: int = 5000) -> list[Job]:
        response: Any = await self.redis.xreadgroup(
            GROUP, consumer, {self.stream: ">"}, count=count, block=block_ms
        )
        jobs: list[Job] = []
        for _stream, entries in response or []:
            for entry_id, fields in entries:
                if fields:
                    jobs.append(self._decode(entry_id, fields))
        return jobs

    async def reclaim(
        self, consumer: str, min_idle_ms: int = 300_000, count: int = 10
    ) -> list[Job]:
        """Take over jobs a crashed worker left pending."""
        result = await self.redis.xautoclaim(
            self.stream, GROUP, consumer, min_idle_time=min_idle_ms, start_id="0-0", count=count
        )
        entries = result[1] if result else []
        return [self._decode(entry_id, fields) for entry_id, fields in entries if fields]

    async def ack(self, job: Job) -> None:
        await self.redis.xack(self.stream, GROUP, job.id)
        await self.redis.xdel(self.stream, job.id)

    async def retry_or_drop(self, job: Job) -> bool:
        """Re-enqueue a failed job; returns False when attempts are exhausted."""
        await self.ack(job)
        if job.attempt >= MAX_ATTEMPTS:
            return False
        await self.enqueue(job.type, job.payload, attempt=job.attempt + 1)
        return True

    async def first_time(self, key: str, ttl_s: int = 86_400) -> bool:
        """True the first time ``key`` is seen within ``ttl_s`` (webhook de-dup)."""
        return bool(await self.redis.set(f"ganjeh:seen:{key}", b"1", nx=True, ex=ttl_s))
