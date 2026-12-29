"""
Score ANY predictions file (baseline or LLM) against your hand-labeled gold set.

Run from the repo root:
    python src/evaluation/evaluate.py --pred data/processed/baseline_v2_predictions.json --name "SciSpaCy v2"
    python src/evaluation/evaluate.py --pred data/processed/llm_predictions_gold_v1.json --name "LLM v1" --per-paper

Predictions must be a JSON list of:
    {"paper_id": ..., "entities": [{"text", "type"}], "relations": [{"head", "relation", "tail"}]}
which is what both the baseline script and llm_extractor.py produce.

Scoring: exact match after lowercasing and trimming punctuation.
Gold papers that have no prediction (for example an LLM failure) count as "predicted nothing",
so failures lower recall instead of silently disappearing.
"""
import argparse
import csv
import json
import re
from pathlib import Path

import pandas as pd

ANN = Path("data/annotations")


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().strip(" .,;:()[]\"'"))


def prf(pred: set, gold: set) -> tuple[float, float, float]:
    tp = len(pred & gold)
    p = tp / len(pred) if pred else 0.0
    r = tp / len(gold) if gold else 0.0
    f = 2 * p * r / (p + r) if (p + r) else 0.0
    return p, r, f


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pred", required=True)
    ap.add_argument("--name", default=None)
    ap.add_argument("--per-paper", action="store_true", help="show the 5 weakest papers")
    ap.add_argument("--split", choices=["all", "dev", "heldout"], default="all",
                    help="dev = the first --dev-size papers (used while tuning the prompt); heldout = the rest")
    ap.add_argument("--dev-size", type=int, default=20)
    ap.add_argument("--save", action="store_true", help="append a summary row to reports/eval_summary.csv")
    args = ap.parse_args()
    name = args.name or Path(args.pred).stem

    all_ids = list(pd.read_csv(ANN / "to_label.csv")["paper_id"])
    gold_e = pd.read_csv(ANN / "entities.csv", dtype=str).fillna("")
    gold_r = pd.read_csv(ANN / "relations.csv", dtype=str).fillna("")

    # A paper counts as labeled once it has entity rows, or is listed in no_entities.txt
    # (abstracts whose correct answer really is "nothing to extract").
    empty_file = ANN / "no_entities.txt"
    declared_empty = set(empty_file.read_text(encoding="utf-8").split()) if empty_file.exists() else set()
    labeled = set(gold_e["paper_id"]) | declared_empty
    dev_ids = set(all_ids[: args.dev_size])
    gold_ids = [pid for pid in all_ids if pid in labeled
                and (args.split == "all" or (args.split == "dev") == (pid in dev_ids))]
    print(f"Split '{args.split}': evaluating on {len(gold_ids)} labeled papers "
          f"({len(all_ids) - len(labeled & set(all_ids))} papers not labeled yet are ignored)")
    preds = {p["paper_id"]: p for p in json.loads(Path(args.pred).read_text(encoding="utf-8"))}

    missing = [pid for pid in gold_ids if pid not in preds]
    if missing:
        print(f"WARNING: {len(missing)} gold papers have no prediction (counted as empty): {missing}")

    def pred_sets(ids):
        span, typed, rel = set(), set(), set()
        for pid in ids:
            p = preds.get(pid)
            if not p:
                continue
            for e in p["entities"]:
                span.add((pid, norm(e["text"])))
                typed.add((pid, norm(e["text"]), e["type"]))
            for r in p["relations"]:
                rel.add((pid, norm(r["head"]), r["relation"], norm(r["tail"])))
        return span, typed, rel

    def gold_sets(ids):
        ids = set(ids)
        g = gold_e[gold_e.paper_id.isin(ids)]
        gr = gold_r[gold_r.paper_id.isin(ids)]
        return (
            {(r.paper_id, norm(r.entity_text)) for r in g.itertuples()},
            {(r.paper_id, norm(r.entity_text), r.entity_type) for r in g.itertuples()},
            {(r.paper_id, norm(r.head), r.relation, norm(r.tail)) for r in gr.itertuples()},
        )

    ps, pt, pr = pred_sets(gold_ids)
    gs, gt, gr_ = gold_sets(gold_ids)

    rows = [
        ("Entities (span only)", prf(ps, gs)),
        ("Entities (span + type)", prf(pt, gt)),
        ("Relations (head+rel+tail)", prf(pr, gr_)),
    ]
    for t in ("Method", "Task", "Dataset", "Metric"):
        rows.append((f"  {t}", prf({x for x in pt if x[2] == t}, {x for x in gt if x[2] == t})))
    for rt in ("EVALUATED_ON", "USED_FOR", "IMPROVES"):
        rows.append((f"  {rt}", prf({x for x in pr if x[2] == rt}, {x for x in gr_ if x[2] == rt})))

    print(f"\n=== {name} | {len(gold_ids)} gold papers ===")
    print(f"{'Level':<30}{'Precision':>10}{'Recall':>10}{'F1':>8}")
    print("-" * 58)
    for label, (p, r, f) in rows:
        print(f"{label:<30}{p:>10.2f}{r:>10.2f}{f:>8.2f}")
    print(f"\nPredicted entities: {len(ps)} | Gold entities: {len(gs)}")
    print(f"Predicted relations: {len(pr)} | Gold relations: {len(gr_)}")

    print("\nMarkdown row for reports/results.md:")
    print("| Approach | Entity F1 (span) | Entity F1 (span+type) | Relation F1 |")
    print(f"| {name} | {rows[0][1][2]:.2f} | {rows[1][1][2]:.2f} | {rows[2][1][2]:.2f} |")

    if args.save:
        out = Path("reports/eval_summary.csv")
        out.parent.mkdir(exist_ok=True)
        is_new = not out.exists()
        (sp, sr, sf), (_, _, tf), (rp, rr, rf) = rows[0][1], rows[1][1], rows[2][1]
        with open(out, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if is_new:
                w.writerow(["approach", "split", "papers", "entity_span_precision", "entity_span_recall",
                            "entity_span_f1", "entity_typed_f1", "relation_precision", "relation_recall",
                            "relation_f1"])
            w.writerow([name, args.split, len(gold_ids), f"{sp:.3f}", f"{sr:.3f}", f"{sf:.3f}",
                        f"{tf:.3f}", f"{rp:.3f}", f"{rr:.3f}", f"{rf:.3f}"])
        print(f"Appended a row to {out}")

    if args.per_paper:
        scored = []
        for pid in gold_ids:
            _, p_t, p_r = pred_sets([pid])
            _, g_t, g_r = gold_sets([pid])
            scored.append((prf(p_t, g_t)[2], prf(p_r, g_r)[2], pid))
        print("\n5 weakest papers by entity F1 (span+type):")
        for f_e, f_r, pid in sorted(scored)[:5]:
            print(f"  {pid}: entity F1 {f_e:.2f}, relation F1 {f_r:.2f}")


if __name__ == "__main__":
    main()