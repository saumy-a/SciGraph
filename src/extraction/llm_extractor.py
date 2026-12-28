"""
LLM extractor with caching, retry-with-backoff, batch modes and quota protection.
(Replaces the Day 7 version.)

Run from the repo root:
    python src/extraction/llm_extractor.py --n 3            # first 3 labeled abstracts
    python src/extraction/llm_extractor.py --all            # all 20 labeled abstracts
    python src/extraction/llm_extractor.py --source full --all
    python src/extraction/llm_extractor.py --source full --sample 300   # year-balanced, recommended

--sample N picks N papers in total, spread evenly over publication years. Papers already extracted
(in the cache) are included for free and processed first; the rest are ordered so that ANY prefix is
balanced across years. If the API quota runs out halfway, what you already have is still an even
sample, not "everything from one month".

Run the same command again later: papers already done come from the cache (zero API calls),
and previously failed papers are retried.

What is new:
  * Rate-limit errors that say "try again in 6m49s" are honored when the wait is short.
  * If the provider asks for a LONG wait (default > 180s) or the error mentions a per-day limit,
    the run STOPS CLEANLY instead of burning ~2 minutes of retries on every remaining paper.
    Progress is saved; rerun after the limit resets.
  * The run also stops after 5 papers fail in a row.

Optional .env settings:
    LLM_MIN_DELAY=2     # seconds between real API calls. For token-per-minute limits use:
                        #   delay >= 60 * tokens_per_call / tokens_per_minute_limit
    LLM_MAX_WAIT=180    # a provider-requested wait longer than this stops the run
"""
import argparse
import json
import logging
import os
import random
import re
import time
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd
from pydantic import ValidationError

import cache
from llm_client import call_llm
from prompts import PROMPT_VERSION, build_system_prompt, build_user_prompt
from schemas import Extraction, LLMOutput, clean_output

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger("llm_extractor")

ANN = Path("data/annotations")
RAW = Path("data/raw/papers.json")
OUT = Path("data/processed")

MIN_DELAY = float(os.getenv("LLM_MIN_DELAY", "2"))
MAX_WAIT = float(os.getenv("LLM_MAX_WAIT", "180"))
MAX_CONSECUTIVE_FAILURES = 5
_last_call = 0.0


class QuotaExhausted(Exception):
    """The provider wants a long wait (e.g. a daily limit). Stop the run; the cache keeps all progress."""


def retry_after_seconds(message: str) -> float | None:
    """Best-effort parse of hints like 'Please try again in 6m49.4s' or 'try again in 45s'."""
    m = re.search(r"try again in\s+(?:(\d+)h)?\s*(?:(\d+)m(?!s))?\s*(?:(\d+(?:\.\d+)?)s)?", message, re.I)
    if not m or not any(m.groups()):
        return None
    hours, minutes, seconds = (float(x) if x else 0.0 for x in m.groups())
    return hours * 3600 + minutes * 60 + seconds


# ---------- API call with spacing and backoff ----------
def call_with_backoff(system: str, user: str, max_retries: int = 5, base_delay: float = 4.0) -> str:
    """Call the LLM. Short temporary errors: wait and retry. Long quota waits: raise QuotaExhausted."""
    global _last_call
    for attempt in range(max_retries + 1):
        wait = MIN_DELAY - (time.time() - _last_call)   # keep a gap between calls
        if wait > 0:
            time.sleep(wait)
        try:
            _last_call = time.time()
            return call_llm(system, user)
        except (RuntimeError, KeyError, ImportError):
            raise                                       # config problems: retrying cannot help
        except Exception as e:                          # provider/network errors
            msg = str(e)
            hint = retry_after_seconds(msg)
            if "per day" in msg.lower() or (hint is not None and hint > MAX_WAIT):
                raise QuotaExhausted(msg[:300]) from e  # waiting a minute will not fix a daily limit
            if attempt == max_retries:
                raise
            delay = (hint + 1) if hint is not None else base_delay * (2 ** attempt) + random.uniform(0, 1)
            log.warning("API error (%s). Retry %d/%d in %.0fs", msg[:500], attempt + 1, max_retries, delay)
            time.sleep(delay)


def parse_json(text: str) -> dict:
    """Parse JSON even if the model wrapped it in ``` fences or added extra words."""
    text = re.sub(r"```(?:json)?", "", text).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("no JSON object found in reply")
    return json.loads(text[start: end + 1])


# ---------- One paper ----------
def make_cache_key(abstract: str) -> str:
    """The key extract_one uses. Also lets us ask 'is this paper already done?' without an API call."""
    provider = os.getenv("LLM_PROVIDER", "gemini").lower()
    model = os.getenv("LLM_MODEL", "")
    effort = os.getenv("LLM_REASONING_EFFORT", "")
    model_key = f"{model}|effort={effort}" if effort else model   # unchanged key when unset: old cache stays valid
    return cache.make_key(provider, model_key, PROMPT_VERSION,
                          build_system_prompt(), build_user_prompt(abstract))


