# Automated Knowledge Graph Construction from Research Papers using NLP and Large Language Models

**Name:** [FILL]  **University / Course:** [FILL]  **Company / Mentor:** [FILL]
**Internship period:** 01/12/2026 to 31/12/2026  **Repository:** https://github.com/saumy-a/SciGraph

---

## Abstract
Thousands of AI papers are published on arXiv every week, making it difficult to track which methods are applied to which tasks, evaluated on which datasets, and measured by which metrics. SciGraph automates this pipeline for Retrieval-Augmented Generation (RAG) research. Starting from 3,471 collected arXiv abstracts (2020–2026), we extract a year-balanced sample of 300 papers using an LLM (`openai/gpt-oss-120b` via Groq) with Pydantic schema validation, disk caching, and hallucination filtering, followed by entity cleaning and string/acronym entity resolution (`--no-embed`). The resolved graph (300 papers, 969 unique entity nodes, 624 relationships) is stored in Neo4j AuraDB and analyzed using PageRank, Louvain community detection, and yearly share trends. A read-only natural-language-to-Cypher query engine and a 5-tab Streamlit dashboard allow users to explore entities and ask questions with supporting paper citations. On a 40-abstract held-out evaluation set (203 gold entities, 51 gold relations), the LLM extractor achieved **0.77 Entity F1** and **0.48 Relation F1**, substantially outperforming the SciSpaCy v2 baseline (**0.25 Entity F1**, **0.01 Relation F1**). Key limitations include abstract-only scope, a 300-paper API-bounded sample, and single-annotator exact-match evaluation.

## 1. Introduction
**1.1 Problem.** Thousands of research papers appear every week, and it is hard to see which methods are
applied to which tasks, tested on which datasets and measured by which metrics.
**1.2 Objective.** Turn unstructured abstracts into a structured, queryable knowledge graph.
**1.3 Scope.** One topic (Retrieval-Augmented Generation across `cs.CL`, `cs.IR`, `cs.AI`, `cs.LG`), abstracts only, 4 entity types (`Method`, `Task`, `Dataset`, `Metric`), 3 relation types (`EVALUATED_ON`, `USED_FOR`, `IMPROVES`), a year-balanced sample of 300 papers (from 3,471 collected).
**1.4 Contributions.** (1) an end-to-end pipeline; (2) a comparison of a classical baseline and an LLM
extractor on hand-labeled data; (3) entity resolution with safety guards; (4) a read-only natural-language
query interface; (5) a dashboard.

## 2. Background
Short paragraphs, each with one or two references: named entity recognition and relation extraction;
knowledge graphs and graph databases; using LLMs for structured extraction; entity resolution; PageRank and
community detection. Suggested references (check the details before citing):
- Lewis et al., 2020, *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks* (the topic area; arXiv 2005.11401)
- Neumann et al., 2019, *ScispaCy: Fast and Robust Models for Biomedical Natural Language Processing*
- Reimers and Gurevych, 2019, *Sentence-BERT* (only if you used embeddings in the final run)
- Page et al., 1999, *The PageRank Citation Ranking*
- Blondel et al., 2008, *Fast unfolding of communities in large networks* (Louvain)

## 3. System design
**3.1 Architecture.** [FILL: insert a diagram: arXiv API, extraction, cleaning, resolution, Neo4j, analytics,
query interface, dashboard.]
**3.2 Graph schema.** Nodes: Paper, Method, Task, Dataset, Metric. Relationships: MENTIONS, EVALUATED_ON,
USED_FOR, IMPROVES (relationships store the ids of supporting papers). Explain why one relationship per
pair of entities rather than one per paper.
**3.3 Design decisions.** Abstracts only (scope); small schema (annotation consistency); two extractors
(measurable improvement); cache and backoff (API limits); read-only queries (safety).

