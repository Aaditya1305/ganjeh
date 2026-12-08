# 0008 — The LLM is optional and swappable; zero cost by default

- Status: accepted
- Date: 2026-12-08

## Context
The maintainer must not pay for other people's inference, and many users in Iran
cannot pay for foreign APIs. Some want everything local.

## Decision
`GANJEH_LLM_PROVIDER=none` is the default. Every feature has an LLM-free path:
extractive summaries (term-frequency centroid), a transparent Persian topic lexicon
for tags, and `/ask` that returns the most relevant passages with `[n]` citations.
With `openai`, any OpenAI-compatible endpoint works — Ollama (compose profile),
vLLM, llama.cpp, or a hosted API with the user's own key. LLM answers are grounded
in numbered sources; out-of-range citations are removed before replying.

## Consequences
Quality of `/ask` varies with the model the operator chooses; the README documents
what is sent to the endpoint (question plus the top passages of that user's archive).
