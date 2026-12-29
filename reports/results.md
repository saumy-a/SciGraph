# Results

## Baseline (20 labeled abstracts, 119 gold entities, 50 gold relations)

| Approach | Entity F1 (span) | Entity F1 (span + type) | Relation F1 |
|---|---:|---:|---:|
| SciSpaCy v1 (naive) | 0.14 | 0.09 | 0.00 |
| SciSpaCy v2 (name filter) | 0.31 | 0.21 | 0.02 |
| LLM prompt v1 (`openai/gpt-oss-120b`) | 0.54 | 0.54 | 0.38 |
| LLM prompt v2 (`openai/gpt-oss-120b`) | 0.74 | 0.74 | 0.57 |
| LLM + entity resolution | ? | ? | ? |

### Per-type breakdown (Baseline v2, `288` predicted vs. `119` gold entities)

| Level | Precision | Recall | F1 |
|---|---:|---:|---:|
| Entities (span only, ignore type) | 0.22 | 0.53 | 0.31 |
| Entities (span + type) | 0.15 | 0.36 | 0.21 |
| Relations (head + relation + tail) | 0.02 | 0.02 | 0.02 |
| Method only | 0.14 | 0.69 | 0.24 |
| Task only | 0.10 | 0.09 | 0.10 |
| Dataset only | 0.17 | 0.07 | 0.10 |
| Metric only | 0.50 | 0.19 | 0.28 |

## Baseline error analysis

From `reports/baseline_failures.md` and `data/processed/baseline_v2_predictions.json`:

1. **Junk generic phrase passing the name filter (`2005.11401v4`):** Predicted `'state-of-the-art results'` and `'Pre-trained models'` as entities — hyphens and capitalization let generic phrases bypass the `looks_like_name()` filter.
2. **Wrong entity type from keyword fallback (`2104.08610v1`, `2204.03985v2`):** Named datasets (`'KILT'`, `'T-REx'`, `'zsRE'`) and task `'fact-checking'` were typed as `Method` because none matched the fixed `DATASET_HINTS` or `TASK_HINTS` lists, falling back to `Method`.
3. **Named dataset missed (`2102.04643v1`, `2310.09089v2`):** `'DSTC 9'` was truncated to `'DSTC'` (breaking exact match), while `'ChiMed'` and `'Huatuo-26M'` were missed entirely because `en_core_sci_md` is trained on biomedical text rather than ML/NLP benchmarks.
4. **Lowercase `Task` missed (`2005.11401v4`, `2104.08610v1`):** `'open domain QA'`, `'language generation'`, and `'slot filling'` were missed because SciSpaCy skipped/split lowercase phrases and `TASK_HINTS` lacked those phrases.
5. **Wrong and missing relations (`2104.08610v1`, `2209.14290v1`):** Mistyping `'KILT'` as `Method` caused sentence co-occurrence to emit `(KILT, USED_FOR, slot filling tasks)` instead of `(RAG, EVALUATED_ON, KILT)`, while `(FiD-Light, IMPROVES, FiD)` was missed because the baseline never attempts `IMPROVES`.

## Notes
- v2 filter uses general rules (capitalization, acronyms, hyphens, digits) but was written after seeing v1 results on the same 20 abstracts.
- Only 20 abstracts so far; the final evaluation will use ~100.

## LLM prompt v1 first impressions (`--n 3`, `openai/gpt-oss-120b` via Groq)

Tested `python src/extraction/llm_extractor.py --n 3` (`data/processed/llm_test_predictions_v1.json`) against `2005.11401v4`, `2102.04643v1`, and `2204.03985v2`:

