"""
Day 5: List concrete baseline failures so you can pick 5 for your error analysis.

Run from the repo root:
    python src/evaluation/error_examples.py

Prints, for each labeled abstract:
  - WRONG TYPE : entity found with the right text but the wrong type
  - MISSED     : gold entity the baseline never found
  - JUNK       : baseline entity that is not in your gold labels (first few)
Also saves everything to reports/baseline_failures.md
"""
import json
import re
from pathlib import Path

import pandas as pd

ANN = Path("data/annotations")
PRED = Path("data/processed/baseline_v2_predictions.json")
OUT = Path("reports/baseline_failures.md")
MAX_JUNK = 6


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().strip(" .,;:()[]\"'"))


def main() -> None:
    papers = pd.read_csv(ANN / "to_label.csv")
    gold = pd.read_csv(ANN / "entities.csv", dtype=str).fillna("")
    preds = {p["paper_id"]: p for p in json.loads(PRED.read_text(encoding="utf-8"))}

    lines = ["# Baseline v2 failure examples\n"]
    for row in papers.itertuples():
        g = {norm(r.entity_text): (r.entity_text, r.entity_type)
             for r in gold[gold.paper_id == row.paper_id].itertuples()}
        p = {norm(e["text"]): (e["text"], e["type"]) for e in preds[row.paper_id]["entities"]}

        wrong_type = [(g[k][0], g[k][1], p[k][1]) for k in g if k in p and g[k][1] != p[k][1]]
        missed = [g[k] for k in g if k not in p]
        junk = [p[k][0] for k in p if k not in g][:MAX_JUNK]

        lines.append(f"## {row.paper_id}: {row.title}\n")
        for text, gold_t, pred_t in wrong_type:
            lines.append(f"- WRONG TYPE: '{text}' is {gold_t} but baseline said {pred_t}")
        for text, etype in missed:
            lines.append(f"- MISSED: '{text}' ({etype})")
        for text in junk:
            lines.append(f"- JUNK: '{text}'")
        lines.append("")

    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"\nSaved to {OUT}")


if __name__ == "__main__":
    main()