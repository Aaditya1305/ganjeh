# 0004 — Exact per-user vector scan, untyped vector column

- Status: accepted
- Date: 2026-12-08

## Context
Every query is scoped to one user. A personal archive holds hundreds to tens of
thousands of chunks. HNSW applies the `user_id` filter after the graph walk and can
silently return fewer rows than asked (docubot had to tune `ef_search` /
iterative scans for exactly this).

## Decision
No ANN index. `chunks.embedding` is an untyped `vector` column; queries do an exact
cosine scan over `WHERE user_id = :u` (B-tree index on `user_id`). Changing the
embedding model (even its dimension) is a `ganjeh-worker reindex`, not a migration.

## Consequences
Exact recall, predictable results, simple operations. Cost grows linearly with one
user's archive: ~50k chunks x 384 dims is a few ms in PostgreSQL. If a single user
reaches millions of chunks, add a partial HNSW index per dimension.