## 4. Implementation
For each module, 3 to 5 sentences: what it does, the key idea, one thing that went wrong and how you fixed it.
- **4.1 Data collection:** arXiv API, quarterly date windows, deduplication, checkpointing. Dataset: `3,471` papers collected (`2020–2026`); year-balanced `300`-paper sample (`2020: 1`, `2021: 7`, `2022: 8`, `2023: 78`, `2024: 78`, `2025: 78`, `2026: 50`) extracted for the graph.
- **4.2 Baseline extraction:** SciSpaCy (`en_core_sci_md`) spans plus keyword typing and sentence co-occurrence relations; v1 (naive) and v2 (proper-name filter).
- **4.3 LLM extraction:** prompt with rules and invented few-shot examples, JSON output, Pydantic validation,
  hallucination filter (entities must appear in the abstract), caching, backoff, quota handling. Model: `openai/gpt-oss-120b` (Groq).
- **4.4 Cleaning and entity resolution:** normalization, acronym matching, fuzzy matching (threshold `92`),
  digit guard (`GPT-3` vs `GPT-4`), manual overrides. Embedding stage: not used in the final run (`--no-embed`) to fit the project timeline; noted as a limitation.
- **4.5 Graph storage and analytics:** Neo4j constraints, idempotent loading, PageRank, Louvain, trends.
- **4.6 Query interface:** schema-aware prompt, safety guard (string checks plus read-only transaction), one
  self-correction attempt, answers taken from the database only.
- **4.7 Dashboard:** Ask, Explore graph, Analytics, Evaluation, About.

## 5. Evaluation
**5.1 Setup.** Gold set: `60` abstracts (`322` entities, `101` relations) following written guidelines (`docs/ANNOTATION_GUIDELINES.md`). The first `20` (**dev**) were used while tuning the prompt; the other `40` (**held-out**) were never used for tuning and were labeled blind without looking at any model output. Metrics: precision, recall and F1 by exact match after lowercasing and trimming punctuation; entities scored with and without type; relations scored on head, relation and tail.
**5.2 Extraction results.**

| Approach | Split | Papers | Entity F1 (span) | Entity F1 (span + type) | Relation F1 |
|---|---|---:|---:|---:|---:|
| SciSpaCy v1 | held-out | 40 | 0.13 | 0.09 | 0.00 |
| SciSpaCy v2 | held-out | 40 | 0.30 | 0.25 | 0.01 |
| LLM (`v2`) | held-out | 40 | 0.77 | 0.77 | 0.48 |
| LLM (`v2`) | dev | 20 | 0.73 | 0.73 | 0.55 |

On the 40-paper held-out split, the LLM (`v2`) beats SciSpaCy v2 by `+0.52` typed Entity F1 (`0.77` vs `0.25`) and `+0.47` Relation F1 (`0.48` vs `0.01`). Identical span-only and span+type F1 (`0.77`) shows that when the LLM locates the right span, it almost always assigns the right type. `Method` (`0.85` F1) and `Dataset` (`0.83` F1, `1.00` recall) are the strongest entity types, while `Task` (`0.53` F1) and `USED_FOR` (`0.36` F1) are hardest due to phrasing differences (e.g., long descriptive task phrases vs. short canonical labels).
**5.3 Prompt tuning log.**

| Version | What changed | Entity F1 (dev, span+type) | Relation F1 (dev) |
|---|---|---:|---:|
| v1 | Initial prompt + 2 invented few-shot examples | 0.54 | 0.38 |
| v2 | Abbreviation-only rule, strip trailing generic words (`system`/`dataset`), metric examples, strict `IMPROVES`, 3rd invented example | 0.73 | 0.55 |

**5.4 Error analysis.** See `reports/results.md` and `reports/llm_predictions_full_v2_failures.md`. Main patterns: (1) task phrasing granularity (`Task-oriented Conversational Modeling with Unstructured Knowledge Access` vs `task-oriented dialog`); (2) missed lowercase generic-looking methods/tasks (`retrieval augmented generation` in `2204.03985v2`); (3) over-eager `EVALUATED_ON` links (`0.42` precision, `0.80` recall on held-out) when a corpus is mentioned alongside a model.
**5.5 Entity resolution.** On `300` papers (`1,490` raw -> `1,484` cleaned entities), `--no-embed` resolution produced `969` unique nodes (`436` Methods, `211` Tasks, `147` Datasets, `175` Metrics) and `624` relations (`20` lines in `reports/merge_edges.csv`).
**5.6 Graph quality spot check.** [FILL: check 5–10 relationships from `verification_queries.cypher` against abstracts and record X of N correct.]
**5.7 Query interface.** `17/17` Cypher safety guard unit tests pass (`tests/test_cypher_guard.py`). On the 20-question template suite (`reports/nl2cypher_eval.csv`) with `LLM_MIN_DELAY=7`, `20/20` (`100%`) ran without error and `19/20` (`95%`) were judged correct (Q19 returned nested `collect(r.papers)` lists before `nl2cypher.py` was patched to flatten strings; default `LLM_MIN_DELAY=2` hit Groq `429` RPM on `6/20` queries).

