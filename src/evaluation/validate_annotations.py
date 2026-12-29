"""
Check your hand-labeled files for mistakes before using them as the gold set.

Run from the repo root:
    python src/evaluation/validate_annotations.py
"""
from pathlib import Path

import pandas as pd

ANN = Path("data/annotations")
ENTITY_TYPES = {"Method", "Task", "Dataset", "Metric"}
RELATION_TYPES = {"EVALUATED_ON", "USED_FOR", "IMPROVES"}

papers = pd.read_csv(ANN / "to_label.csv")
ents = pd.read_csv(ANN / "entities.csv", dtype=str).fillna("")
rels = pd.read_csv(ANN / "relations.csv", dtype=str).fillna("")

for df in (ents, rels):
    for col in df.columns:
        df[col] = df[col].str.strip()

abstracts = dict(zip(papers["paper_id"], papers["abstract"]))
errors, warnings = [], []

# ---- Entity checks ----
for i, r in ents.iterrows():
    row = f"entities.csv row {i + 2}"
    if r.paper_id not in abstracts:
        errors.append(f"{row}: unknown paper_id '{r.paper_id}'")
        continue
    if r.entity_type not in ENTITY_TYPES:
        errors.append(f"{row}: invalid type '{r.entity_type}' (use {sorted(ENTITY_TYPES)})")
    if not r.entity_text:
        errors.append(f"{row}: empty entity_text")
    elif r.entity_text not in abstracts[r.paper_id]:
        if r.entity_text.lower() in abstracts[r.paper_id].lower():
            warnings.append(f"{row}: '{r.entity_text}' matches only ignoring case; copy the exact text")
        else:
            errors.append(f"{row}: '{r.entity_text}' not found in the abstract")

dups = ents[ents.duplicated(["paper_id", "entity_text"], keep=False)]
for _, r in dups.drop_duplicates(["paper_id", "entity_text"]).iterrows():
    warnings.append(f"duplicate entity '{r.entity_text}' in {r.paper_id}")

# ---- Relation checks ----
entity_lookup = {(r.paper_id, r.entity_text) for r in ents.itertuples()}
entity_type_lookup = {(r.paper_id, r.entity_text): r.entity_type for r in ents.itertuples()}
expected = {
    "EVALUATED_ON": ("Method", "Dataset"),
    "USED_FOR": ("Method", "Task"),
    "IMPROVES": ("Method", "Method"),
}

for i, r in rels.iterrows():
    row = f"relations.csv row {i + 2}"
    if r.relation not in RELATION_TYPES:
        errors.append(f"{row}: invalid relation '{r.relation}'")
        continue
    for side, text in (("head", r["head"]), ("tail", r["tail"])):
        if (r.paper_id, text) not in entity_lookup:
            errors.append(f"{row}: {side} '{text}' is not in entities.csv for {r.paper_id}")
    h_type = entity_type_lookup.get((r["paper_id"], r["head"]))
    t_type = entity_type_lookup.get((r["paper_id"], r["tail"]))
    if h_type and t_type and (h_type, t_type) != expected[r.relation]:
        errors.append(
            f"{row}: {r.relation} should be {expected[r.relation][0]} -> {expected[r.relation][1]}, "
            f"but got {h_type} -> {t_type}"
        )

# ---- Coverage ----
empty_file = ANN / "no_entities.txt"
declared_empty = set(empty_file.read_text(encoding="utf-8").split()) if empty_file.exists() else set()
labeled = (set(ents.paper_id) | declared_empty) & set(abstracts)
unlabeled = [pid for pid in abstracts if pid not in labeled]

# ---- Report ----
print(f"Papers: {len(abstracts)} | Entities: {len(ents)} | Relations: {len(rels)}")
print(f"Labeled: {len(labeled)} / {len(abstracts)} (still to label: {len(unlabeled)})")
print("Entities by type:", ents.entity_type.value_counts().to_dict())
print("Relations by type:", rels.relation.value_counts().to_dict())
print(f"\n{len(errors)} errors, {len(warnings)} warnings\n")
for e in errors:
    print("ERROR  ", e)
for w in warnings:
    print("WARNING", w)
if not errors:
    print("\nNo errors. Your gold set is ready to use.")