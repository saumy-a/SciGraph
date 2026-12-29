"""
Days 25-26: Extend the gold set from 20 to 100 abstracts.

Run from the repo root, AFTER the full extraction has finished:
    python src/evaluation/extend_annotation_sample.py --pred data/processed/llm_predictions_full_v2.json

What it does:
  * Picks 80 NEW abstracts from papers that are already extracted (so no extra API calls are needed
    to score them). The extraction prompt was never tuned on these, so they are a fair HELD-OUT test set.
  * Spreads the picks evenly over publication years, and orders them so that any prefix is balanced.
    Label them in the order they appear: rows 21-60 first, then 61-100.
  * Appends them to data/annotations/to_label.csv (a backup is saved first).

LABEL BLIND: do not open the LLM or baseline predictions for these papers while labeling. Seeing the
model's answer first biases your labels toward it and inflates the scores.
"""
import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

ANN = Path("data/annotations")
RAW = Path("data/raw/papers.json")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pred", default="data/processed/llm_predictions_full_v2.json")
    ap.add_argument("--n", type=int, default=80)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--min-chars", type=int, default=600)
    ap.add_argument("--max-chars", type=int, default=2000)
    ap.add_argument("--force", action="store_true", help="append even if to_label.csv does not have exactly 20 rows")
    args = ap.parse_args()

    to_label = pd.read_csv(ANN / "to_label.csv")
    if len(to_label) != 20 and not args.force:
        sys.exit(f"to_label.csv has {len(to_label)} rows (expected 20). Already extended? "
                 "Use --force only if you are sure.")

    existing = set(to_label["paper_id"])
    extracted = {p["paper_id"] for p in json.loads(Path(args.pred).read_text(encoding="utf-8"))}
    papers = {p["id"]: p for p in json.loads(RAW.read_text(encoding="utf-8"))}

    pool = [p for pid, p in papers.items()
            if pid in extracted and pid not in existing and args.min_chars <= len(p["abstract"]) <= args.max_chars]
    if len(pool) < args.n:
        print(f"WARNING: only {len(pool)} eligible papers (wanted {args.n}). "
              "Extract more papers first, or lower --n.")

    by_year = defaultdict(list)
    for p in pool:
        by_year[p["published"][:4]].append(p)
    rng = random.Random(args.seed)
    for lst in by_year.values():
        rng.shuffle(lst)

    counts = Counter(str(y) for y in to_label["year"])          # balance the WHOLE gold set, not just the new part
    picks = []
    while len(picks) < args.n and any(by_year.values()):
        year = min((y for y, lst in by_year.items() if lst), key=lambda y: (counts[y], y))
        picks.append(by_year[year].pop())
        counts[year] += 1

    new_rows = pd.DataFrame([{"paper_id": p["id"], "year": p["published"][:4],
                              "title": p["title"], "abstract": p["abstract"]} for p in picks])

    backup = ANN / "to_label_before_extension.csv"
    to_label.to_csv(backup, index=False)
    pd.concat([to_label, new_rows], ignore_index=True).to_csv(ANN / "to_label.csv", index=False)

    print(f"Added {len(new_rows)} abstracts (backup of the old file: {backup})")
    print("Papers per year in the full gold set:", dict(sorted(counts.items())))
    print("\nLabel rows 21-60 first, then 61-100. Rows with no entities at all go in "
          "data/annotations/no_entities.txt (one paper_id per line).")


if __name__ == "__main__":
    main()