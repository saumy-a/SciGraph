# Results

## Baseline (20 labeled abstracts, 119 gold entities, 50 gold relations)

| Approach | Entity F1 (span) | Entity F1 (span + type) | Relation F1 |
|---|---:|---:|---:|
| SciSpaCy v1 (naive) | 0.14 | 0.09 | 0.00 |
| SciSpaCy v2 (name filter) | 0.31 | 0.21 | 0.02 |
| LLM (structured output) | ? | ? | ? |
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
