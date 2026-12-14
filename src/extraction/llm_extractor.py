"""
Day 6: LLM extractor (no caching yet; that is Day 7).

Run from the repo root on the first few labeled abstracts:
    python src/extraction/llm_extractor.py --n 3

Flow per abstract:
    prompt -> LLM -> raw JSON text -> parse -> Pydantic validate -> clean -> Extraction
If parsing or validation fails, it retries once, then logs the failure and skips.
"""
import argparse
import json
import logging
import re
from pathlib import Path

import pandas as pd
from pydantic import ValidationError

from llm_client import call_llm
from prompts import PROMPT_VERSION, build_system_prompt, build_user_prompt
from schemas import Extraction, LLMOutput, clean_output

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("llm_extractor")

ANN = Path("data/annotations")
OUT = Path("data/processed")


def parse_json(text: str) -> dict:
    """Parse JSON even if the model wrapped it in ``` fences or added extra words."""
    text = re.sub(r"```(?:json)?", "", text).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("no JSON object found in reply")
    return json.loads(text[start: end + 1])


def extract_one(paper_id: str, abstract: str, max_attempts: int = 2) -> Extraction | None:
    system, user = build_system_prompt(), build_user_prompt(abstract)
    for attempt in range(1, max_attempts + 1):
        try:
            raw = call_llm(system, user)
            parsed = LLMOutput.model_validate(parse_json(raw))
            result, stats = clean_output(paper_id, abstract, parsed)
            if stats["entities_dropped"] or stats["relations_dropped"]:
                log.info("%s: dropped %d entities and %d relations during cleaning",
                         paper_id, stats["entities_dropped"], stats["relations_dropped"])
            return result
        except (ValueError, ValidationError, json.JSONDecodeError) as e:
            log.warning("%s attempt %d failed: %s", paper_id, attempt, str(e)[:200])
    log.error("%s: giving up after %d attempts", paper_id, max_attempts)
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3, help="how many abstracts to test")
    args = ap.parse_args()

    papers = pd.read_csv(ANN / "to_label.csv").head(args.n)
    results = []
    for row in papers.itertuples():
        res = extract_one(row.paper_id, row.abstract)
        if res is None:
            continue
        results.append(res.model_dump())
        print(f"\n=== {row.paper_id}: {row.title}")
        for e in res.entities:
            print(f"  [{e.type}] {e.text}")
        for r in res.relations:
            print(f"  ({r.head}) -{r.relation}-> ({r.tail})")

    OUT.mkdir(parents=True, exist_ok=True)
    out_path = OUT / f"llm_test_predictions_{PROMPT_VERSION}.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    log.info("Saved %d results to %s", len(results), out_path)


if __name__ == "__main__":
    main()