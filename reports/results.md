# Evaluation Results

## Model Comparison (20-abstract dev gold set; will extend to ~100 abstracts)

| Approach | Entity F1 (span + type) | Entity F1 (span only) | Relation F1 |
|---|---:|---:|---:|
| SciSpaCy baseline v1 (naive) | 0.09 | 0.14 | 0.00 |
| SciSpaCy baseline v2 (name filter) | 0.21 | 0.31 | 0.02 |
| LLM (structured output) | ? | ? | ? |
| LLM + entity resolution | ? | ? | ? |

> **Small-sample caution:** These Day 4 numbers are measured on `20` abstracts (`119` gold entities, `50` gold relations), where one labeling decision can shift F1 by ~1–2 points. Treat them as rough dev baselines; the final comparison on the `~100`-abstract gold set will be more reliable.

---

## Day 4: SciSpaCy Baseline Breakdown (`20` abstracts)

Evaluated with `python src/extraction/baseline_scispacy.py`:

### Baseline v1 (naive): `885` predicted entities vs. `119` gold entities

| Level | Precision | Recall | F1 |
|---|---:|---:|---:|
| Entities (span only, ignore type) | 0.08 | 0.58 | 0.14 |
| Entities (span + type) | 0.05 | 0.36 | 0.09 |
| Relations (head + relation + tail) | 0.00 | 0.02 | 0.00 |
| Method only | 0.04 | 0.69 | 0.08 |
| Task only | 0.10 | 0.09 | 0.10 |
| Dataset only | 0.03 | 0.07 | 0.05 |
| Metric only | 0.50 | 0.19 | 0.28 |

Predictions saved to `data/processed/baseline_predictions.json`.

### Baseline v2 (name filter): `288` predicted entities vs. `119` gold entities

Applies a general name filter (`looks_like_name`) to `Method` and `Dataset` candidates: keeps spans containing uppercase letters, digits, or hyphens, and drops all-lowercase generic phrases and URLs (`Task` and `Metric` still use explicit keyword/regex rules).

| Level | Precision | Recall | F1 |
|---|---:|---:|---:|
| Entities (span only, ignore type) | 0.22 | 0.53 | 0.31 |
| Entities (span + type) | 0.15 | 0.36 | 0.21 |
| Relations (head + relation + tail) | 0.02 | 0.02 | 0.02 |
| Method only | 0.14 | 0.69 | 0.24 |
| Task only | 0.10 | 0.09 | 0.10 |
| Dataset only | 0.17 | 0.07 | 0.10 |
| Metric only | 0.50 | 0.19 | 0.28 |

Predictions saved to `data/processed/baseline_v2_predictions.json`.

---

## Error Analysis (3 Abstracts from `baseline_predictions.json`)

Inspecting the first 3 abstracts (`2005.11401v4`, `2102.04643v1`, `2204.03985v2`) highlights why keyword rules + co-occurrence fail and why an LLM extractor is needed:

1. **Over-prediction of generic words and URLs as `Method` (false positives):**
   - In `2005.11401v4`, SciSpaCy extracted generic terms and verbs such as `"models"`, `"knowledge"`, `"issue"`, `"investigated"`, `"accessed"`, `"evaluate"`, `"specific"`, and `"diverse"` and assigned them `Method`.
   - In `2204.03985v2`, it extracted `"demo"`, `"short video"`, `"capabilities"`, `"cross-examine"`, and even the URL `"https://ibm.box.com/v/emnlp2022-demo"` as `Method`.
   - Because `guess_type()` falls back to `Method` whenever no keyword matches, v1 precision on `Method` drops to `0.04` (and even with the v2 name filter, `Method` precision only reaches `0.14` because capitalized generic words/sentence starters still pass).

2. **Broken multi-word entity boundaries:**
   - In `2102.04643v1`, gold `"Retrieval Augmented Generation"` was split into `"Retrieval"` and `"Augmented"`, gold `"Dense Knowledge Retrieval"` was truncated to `"Dense Knowledge"`, and gold `"DSTC 9"` lost its version number (`"DSTC"`).
   - In `2204.03985v2`, `"retrieval augmented generation"` was broken across `"state-of-the-art retrieval"` and `"generation models"`.

3. **Wrong entity types from brittle keyword matching:**
   - In `2204.03985v2`, real tasks `"slot filling"`, `"fact-checking"`, and `"open domain"` (part of `"open domain question answering"`) were misclassified as `Method` because none of them contain a substring from `TASK_HINTS`.
   - Conversely, in `2005.11401v4`, generic phrases `"tasks"` and `"task-specific architectures"` were mislabeled as `Task` just because they contain `"task"`.

4. **Spurious relations from sentence co-occurrence:**
   - In `2005.11401v4`, `"Wikipedia"` is only the retrieval corpus (`"a dense vector index of Wikipedia"`), not an evaluation benchmark, yet co-occurrence generated false relations such as `(RAG, EVALUATED_ON, Wikipedia)`, `(accessed, EVALUATED_ON, Wikipedia)`, and `(neural retriever, EVALUATED_ON, Wikipedia)`.
   - In `2204.03985v2`, co-occurrence paired misclassified tasks with each other, producing nonsense triples like `(fact-checking, USED_FOR, dialogue)` and `(slot filling, USED_FOR, tasks)`.

5. **Zero coverage of `IMPROVES` relations:**
   - Sentence co-occurrence cannot determine directionality (which method beats which), so `IMPROVES` is not attempted at all (`0.00`–`0.02` relation F1 overall).
