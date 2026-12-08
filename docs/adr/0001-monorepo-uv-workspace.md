# 0001 — One repository, four packages (uv workspace)

- Status: accepted
- Date: 2026-12-08

## Context
Ganjeh has a thin messenger edge (webhooks/polling), a heavy background worker
(fetching pages, speech-to-text, embeddings, LLM calls) and shared domain logic
(Persian text, crypto, storage, search). They deploy as different processes but
change together.

## Decision
A uv workspace with four distributions: `ganjeh-core` (no I/O entrypoints),
`ganjeh-bot` (adapters, webhook router, poller), `ganjeh-worker` (pipeline,
commands, runner) and `ganjeh-api` (FastAPI app). Dependencies point one way:
`core <- bot <- worker`, `core <- bot <- api`. One `uv.lock`, one Docker image
whose command selects the role.

## Consequences
- The bot never imports the worker, so "the bot only receives and enqueues" is
  enforced by the import graph, not by discipline.
- A future web app or MCP server can depend on `ganjeh-core` alone.
- One image is simpler to release; the worker carries ONNX runtime the API does not
  need (~150 MB). Acceptable for v0.1; split images if it matters.