1. **Zero generic junk or hallucinations:** `clean_output()` dropped `0` entities and `0` relations across all 3 abstracts, and none of SciSpaCy's generic noise (`"models"`, `"NLP"`, `"tasks"`, `"demo"`) appeared.
2. **Span boundaries differ on abbreviations and long task names:** In `2005.11401v4`, the LLM returned `'retrieval-augmented generation (RAG)'` instead of `'RAG'` (which breaks exact-match on both the entity and its `USED_FOR` relations), and in `2102.04643v1` it picked the track title `'Task-oriented Conversational Modeling with Unstructured Knowledge Access'` instead of `'task-oriented dialog'`.
3. **Conservative recall on lowercase/generic-looking names (`2204.03985v2`):** It skipped `'retrieval augmented generation'` (likely filtered out by the "names, not categories" rule), which caused all `5` `USED_FOR` relations in that paper to be missed, and also missed `'accuracy'` (`Metric`) and `'knowledge-intensive language tasks'` (`Task`).
4. **Accurate, non-hallucinated relations (though conservative):** Every extracted relation has the right direction (`Method -> Task` and `(Dense Knowledge Retrieval, EVALUATED_ON, DSTC 9)`), with no spurious `(RAG, EVALUATED_ON, Wikipedia)` link; it missed `(Retrieval Augmented Generation, EVALUATED_ON, DSTC 9)` in `2102.04643v1`, and `IMPROVES` has not been tested yet (0 gold `IMPROVES` in the first 3 abstracts).


## Day 7: Caching, retries, and 20-abstract timing (`openai/gpt-oss-120b` via Groq)

- **Success rate:** `20 / 20` labeled abstracts succeeded on the first run (`0` failed; `1` abstract `2403.04317v2` had `1` entity and `1` relation dropped by `clean_output()`).
- **Cache check:** Second `--all` run returned `From cache: 20, Real API calls: 0` in `0s` (`20` JSON files in `data/cache/llm/`).
- **Timing & rate limits:** `7s` for the first `3` papers + `197s` for the remaining `17` papers (`204s` / `~3.4 min` total for `20` papers, `~10.2s/paper`). With `LLM_MIN_DELAY=2`, Groq returned `429 Too Many Requests` frequently and exponential backoff handled every retry automatically.
- **Day 10 estimate:** At `~3.4 min` per 20 papers, all `3,471` collected abstracts would take `~9.8 hours` (and may hit Groq daily token/request limits). Before Day 10, raise `LLM_MIN_DELAY` (e.g., `5`–`10`s), check Groq's daily limits (or consider `openai/gpt-oss-20b` / splitting across days with the cache).

## Day 8: LLM prompt v1 evaluation & observations (`reports/llm_predictions_gold_v1_failures.md`)

1. **Big jump over baseline:** Typed Entity F1 rose from `0.21` (SciSpaCy v2) to `0.54`, and Relation F1 rose from `0.02` to `0.38`. `Entities (span)` and `Entities (span + type)` are both `0.54`, showing the LLM almost always assigns the right type when it gets the span right (`Dataset` F1 `0.74`, `EVALUATED_ON` F1 `0.67`, `IMPROVES` F1 `0.50`).
2. **Parenthetical abbreviations (`Full Name (ABBR)`) are the #1 exact-match killer:** In 9+ papers (`2005.11401v4`, `2305.15344v1`, `2403.04317v2`, `2104.08610v1`, `2612.01132v1`, `2310.09089v2`, `2611.41053v1`, `2109.07263v2`), the LLM extracted `'Retrieval-Augmented Generation (RAG)'` or `'Supervised Fine-tuning (SFT)'` instead of `'RAG'` / `'SFT'` — which also breaks every relation using that entity (`USED_FOR` F1 is `0.20`).
3. **Trailing generic words attached to names:** In `2104.08610v1`, the LLM included `'KGI0 system'`, `'KILT benchmark'`, and `'zsRE dataset'` instead of `'KGI0'`, `'KILT'`, and `'zsRE'`.
4. **Some generic/descriptive phrases still extracted as `Method`:** Examples include `'parametric seq2seq models'` and `'task-specific retrieve-and-extract architectures'` (`2005.11401v4`), `'multi-layer completeness framework'` (`2611.41053v1`), and `'outcome-supervised reinforcement learning'` (`2505.17447v1`).
5. **Named `Metric` entities are under-extracted (`0.32` F1) or over-qualified:** Missed metrics like `'query latency'`, `'top-ranked provenance precision'` (`2209.14290v1`), `'Context Recall'`, `'Faithfulness'`, `'Answer Relevance'` (`2508.05660v1`), and `'response-level completeness'` (`2611.41053v1`); added extra modifiers in `2611.39967v1` (`'average answer accuracy'`, `'trajectory-level correctness-discrimination AUROC'`).
6. **Occasional over-eager relations:** In `2403.04317v2`, extracted `(MAC) -IMPROVES-> (RAGs)` from *"combined with and improve"* (augmentation, not beating); in `2505.17447v1`, typed `'retrieval-augmented generation'` as `Task` instead of `Method`.

