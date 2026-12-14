"""
Day 8: List concrete entity and relation failures for any predictions file.

Run from the repo root:
    python src/evaluation/error_examples.py --pred data/processed/llm_predictions_gold_v1.json

Prints, for each labeled abstract:
  - WRONG TYPE : entity found with the right text but the wrong type
  - MISSED     : gold entity the predictions never found
  - JUNK/EXTRA : predicted entity that is not in your gold labels
  - MISSED REL : gold relation missing from predictions
  - EXTRA REL  : predicted relation not in gold labels
Also saves everything to reports/<pred_stem>_failures.md.
"""
import argparse
import json
import re
from pathlib import Path

import pandas as pd

ANN = Path("data/annotations")
MAX_JUNK = 6


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().strip(" .,;:()[]\"'"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pred", default="data/processed/llm_predictions_gold_v1.json")
    args = ap.parse_args()

    pred_path = Path(args.pred)
    out_path = Path("reports") / f"{pred_path.stem}_failures.md"

    papers = pd.read_csv(ANN / "to_label.csv")
    gold_e = pd.read_csv(ANN / "entities.csv", dtype=str).fillna("")
    gold_r = pd.read_csv(ANN / "relations.csv", dtype=str).fillna("")
    preds = {p["paper_id"]: p for p in json.loads(pred_path.read_text(encoding="utf-8"))}

    lines = [f"# Failure examples: {pred_path.name}\n"]
    for row in papers.itertuples():
        pid = row.paper_id
        pred = preds.get(pid, {"entities": [], "relations": []})

        g = {norm(r.entity_text): (r.entity_text, r.entity_type)
             for r in gold_e[gold_e.paper_id == pid].itertuples()}
        p = {norm(e["text"]): (e["text"], e["type"]) for e in pred["entities"]}

        wrong_type = [(g[k][0], g[k][1], p[k][1]) for k in g if k in p and g[k][1] != p[k][1]]
        missed = [g[k] for k in g if k not in p]
        junk = [(p[k][0], p[k][1]) for k in p if k not in g][:MAX_JUNK]

        gr = {(norm(r.head), r.relation, norm(r.tail)): (r.head, r.relation, r.tail)
              for r in gold_r[gold_r.paper_id == pid].itertuples()}
        pr = {(norm(r["head"]), r["relation"], norm(r["tail"])): (r["head"], r["relation"], r["tail"])
              for r in pred["relations"]}

        missed_rel = [gr[k] for k in gr if k not in pr]
        extra_rel = [pr[k] for k in pr if k not in gr]

        lines.append(f"## {pid}: {row.title}\n")
        for text, gold_t, pred_t in wrong_type:
            lines.append(f"- WRONG TYPE: '{text}' is {gold_t} but predicted {pred_t}")
        for text, etype in missed:
            lines.append(f"- MISSED: '{text}' ({etype})")
        for text, etype in junk:
            lines.append(f"- EXTRA: '{text}' ({etype})")
        for h, rel, t in missed_rel:
            lines.append(f"- MISSED REL: ({h}) -{rel}-> ({t})")
        for h, rel, t in extra_rel:
            lines.append(f"- EXTRA REL: ({h}) -{rel}-> ({t})")
        lines.append("")

    out_path.parent.mkdir(exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"\nSaved to {out_path}")


if __name__ == "__main__":
    main()
