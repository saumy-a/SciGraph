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
    pid, etype, etext = r["paper_id"], r["entity_type"], r["entity_text"]
    if pid not in abstracts:
        errors.append(f"{row}: unknown paper_id '{pid}'")
        continue
    if etype not in ENTITY_TYPES:
        errors.append(f"{row}: invalid type '{etype}' (use {sorted(ENTITY_TYPES)})")
    if not etext:
        errors.append(f"{row}: empty entity_text")
    elif etext not in abstracts[pid]:
        if etext.lower() in abstracts[pid].lower():
            warnings.append(f"{row}: '{etext}' matches only ignoring case; copy the exact text")
        else:
            errors.append(f"{row}: '{etext}' not found in the abstract")

dups = ents[ents.duplicated(["paper_id", "entity_text"], keep=False)]
for _, r in dups.drop_duplicates(["paper_id", "entity_text"]).iterrows():
    warnings.append(f"duplicate entity '{r['entity_text']}' in {r['paper_id']}")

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
    pid, rel, head, tail = r["paper_id"], r["relation"], r["head"], r["tail"]
    if rel not in RELATION_TYPES:
        errors.append(f"{row}: invalid relation '{rel}'")
        continue
    for side, text in (("head", head), ("tail", tail)):
        if (pid, text) not in entity_lookup:
            errors.append(f"{row}: {side} '{text}' is not in entities.csv for {pid}")
    h_type = entity_type_lookup.get((pid, head))
    t_type = entity_type_lookup.get((pid, tail))
    if h_type and t_type and (h_type, t_type) != expected[rel]:
        errors.append(
            f"{row}: {rel} should be {expected[rel][0]} -> {expected[rel][1]}, "
            f"but got {h_type} -> {t_type}"
        )

# ---- Coverage ----
for pid in abstracts:
    if pid not in set(ents.paper_id):
        warnings.append(f"{pid}: no entities labeled yet")

# ---- Report ----
print(f"Papers: {len(abstracts)} | Entities: {len(ents)} | Relations: {len(rels)}")
print("Entities by type:", ents.entity_type.value_counts().to_dict())
print("Relations by type:", rels.relation.value_counts().to_dict())
print(f"\n{len(errors)} errors, {len(warnings)} warnings\n")
for e in errors:
    print("ERROR  ", e)
for w in warnings:
    print("WARNING", w)
if not errors:
    print("\nNo errors. Your gold set is ready to use.")