## Day 9: Prompt tuning log (`20` dev abstracts; final held-out eval on abstracts `21`–`100`)

| Version | What changed | Entity F1 (span+type) | Relation F1 |
|---|---|---:|---:|
| v1 | Initial prompt + 2 invented few-shot examples | 0.54 | 0.38 |
| v2 | Added abbreviation-only rule (`ABBR` not `Full Name (ABBR)`), stripped trailing generic words (`system`, `dataset`, `benchmark`), added metric examples, tightened `IMPROVES` to explicit head-to-head outperformance, added 3rd invented few-shot example | 0.74 | 0.57 |

- **Per-type gains in `v2`:** `Method` F1 `0.51 -> 0.87`, `Dataset` F1 `0.74 -> 0.91` (`1.00` recall), `Metric` F1 `0.32 -> 0.51`, `EVALUATED_ON` F1 `0.67 -> 0.97`, `USED_FOR` F1 `0.20 -> 0.37`.
- **Decision:** Freeze `PROMPT_VERSION = "v2"` for the full dataset run (Day 10). Note that `v2` was tuned on the 20-abstract dev set; final unbiased numbers will come from the held-out `~100`-abstract evaluation set (Days 25–27).

## Day 21: Cypher safety guard & NL2Cypher evaluation (`300`-paper graph)

- **Safety guard tests (`pytest tests/ -v`):** `17 / 17` passed (`cypher_guard.py` blocks writes, procedure calls, comments, backticks, multi-statement queries; `neo4j_client.read()` enforces a read-only transaction as a second layer).
- **20-question NL2Cypher test (`reports/nl2cypher_eval.csv`, `LLM_MIN_DELAY=7`):**
  - **Ran without error:** `20 / 20` (`100%`)
  - **Judged correct:** `19 / 20` (`95%`)
- **Notable issues / edge cases:**
  1. **Nested `paper_ids` on aggregation (Q19):** `collect(r.papers)` returns a list of lists rather than a flat list of IDs, so `paper_ids_from()` skips them and returns `0` supporting papers.
  2. **Non-distinct count (Q14):** `count(p)` instead of `count(DISTINCT p)` could double-count if an entity name exists under multiple labels (though `'chatbot arena'` only exists as `Dataset`, so the count `1` was unaffected).
  3. **Rate-limit sensitivity at default spacing:** With default `LLM_MIN_DELAY=2`, `6 / 20` questions failed with Groq `429` RPM errors; setting `LLM_MIN_DELAY=7` resolved all `6`.

## Held-out evaluation & 300-paper graph summary

| Approach | Split | Papers | Entity F1 (span) | Entity F1 (span + type) | Relation F1 |
|---|---|---:|---:|---:|---:|
| SciSpaCy v1 (naive) | held-out | 40 | 0.13 | 0.09 | 0.00 |
| SciSpaCy v2 (name filter) | held-out | 40 | 0.30 | 0.25 | 0.01 |
| LLM v2 (`openai/gpt-oss-120b`) | held-out | 40 | 0.77 | 0.77 | 0.48 |
| LLM v2 (`openai/gpt-oss-120b`) | dev | 20 | 0.73 | 0.73 | 0.55 |

- **Held-out per-type (`LLM v2`, `203` gold entities, `51` gold relations):** `Method: 0.85`, `Dataset: 0.83`, `Metric: 0.75`, `Task: 0.53`; `IMPROVES: 0.72`, `EVALUATED_ON: 0.55`, `USED_FOR: 0.36`.
- **Cleaning & resolution (`300` papers, `--no-embed`):** `1,490 -> 1,484` cleaned entities (`6` generic `llm`/`llms` dropped), `1,483` after resolution (`436` Methods, `211` Tasks, `147` Datasets, `175` Metrics, `624` relations).
- **Graph analytics (`reports/`):** Top PageRank entities are `Chatbot Arena` (`0.0184`, `17` incoming), `RAG` (`0.0107`, `20` incoming), and `question answering` (`0.0081`, `14` incoming). Louvain found communities led by RAG/QA (`95` nodes), LLM Arena benchmarks (`32` nodes), and hallucination/enterprise RAG (`29` nodes). Note: `--no-embed` was used for resolution to fit the timeline, so semantic-only paraphrases remain unmerged.