## 6. Analysis of the graph
**6.1 Most influential entities (PageRank).** Top PageRank nodes in `reports/analytics_pagerank.csv` are `Chatbot Arena` (`0.0184`, `17` incoming), `RAG` (`0.0107`, `20` incoming), `Column Vocabulary Association` (`0.0084`, `9` incoming), `question answering` (`0.0081`, `14` incoming), and `multi-hop question answering` (`0.0073`, `9` incoming). Because edges point `Method -> Dataset`, `Method -> Task`, and `better Method -> baseline`, PageRank reflects what the graph points at (heavily used benchmarks, tasks, and baselines), not which method is best.
**6.2 Communities.** Louvain detected communities led by: `#0` (`95` nodes: general RAG & QA/code tasks), `#1` (`32` nodes: Chatbot Arena LLM benchmarks — GPT-4o, DeepSeek-V3), `#2` (`29` nodes: hallucination detection & domain QA — NoMIRACL, GroUSE, RealHall), `#4` (`22` nodes: KILT/slot-filling — FiD, T-REx, zsRE), `#5` (`22` nodes: multi-hop & domain QA — HotpotQA, COVID-19).
**6.3 Trends.** Using share of papers per year (`reports/trends_method.csv`, `reports/trends_dataset.csv`, based on `78` papers/yr in 2023–2025 and `50` in 2026): `GPT-4` share peaked in 2023 (`11.5%`, `9/78`) and fell in 2024 (`7.7%`, `6/78`) as newer models appeared; `KILT` dropped from `28.6%` (`2/7` in 2021) and `25.0%` (`2/8` in 2022) to `1.3%` (`1/78` in 2023) as newer RAG benchmarks emerged; `BM25` rose from `1.3%` (`1/78` in 2025) to `6.0%` (`3/50` in 2026) as a hybrid-retrieval baseline.

## 7. Limitations
- Abstracts only; small schema; one topic.
- Dataset of `300` papers (out of `3,471` collected), limited by LLM API rate limits.
- Held-out set of `40` abstracts (`20` dev), one annotator, no inter-annotator agreement, exact-match scoring.
- Scores on the dev set are optimistic because the prompt was tuned on it.
- The LLM can miss or mislabel entities, and reasoning-model output varies a little between runs.
- Entity resolution used `--no-embed` (no semantic embeddings), so paraphrased variants remain unmerged; manual review mitigates but does not remove this.

## 8. Future work
Full-text PDFs; more entity and relation types; a larger gold set with a second annotator; fine-tuning a
dedicated extraction model; a better entity linker; evaluating with partial-match scoring.

## 9. Conclusion
We built an end-to-end knowledge graph pipeline from arXiv abstracts to a live Neo4j AuraDB database and Streamlit dashboard. On a 40-abstract held-out evaluation set, structured LLM extraction (`openai/gpt-oss-120b`) achieved `0.77` Entity F1 and `0.48` Relation F1, beating the SciSpaCy v2 baseline (`0.25` Entity F1, `0.01` Relation F1). The read-only NL-to-Cypher engine passed `17/17` safety guard tests and `20/20` template queries (`19/20` judged correct) with supporting paper citations. Combining schema-validated LLM extraction, disk caching, and graph analytics provides a practical, reproducible way to track fast-moving research areas like RAG.

## References
[FILL: list the sources you actually cited.]

## Appendices
A. Annotation guidelines (`ANNOTATION_GUIDELINES.md`)  B. Final extraction prompt (`src/extraction/prompts.py`)
C. Graph schema and Cypher examples  D. Dashboard screenshots  E. Full test-question list and results