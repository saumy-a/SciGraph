"""
Day 4: SciSpaCy baseline + first evaluation against your hand-labeled gold set.

Run from the repo root:
    python src/extraction/baseline_scispacy.py

SciSpaCy finds scientific entity spans but does NOT know our four types, so the
baseline adds two simple rule-based steps:
  1. Type guessing from keywords (Metric / Dataset / Task, otherwise Method)
  2. Relation guessing from sentence co-occurrence:
       Method + Dataset in one sentence -> EVALUATED_ON
       Method + Task    in one sentence -> USED_FOR
IMPROVES is not attempted by the baseline.

Low scores are expected. The point is to give the LLM approach a number to beat.
"""
import json
import re
from pathlib import Path

import pandas as pd
import spacy

ANN = Path("data/annotations")
OUT = Path("data/processed")
OUT.mkdir(parents=True, exist_ok=True)

METRICS = {"f1", "accuracy", "precision", "recall", "bleu", "rouge", "rouge-l",
           "exact match", "em", "mrr", "perplexity"}
DATASET_HINTS = ("dataset", "benchmark", "corpus", "challenge", "dstc", "squad",
                 "wikipedia", "marco", "trec", "semeval", "questions")
TASK_HINTS = ("task", "answering", "summarization", "classification", "dialog",
              "dialogue", "translation", "verification")


def norm(text: str) -> str:
    """Lowercase and strip so 'BERT ' and 'bert' compare equal."""
    return re.sub(r"\s+", " ", text.lower().strip(" .,;:()[]\"'"))


def guess_type(text: str) -> str:
    t = norm(text)
    if t in METRICS or re.fullmatch(r"(r|recall|precision|p|hits)@\d+", t):
        return "Metric"
    if any(h in t for h in DATASET_HINTS):
        return "Dataset"
    if any(h in t for h in TASK_HINTS):
        return "Task"
    return "Method"


def looks_like_name(text: str) -> bool:
    """Keep proper-name-like spans (capitalized, acronyms, hyphenated, or digits); drop URLs."""
    t = text.strip()
    if "://" in t or t.lower().startswith("http"):
        return False
    return any(ch.isupper() or ch.isdigit() or ch == "-" for ch in t)


def extract(nlp, paper_id: str, abstract: str, name_filter: bool = False) -> dict:
    doc = nlp(abstract)
    entities, relations = {}, set()

    for sent in doc.sents:
        typed = []
        for ent in sent.ents:
            text = ent.text.strip()
            if len(text) < 2:
                continue
            etype = guess_type(text)
            if name_filter and etype in ("Method", "Dataset") and not looks_like_name(text):
                continue
            entities[(norm(text), etype)] = text
            typed.append((text, etype))

        methods = [t for t, ty in typed if ty == "Method"]
        datasets = [t for t, ty in typed if ty == "Dataset"]
        tasks = [t for t, ty in typed if ty == "Task"]
        for m in methods:
            relations.update((m, "EVALUATED_ON", d) for d in datasets)
            relations.update((m, "USED_FOR", t) for t in tasks)

    return {
        "paper_id": paper_id,
        "entities": [{"text": v, "type": k[1]} for k, v in entities.items()],
        "relations": [{"head": h, "relation": r, "tail": t} for h, r, t in sorted(relations)],
    }


def prf(pred: set, gold: set) -> tuple:
    tp = len(pred & gold)
    p = tp / len(pred) if pred else 0.0
    r = tp / len(gold) if gold else 0.0
    f = 2 * p * r / (p + r) if (p + r) else 0.0
    return p, r, f


def evaluate(preds: list[dict], gold_e: pd.DataFrame, gold_r: pd.DataFrame, title: str, out_file: Path) -> None:
    """Score predictions against gold entities/relations and print a summary table."""
    out_file.write_text(json.dumps(preds, indent=2), encoding="utf-8")

    pred_span = {(p["paper_id"], norm(e["text"])) for p in preds for e in p["entities"]}
    pred_typed = {(p["paper_id"], norm(e["text"]), e["type"]) for p in preds for e in p["entities"]}
    pred_rel = {(p["paper_id"], norm(r["head"]), r["relation"], norm(r["tail"]))
                for p in preds for r in p["relations"]}

    gold_span = {(r.paper_id, norm(r.entity_text)) for r in gold_e.itertuples()}
    gold_typed = {(r.paper_id, norm(r.entity_text), r.entity_type) for r in gold_e.itertuples()}
    gold_rel = {(r.paper_id, norm(r.head), r.relation, norm(r.tail)) for r in gold_r.itertuples()}

    rows = [
        ("Entities (span only, ignore type)", *prf(pred_span, gold_span)),
        ("Entities (span + type)", *prf(pred_typed, gold_typed)),
        ("Relations (head + relation + tail)", *prf(pred_rel, gold_rel)),
    ]
    for etype in ("Method", "Task", "Dataset", "Metric"):
        rows.append((f"  {etype} only",
                     *prf({x for x in pred_typed if x[2] == etype},
                          {x for x in gold_typed if x[2] == etype})))

    print(f"\n=== {title} ===")
    print(f"{'Level':<40}{'Precision':>10}{'Recall':>10}{'F1':>8}")
    print("-" * 68)
    for name, p, r, f in rows:
        print(f"{name:<40}{p:>10.2f}{r:>10.2f}{f:>8.2f}")
    print(f"\nPredicted entities: {len(pred_span)} | Gold entities: {len(gold_span)}")
    print(f"Predictions saved to {out_file}")


def main() -> None:
    nlp = spacy.load("en_core_sci_md")
    papers = pd.read_csv(ANN / "to_label.csv")
    gold_e = pd.read_csv(ANN / "entities.csv", dtype=str).fillna("")
    gold_r = pd.read_csv(ANN / "relations.csv", dtype=str).fillna("")

    preds_v1 = [extract(nlp, r.paper_id, r.abstract, name_filter=False) for r in papers.itertuples()]
    evaluate(preds_v1, gold_e, gold_r, "SciSpaCy baseline v1 (naive)", OUT / "baseline_predictions.json")

    preds_v2 = [extract(nlp, r.paper_id, r.abstract, name_filter=True) for r in papers.itertuples()]
    evaluate(preds_v2, gold_e, gold_r, "SciSpaCy baseline v2 (name filter)", OUT / "baseline_v2_predictions.json")


if __name__ == "__main__":
    main()
    