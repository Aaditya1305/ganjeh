# 0007 — Default embedding model: multilingual-e5-small, hybrid weight 5

- Status: accepted
- Date: 2026-12-08

## Context
The worker must run on a cheap CPU VPS (2 vCPU / 4 GB), offline, and handle
colloquial Persian. Candidates available as ONNX through fastembed:
paraphrase-multilingual-MiniLM-L12-v2 (384 d, ~0.22 GB),
intfloat/multilingual-e5-small (384 d, ~0.47 GB, registered as a custom model),
multilingual-e5-large / jina-embeddings-v3 (1024 d, ~2.2 GB).

## Decision
Measured on `eval/` (336 Persian queries, details in `eval/README.md`):

| | R@5 (all) | paraphrase R@5 | MRR |
|---|---|---|---|
| MiniLM-L12 vector | 0.810 | 0.777 | 0.661 |
| e5-small vector | **0.940** | **0.839** | **0.861** |

Default: `intfloat/multilingual-e5-small` with `query:`/`passage:` prefixes.
The RRF weight for the vector ranking was chosen on a dev split (5 for e5-small,
0.5 for MiniLM) and evaluated on held-out queries: hybrid R@5 0.940, MRR 0.851.
The 2 GB models were not evaluated: 4-5x the RAM and download for a 4 GB VPS.

## Consequences
- ~0.5 GB model download on first start (cached in the `models` volume).
- Switching models = set `GANJEH_EMBEDDING_MODEL` (+ re-tune weight) and run
  `ganjeh-worker reindex` (ADR 0004 makes dimension changes free).
