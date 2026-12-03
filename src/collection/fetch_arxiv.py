"""
Day 2: Collect arXiv abstracts for the project topic.

Run from the repo root:
    python src/collection/fetch_arxiv.py

Why date windows? Deep paging on the arXiv API can be flaky. Splitting the
search into quarterly windows keeps each request small and reliable, and the
script can be re-run safely because results are de-duplicated by paper ID.
"""
import json
import logging
import time
from datetime import date
from pathlib import Path

import arxiv

# ---------- Config ----------
TOPIC_QUERY = 'abs:"retrieval-augmented generation"'
CATEGORIES = "(cat:cs.CL OR cat:cs.IR OR cat:cs.AI OR cat:cs.LG)"
START_YEAR = 2020
END_YEAR = date.today().year
TARGET_COUNT = 3000          # stop once we have this many
MIN_ABSTRACT_CHARS = 300     # skip very short abstracts
OUT_PATH = Path("data/raw/papers.json")

QUARTERS = [("0101", "0331"), ("0401", "0630"), ("0701", "0930"), ("1001", "1231")]

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.getLogger("fetch_arxiv")


def load_existing() -> dict:
    """Load already-collected papers so re-runs don't start from zero."""
    if OUT_PATH.exists():
        with open(OUT_PATH, encoding="utf-8") as f:
            return {p["id"]: p for p in json.load(f)}
    return {}


def save(papers: dict) -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(list(papers.values()), f, indent=2, ensure_ascii=False)


def main() -> None:
    client = arxiv.Client(page_size=100, delay_seconds=3, num_retries=5)
    papers = load_existing()
    log.info("Starting with %d existing papers", len(papers))

    for year in range(START_YEAR, END_YEAR + 1):
        for start, end in QUARTERS:
            if len(papers) >= TARGET_COUNT:
                break

            window = f"submittedDate:[{year}{start}0000 TO {year}{end}2359]"
            query = f"{TOPIC_QUERY} AND {CATEGORIES} AND {window}"
            search = arxiv.Search(
                query=query,
                max_results=1000,
                sort_by=arxiv.SortCriterion.SubmittedDate,
            )

            added = 0
            try:
                for r in client.results(search):
                    pid = r.get_short_id()
                    abstract = r.summary.replace("\n", " ").strip()
                    if pid in papers or len(abstract) < MIN_ABSTRACT_CHARS:
                        continue
                    papers[pid] = {
                        "id": pid,
                        "title": r.title.replace("\n", " ").strip(),
                        "abstract": abstract,
                        "authors": [a.name for a in r.authors],
                        "published": r.published.strftime("%Y-%m-%d"),
                        "category": r.primary_category,
                    }
                    added += 1
            except Exception as e:  # network hiccup: save progress and move on
                log.warning("Window %s Q%s failed: %s", year, start, e)
                time.sleep(10)

            save(papers)  # checkpoint after every window
            log.info("%s %s-%s: +%d (total %d)", year, start, end, added, len(papers))

    log.info("Done. Total papers: %d -> %s", len(papers), OUT_PATH)

    # Quick stats for sanity checking
    years = {}
    for p in papers.values():
        years[p["published"][:4]] = years.get(p["published"][:4], 0) + 1
    log.info("Papers per year: %s", dict(sorted(years.items())))


if __name__ == "__main__":
    main()