"""
Day 11: Clean the full LLM run and check coverage.

Run from the repo root (replace v2 with your final prompt version):
    python src/extraction/clean_extractions.py --pred data/processed/llm_predictions_full_v2.json

What it does:
  1. Coverage: compares predictions with data/raw/papers.json and lists papers with no result
     (rerun llm_extractor.py to retry those; cached successes cost nothing).
  2. Cleaning: removes junk entities (too short/long, numbers only, generic words from GENERIC_TERMS),
     then removes relations whose endpoints no longer exist.
  3. Reports exactly what was dropped, so you can review it and edit GENERIC_TERMS.

Outputs:
    data/processed/extractions_clean.json   (input for entity resolution, Day 12)
    data/processed/missing_ids.json
    reports/clean_report.txt
"""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

from schemas import RELATION_RULES

RAW = Path("data/raw/papers.json")
OUT_DIR = Path("data/processed")
REPORT = Path("reports/clean_report.txt")

# Generic words that are categories, not names. Edit this list after reading the report.
# NOTE: do not add terms that are valid names in YOUR topic (e.g. "RAG" for a RAG project).
GENERIC_TERMS = {
    "model", "models", "method", "methods", "approach", "approaches", "framework", "frameworks",
    "system", "systems", "dataset", "datasets", "benchmark", "benchmarks", "task", "tasks",
    "baseline", "baselines", "llm", "llms", "large language model", "large language models",
    "language model", "language models", "nlp", "natural language processing",
    "machine learning", "deep learning", "neural network", "neural networks", "performance",
    "state-of-the-art", "sota", "ai", "artificial intelligence",
}
MIN_LEN, MAX_LEN = 2, 100


def drop_reason(text: str) -> str | None:
    t = text.strip()
    if len(t) < MIN_LEN:
        return "too short"
    if len(t) > MAX_LEN:
        return "too long"
    if not re.search(r"[A-Za-z]", t):
        return "no letters"
    if t.lower() in GENERIC_TERMS:
        return "generic term"
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pred", required=True)
    args = ap.parse_args()

    preds = json.loads(Path(args.pred).read_text(encoding="utf-8"))
    all_ids = [p["id"] for p in json.loads(RAW.read_text(encoding="utf-8"))]
    done_ids = {p["paper_id"] for p in preds}
    missing = [pid for pid in all_ids if pid not in done_ids]

    lines = [
        f"Papers collected : {len(all_ids)}",
        f"Papers extracted : {len(done_ids)}",
        f"Missing          : {len(missing)} ({100 * len(missing) / max(len(all_ids), 1):.1f}%)",
        "",
    ]

    dropped_by_reason, dropped_texts = Counter(), Counter()
    rel_dropped = 0
    cleaned = []
    for p in preds:
        keep, kept_keys = [], set()
        for e in p["entities"]:
            reason = drop_reason(e["text"])
            if reason:
                dropped_by_reason[reason] += 1
                dropped_texts[(reason, e["text"].lower())] += 1
                continue
            keep.append(e)
            kept_keys.add((e["text"].lower(), e["type"]))

        type_of = {t: ty for t, ty in kept_keys}
        rels = []
        for r in p["relations"]:
            ht, tt = RELATION_RULES[r["relation"]]
            if type_of.get(r["head"].lower()) == ht and type_of.get(r["tail"].lower()) == tt:
                rels.append(r)
            else:
                rel_dropped += 1
        cleaned.append({"paper_id": p["paper_id"], "entities": keep, "relations": rels})

    n_before = sum(len(p["entities"]) for p in preds)
    n_after = sum(len(p["entities"]) for p in cleaned)
    lines += [
        f"Entities before cleaning: {n_before}",
        f"Entities after cleaning : {n_after}",
        f"Dropped by reason       : {dict(dropped_by_reason)}",
        f"Relations dropped (endpoint removed): {rel_dropped}",
        "",
        "Most frequently dropped entities (review: did we drop anything that is a real name?):",
    ]
    for (reason, text), c in dropped_texts.most_common(25):
        lines.append(f"  {c:4d}  {text}   [{reason}]")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(exist_ok=True)
    (OUT_DIR / "extractions_clean.json").write_text(json.dumps(cleaned, indent=2), encoding="utf-8")
    (OUT_DIR / "missing_ids.json").write_text(json.dumps(missing, indent=2), encoding="utf-8")
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"\nSaved cleaned data to {OUT_DIR / 'extractions_clean.json'} and report to {REPORT}")
    if missing:
        print("Some papers have no result. Rerun the same llm_extractor.py command to retry them.")


if __name__ == "__main__":
    main()