def extract_one(paper_id: str, abstract: str, max_attempts: int = 2) -> tuple[Extraction | None, str]:
    """Returns (result, source) where source is 'cache', 'api' or 'failed'."""
    model = os.getenv("LLM_MODEL", "")
    system, user = build_system_prompt(), build_user_prompt(abstract)
    key = make_cache_key(abstract)

    for attempt in range(1, max_attempts + 1):
        cached = cache.get(key) if attempt == 1 else None   # on a retry, skip the cache
        try:
            raw = cached if cached is not None else call_with_backoff(system, user)
            parsed = LLMOutput.model_validate(parse_json(raw))
            result, stats = clean_output(paper_id, abstract, parsed)
            if cached is None:                               # only cache replies that parsed OK
                cache.put(key, raw, {"paper_id": paper_id, "model": model,
                                     "prompt_version": PROMPT_VERSION})
            if stats["entities_dropped"] or stats["relations_dropped"]:
                log.info("%s: cleaning dropped %d entities, %d relations",
                         paper_id, stats["entities_dropped"], stats["relations_dropped"])
            return result, ("cache" if cached is not None else "api")
        except (RuntimeError, KeyError, ImportError, QuotaExhausted):
            raise
        except (ValueError, ValidationError) as e:           # bad JSON or schema mismatch
            log.warning("%s attempt %d: invalid output (%s)", paper_id, attempt, str(e)[:150])
        except Exception as e:                               # API still failing after all backoff retries
            log.error("%s: API failed after retries (%s)", paper_id, str(e)[:500])
            return None, "failed"
    log.error("%s: invalid output after %d attempts", paper_id, max_attempts)
    return None, "failed"


# ---------- Batch ----------
def load_items(source: str) -> list[tuple[str, str, str]]:
    """Return (paper_id, title, abstract) tuples."""
    if source == "gold":
        df = pd.read_csv(ANN / "to_label.csv")
        return [(r.paper_id, r.title, r.abstract) for r in df.itertuples()]
    papers = json.loads(RAW.read_text(encoding="utf-8"))
    return [(p["id"], p["title"], p["abstract"]) for p in papers]


def balanced_selection(items: list[tuple[str, str, str]], n_total: int, seed: int = 42) -> list[tuple[str, str, str]]:
    """Choose n_total papers spread evenly over publication years.

    1. Papers already in the cache (already paid for) are always included, and come first.
    2. Remaining slots are filled one at a time from whichever year currently has the FEWEST papers,
       choosing randomly (fixed seed) inside that year.
    Because of step 2, any prefix of the processing order is balanced across years.
    """
    year_of = {p["id"]: (p.get("published") or "unknown")[:4]
               for p in json.loads(RAW.read_text(encoding="utf-8"))}
    done, todo_by_year = [], defaultdict(list)
    for item in items:
        if cache.get(make_cache_key(item[2])) is not None:
            done.append(item)
        else:
            todo_by_year[year_of.get(item[0], "unknown")].append(item)

    rng = random.Random(seed)
    for lst in todo_by_year.values():
        rng.shuffle(lst)

    counts = Counter(year_of.get(it[0], "unknown") for it in done)
    new_order = []
    while len(done) + len(new_order) < n_total and any(todo_by_year.values()):
        year = min((y for y, lst in todo_by_year.items() if lst), key=lambda y: (counts[y], y))
        new_order.append(todo_by_year[year].pop())
        counts[year] += 1

    log.info("Sample: %d already done (free) + %d new to extract", len(done), len(new_order))
    log.info("Papers per year once complete: %s", dict(sorted(counts.items())))
    return done + new_order


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["gold", "full"], default="gold")
    ap.add_argument("--n", type=int, default=3, help="number of papers (default 3)")
    ap.add_argument("--all", action="store_true", help="process every paper in the source")
    ap.add_argument("--sample", type=int, help="year-balanced sample of N papers in total (needs --source full)")
    args = ap.parse_args()

    items = load_items(args.source)
    if args.sample:
        if args.source != "full":
            ap.error("--sample only works with --source full")
        items = balanced_selection(items, args.sample)
    elif not args.all:
        items = items[: args.n]

    results, failed, sources = [], [], Counter()
    stop_reason, streak = None, 0
    started = time.time()
    try:
        for i, (pid, title, abstract) in enumerate(items, 1):
            try:
                res, src = extract_one(pid, abstract)
            except QuotaExhausted as e:
                stop_reason = f"provider quota exhausted: {str(e)[:200]}"
                break
            sources[src] += 1
            if res is None:
                failed.append(pid)
                streak += 1
                if streak >= MAX_CONSECUTIVE_FAILURES:
                    stop_reason = f"{streak} papers failed in a row"
                    break
                continue
            streak = 0
            results.append(res.model_dump())
            log.info("[%d/%d] %s | %d entities, %d relations | %s",
                     i, len(items), pid, len(res.entities), len(res.relations), src)
    finally:                                                 # save even if you press Ctrl+C
        OUT.mkdir(parents=True, exist_ok=True)
        out_path = OUT / f"llm_predictions_{args.source}_{PROMPT_VERSION}.json"
        out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
        if failed:
            (OUT / f"llm_failures_{args.source}_{PROMPT_VERSION}.json").write_text(
                json.dumps(failed, indent=2), encoding="utf-8")

        print("\n" + "=" * 50)
        print(f"Papers processed : {len(results)} OK, {len(failed)} failed")
        print(f"From cache       : {sources['cache']}")
        print(f"Real API calls   : {sources['api']}")
        print(f"Time             : {time.time() - started:.0f}s")
        print(f"Saved to         : {out_path}")
        if stop_reason:
            print(f"\nSTOPPED EARLY    : {stop_reason}")
            print("Progress is saved. Rerun the same command after the limit resets; "
                  "finished papers come from the cache at no cost.")
        if failed:
            print(f"Failed IDs       : {failed}  (rerun the same command to retry only these)")


if __name__ == "__main__":
    main()
