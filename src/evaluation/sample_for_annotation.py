"""
Day 3: Pick a diverse sample of abstracts to hand-label.

Run from the repo root:
    python src/evaluation/sample_for_annotation.py

Outputs (in data/annotations/):
    to_label.csv    - the abstracts you will read (id, year, title, abstract)
    entities.csv    - empty template: paper_id, entity_text, entity_type
    relations.csv   - empty template: paper_id, head, relation, tail

The sample is spread across years and filtered for abstracts that are neither
too short nor too long, and the random seed is fixed so it is reproducible.
Never re-run it after you have started labeling (it would overwrite your work);
the script refuses to overwrite existing files for that reason.
"""
import json
import sys
from pathlib import Path

import pandas as pd

RAW_PATH = Path("data/raw/papers.json")
OUT_DIR = Path("data/annotations")
N_SAMPLE = 20
SEED = 42
MIN_CHARS, MAX_CHARS = 600, 2000


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    targets = [OUT_DIR / "to_label.csv", OUT_DIR / "entities.csv", OUT_DIR / "relations.csv"]
    if any(t.exists() for t in targets):
        sys.exit("Annotation files already exist. Delete them manually if you really want to restart.")

    with open(RAW_PATH, encoding="utf-8") as f:
        df = pd.DataFrame(json.load(f))

    df["year"] = df["published"].str[:4]
    df = df[df["abstract"].str.len().between(MIN_CHARS, MAX_CHARS)]

    # Spread the sample across years: take a round-robin pick from each year
    rng_df = df.sample(frac=1, random_state=SEED)  # shuffle once, reproducibly
    groups = {y: g.reset_index(drop=True) for y, g in rng_df.groupby("year")}
    picks, i = [], 0
    while len(picks) < N_SAMPLE and any(i < len(g) for g in groups.values()):
        for y in sorted(groups):
            if i < len(groups[y]) and len(picks) < N_SAMPLE:
                picks.append(groups[y].iloc[i])
        i += 1

    sample = pd.DataFrame(picks)[["id", "year", "title", "abstract"]]
    sample.rename(columns={"id": "paper_id"}, inplace=True)
    sample.to_csv(targets[0], index=False)

    pd.DataFrame(columns=["paper_id", "entity_text", "entity_type"]).to_csv(targets[1], index=False)
    pd.DataFrame(columns=["paper_id", "head", "relation", "tail"]).to_csv(targets[2], index=False)

    print(f"Picked {len(sample)} abstracts across years: {sample['year'].value_counts().sort_index().to_dict()}")
    print(f"Files created in {OUT_DIR}/")


if __name__ == "__main__":
    main()
