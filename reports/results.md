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
