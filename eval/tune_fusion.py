"""Choose the RRF vector weight on a dev split, report it on a held-out test split.

Items with odd ids form the dev split, even ids the test split (queries follow
their target item). Tuning and reporting on the same queries would overfit.

    uv run --group eval python eval/tune_fusion.py --embedder local:intfloat/multilingual-e5-small
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from persianeval.harness.bootstrap import bootstrap_ci
from run_eval import DATA, build_embedder, load_jsonl

from ganjeh_core.search.memory import MemoryIndex

WEIGHTS = (0.5, 1.0, 1.5, 2.0, 3.0, 5.0)


def evaluate(
    index: MemoryIndex, queries: list[dict], ids: dict[str, int], mode: str
) -> tuple[list[float], list[float]]:
    recall5, rr = [], []
    for q in queries:
        ranking = [h.item_id for h in index.search(q["prompt"], limit=10, mode=mode)]
        target = ids[q["expected"]]
        rank = ranking.index(target) + 1 if target in ranking else None
        recall5.append(1.0 if rank is not None and rank <= 5 else 0.0)
        rr.append(1.0 / rank if rank else 0.0)
    return recall5, rr


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--embedder", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    corpus = load_jsonl(DATA / "corpus.jsonl")
    queries = load_jsonl(DATA / "queries.jsonl")
    ids = {row["id"]: i for i, row in enumerate(corpus)}
    index = MemoryIndex(build_embedder(args.embedder))
    for row in corpus:
        index.add(ids[row["id"]], row["text"])

    def split(q: dict) -> str:
        return "dev" if int(q["expected"].split("-")[1]) % 2 else "test"

    dev = [q for q in queries if split(q) == "dev"]
    test = [q for q in queries if split(q) == "test"]
    tuning = []
    for weight in WEIGHTS:
        index.vector_weight = weight
        _, rr = evaluate(index, dev, ids, "hybrid")
        tuning.append({"weight": weight, "dev_mrr": sum(rr) / len(rr)})
        print(f"weight {weight:>4}: dev MRR {tuning[-1]['dev_mrr']:.3f}")
    best = max(tuning, key=lambda row: (row["dev_mrr"], -abs(row["weight"] - 1)))["weight"]
    index.vector_weight = best
    report = {
        "embedder": args.embedder,
        "dev_queries": len(dev),
        "test_queries": len(test),
        "tuning": tuning,
        "chosen_weight": best,
        "test": {},
    }
    for mode in ("keyword", "vector", "hybrid"):
        recall5, rr = evaluate(index, test, ids, mode)
        report["test"][mode] = {
            "recall@5": sum(recall5) / len(recall5),
            "recall@5_ci95": bootstrap_ci(recall5, seed=0),
            "mrr@10": sum(rr) / len(rr),
            "mrr@10_ci95": bootstrap_ci(rr, seed=0),
        }
        print(
            f"test {mode:8s} R@5 {report['test'][mode]['recall@5']:.3f}  MRR {report['test'][mode]['mrr@10']:.3f}"
        )
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
