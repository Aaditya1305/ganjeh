# 0005 — Job queue on Redis Streams; user messages processed at most once

- Status: accepted
- Date: 2026-12-08

## Context
Webhooks must be answered fast; voice, link and PDF processing take seconds to
minutes. Telegram retries webhooks that fail or time out.

## Decision
- The bot only parses, de-duplicates (`SET NX` on `platform:update_id`, 24 h) and
  `XADD`s an encrypted job. Workers consume with `XREADGROUP`, ack + `XDEL` when done,
  and re-claim jobs left pending by a crashed worker with `XAUTOCLAIM`.
- A `message` job is **not retried** on failure: it may already have saved an item,
  and a retry would duplicate it. The user gets an error reply instead.
- Background jobs (`enrich_link`) are idempotent and retried up to 3 times.
- A ~150-line queue instead of Celery/arq/RQ: we need encryption of payloads,
  explicit at-most-once semantics for one job type, and no extra dependency.

## Consequences
A worker crash in the middle of a message can, in rare cases, re-run it via
`XAUTOCLAIM` (at-least-once at the transport level). Acceptable; the window is small.
