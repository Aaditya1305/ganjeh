# Contributing to Ganjeh

Thanks for helping! [فارسی](CONTRIBUTING.fa.md)

## Setup

```bash
uv sync --all-packages --group dev --group eval
uv run pre-commit install
```

Integration tests need PostgreSQL with pgvector and Redis (see the README); without
`GANJEH_TEST_DATABASE_URL` / `GANJEH_TEST_REDIS_URL` they are skipped.

## Before you open a PR

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
```

- **Conventional Commits** (`feat(bot): …`, `fix(search): …`, `test(eval): …`, `docs: …`).
- New behaviour needs tests. Messenger changes need fixtures for **both** Telegram and
  Bale in `tests/contract/fixtures/`.
- Search changes: run `uv run python eval/run_eval.py --embedder none --embedder hash`
  and paste the before/after numbers in the PR. Never tune on the test split.
- Never log message content, and never put tokens, real phone numbers or real bank data
  in tests. Use `bank-sms-ir anonymize` for SMS samples.
- Architectural changes get an ADR in `docs/adr/` (copy `0000-template.md`).

## Where to start

Issues labelled [`good first issue`](https://github.com/Abolfazlrwm/ganjeh/labels/good%20first%20issue)
are scoped to one module with a clear test. Contributions to the benchmark (realistic
Persian queries) are especially welcome — see `eval/build_dataset.py`.

By contributing you agree to the [Code of Conduct](CODE_OF_CONDUCT.md).
