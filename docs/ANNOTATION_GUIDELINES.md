# Annotation Guidelines

These rules define what counts as a correct label. Follow them consistently for every abstract. Consistency matters more than perfection, because your evaluation is only as good as your labels.

## Files you fill in

- `data/annotations/to_label.csv`: read-only, the abstracts.
- `data/annotations/entities.csv`: one row per entity (`paper_id, entity_text, entity_type`).
- `data/annotations/relations.csv`: one row per relation (`paper_id, head, relation, tail`).

Write `entity_text` exactly as it appears in the abstract (same spelling and capitalisation).

## Entity types

### Method
A named model, algorithm, technique, framework or system that the paper proposes, uses or compares against.
- Label: `BERT`, `RAG-Fusion`, `LoRA`, `BM25`, `GPT-4`, `Self-RAG`
- Do NOT label: generic phrases like "our approach", "the proposed method", "neural networks", "large language models" (too generic)

### Task
The problem being solved or the NLP/ML task addressed.
- Label: `question answering`, `summarization`, `fact verification`, `open-domain QA`
- Do NOT label: very broad fields such as "NLP" or "machine learning"

### Dataset
A named benchmark, corpus or dataset.
- Label: `Natural Questions`, `SQuAD`, `HotpotQA`, `MS MARCO`
- Do NOT label: "a new dataset", "our benchmark" (unless it has a name, e.g. `RAGBench`)

### Metric
A named evaluation measure.
- Label: `F1`, `Exact Match`, `BLEU`, `ROUGE-L`, `accuracy`, `recall@10`
- Do NOT label: vague words like "performance" or "quality"

## Relation types

All relations must be explicitly supported by the abstract. Do not infer from your own knowledge.

| Relation | Head | Tail | Use when |
|---|---|---|---|
| `EVALUATED_ON` | Method | Dataset | The abstract says the method was tested or evaluated on the dataset |
| `USED_FOR` | Method | Task | The method is applied to or designed for the task |
| `IMPROVES` | Method | Method | The abstract says one method outperforms or improves on another |

For `IMPROVES`: head is the better method, tail is the one it beats. Example: "X outperforms BM25" gives `X, IMPROVES, BM25`.

## General rules

1. **Explicit only.** If the abstract does not say it, do not label it.
2. **Exact text.** Copy the entity as written. Do not fix spelling or expand abbreviations.
3. **One row per unique entity per paper.** If "BERT" appears three times, label it once.
4. **Abbreviations.** If the abstract writes "Retrieval-Augmented Generation (RAG)", label the form used most in the text. If both appear in meaningful places, label both as separate rows.
5. **Keep names whole.** Label `Natural Questions`, not `Natural` and `Questions`. Include version numbers: `GPT-4`, not `GPT`.
6. **When unsure, skip it** and write the paper_id and doubt in `notes.txt`. Review these later, so your rules stay consistent.
7. **Label in one sitting per batch** (e.g., 10 abstracts at a time) so your judgment stays consistent.

## Worked example

> "We propose RAG-Fusion, which improves question answering over BM25 and Dense Passage Retrieval, achieving a higher F1 on Natural Questions and HotpotQA."

**entities.csv**
| paper_id | entity_text | entity_type |
|---|---|---|
| 2401.00001 | RAG-Fusion | Method |
| 2401.00001 | BM25 | Method |
| 2401.00001 | Dense Passage Retrieval | Method |
| 2401.00001 | question answering | Task |
| 2401.00001 | F1 | Metric |
| 2401.00001 | Natural Questions | Dataset |
| 2401.00001 | HotpotQA | Dataset |

**relations.csv**
| paper_id | head | relation | tail |
|---|---|---|---|
| 2401.00001 | RAG-Fusion | USED_FOR | question answering |
| 2401.00001 | RAG-Fusion | IMPROVES | BM25 |
| 2401.00001 | RAG-Fusion | IMPROVES | Dense Passage Retrieval |
| 2401.00001 | RAG-Fusion | EVALUATED_ON | Natural Questions |
| 2401.00001 | RAG-Fusion | EVALUATED_ON | HotpotQA |

## Tricky cases

| Situation | Decision |
|---|---|
| "GPT-4 and LLaMA-2 are evaluated on X" | Both are Methods; both `EVALUATED_ON` X |
| "retrieval" or "RAG" as a general idea | Label `RAG` as Method only if the paper treats it as a named technique; skip generic uses |
| A metric mentioned without a dataset | Label the Metric entity; no relation needed |
| "state-of-the-art baselines" (unnamed) | Skip |
| Dataset named only as a type ("medical QA data") | Skip unless it has a proper name |

## Time budget

About 10 to 15 minutes per abstract at first, speeding up to about 5 minutes. 20 abstracts should take 2 to 3 hours in total. Split it over a few sittings.

## Checklist before you finish

- [ ] All 20 abstracts labeled
- [ ] Entity text matches the abstract exactly
- [ ] Every relation's head and tail also exists in `entities.csv` for that paper
- [ ] Doubts listed in `notes.txt`
- [ ] Files committed to Git
