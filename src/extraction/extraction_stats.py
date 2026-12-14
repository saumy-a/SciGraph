"""
Day 10: Sanity-check statistics for a (partial or full) extraction run.

Run from the repo root:
    python src/extraction/extraction_stats.py --pred data/processed/llm_predictions_full_v2.json

Use it to spot problems early, for example:
  - many papers with zero entities (prompt too strict, or API issues)
  - one entity type dominating (typing problem)
  - suspicious top entities (generic phrases slipping through)
  - the same thing written many ways (this is what Day 12-14 entity resolution fixes)
"""
import argparse
import json
from collections import Counter
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pred", required=True)
    ap.add_argument("--top", type=int, default=12)
    args = ap.parse_args()

    preds = json.loads(Path(args.pred).read_text(encoding="utf-8"))
    n = len(preds)
    if n == 0:
        raise SystemExit("No predictions in file.")

    ent_counts = [len(p["entities"]) for p in preds]
    rel_counts = [len(p["relations"]) for p in preds]
    zero_ent = [p["paper_id"] for p in preds if not p["entities"]]
    zero_rel = sum(1 for c in rel_counts if c == 0)

    print(f"Papers: {n}")
    print(f"Entities per paper: avg {sum(ent_counts) / n:.1f}, min {min(ent_counts)}, max {max(ent_counts)}")
    print(f"Relations per paper: avg {sum(rel_counts) / n:.1f}")
    print(f"Papers with zero entities: {len(zero_ent)} ({100 * len(zero_ent) / n:.1f}%)")
    print(f"Papers with zero relations: {zero_rel} ({100 * zero_rel / n:.1f}%)")

    by_type = Counter(e["type"] for p in preds for e in p["entities"])
    print("\nEntities by type:", dict(by_type))
    by_rel = Counter(r["relation"] for p in preds for r in p["relations"])
    print("Relations by type:", dict(by_rel))

    for t in ("Method", "Task", "Dataset", "Metric"):
        counter = Counter(e["text"].lower() for p in preds for e in p["entities"] if e["type"] == t)
        print(f"\nTop {args.top} {t}s ({len(counter)} unique):")
        for text, c in counter.most_common(args.top):
            print(f"  {c:4d}  {text}")

    if zero_ent:
        print(f"\nFirst zero-entity papers (check a few by hand): {zero_ent[:10]}")


if __name__ == "__main__":
    main()