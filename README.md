# SciGraph: a knowledge graph of research papers

SciGraph reads research-paper abstracts from arXiv, extracts **methods, tasks, datasets and metrics** and the
relationships between them (**evaluated on**, **used for**, **improves**), stores everything in a **Neo4j**
knowledge graph, and lets you explore it visually or ask questions in plain English.

> Example question: *"Which methods were evaluated on Natural Questions?"* The answer comes back as a table of
> methods with links to the supporting papers.

**Live demo:** [FILL: link, or remove this line if not deployed]
**Demo video:** [FILL: link]

![Dashboard screenshot](docs/screenshot.png)  <!-- [FILL: add a screenshot at docs/screenshot.png] -->

## What it does

| Stage | What happens | Code |
|---|---|---|
| 1. Collect | Downloads abstracts on one topic from the arXiv API | `src/collection/` |
| 2. Extract | A SciSpaCy baseline and an LLM with structured (JSON) output find entities and relations | `src/extraction/` |
| 3. Clean and resolve | Removes generic terms; merges different spellings of the same entity | `src/extraction/`, `src/resolution/` |
| 4. Store | Loads the graph into Neo4j with uniqueness constraints | `src/graph/` |
| 5. Analyze | PageRank, Louvain communities, trends over time | `src/analytics/` |
| 6. Query | Question to read-only Cypher query to answer with supporting papers | `src/query/` |
| 7. Evaluate | Precision, recall and F1 against hand-labeled abstracts | `src/evaluation/` |
| 8. Explore | Streamlit dashboard | `app/` |

**Graph schema:** `Paper`, `Method`, `Task`, `Dataset`, `Metric` nodes; `MENTIONS`, `EVALUATED_ON`, `USED_FOR`
and `IMPROVES` relationships. Relationships store the ids of the papers that support them.

## Results

Evaluation uses hand-labeled abstracts, scored by exact match (after lowercasing and trimming punctuation).
The **dev** set (first 20 abstracts) was used while tuning the prompt, so its numbers are optimistic. The
**held-out** set was never used for tuning and is the honest result.

| Approach | Split | Papers | Entity F1 (span) | Entity F1 (span + type) | Relation F1 |
|---|---|---:|---:|---:|---:|
| SciSpaCy v1 (naive) | held-out | 40 | 0.13 | 0.09 | 0.00 |
| SciSpaCy v2 (name filter) | held-out | 40 | 0.30 | 0.25 | 0.01 |
| LLM (structured output) | held-out | 40 | 0.77 | 0.77 | 0.48 |
| LLM (structured output) | dev | 20 | 0.73 | 0.73 | 0.55 |

Natural-language query interface: `20` of `20` template questions ran without error (`LLM_MIN_DELAY=7`) and `19` of `20` were
judged correct (`17/17` Cypher safety guard tests pass).

Dataset: `300` year-balanced papers (from `3,471` collected arXiv abstracts) on Retrieval-Augmented Generation (`cs.CL`, `cs.IR`, `cs.AI`, `cs.LG`), `2020–2026`. See the limitations below.

## Quick start

```bash
# 1. Environment (Python 3.10 or 3.11)
python -m venv venv && source venv/bin/activate
pip install -r requirements-pipeline.txt
pip install https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.4/en_core_sci_md-0.5.4.tar.gz

# 2. Configuration: create .env (never commit it)
#    NEO4J_URI=...  NEO4J_USERNAME=...  NEO4J_PASSWORD=...  NEO4J_DATABASE=neo4j
#    LLM_PROVIDER=groq   LLM_MODEL=...   GROQ_API_KEY=...   LLM_MIN_DELAY=7
python src/graph/neo4j_client.py        # connection self-test

# 3. Run the pipeline
python src/collection/fetch_arxiv.py
LLM_MIN_DELAY=7 python src/extraction/llm_extractor.py --source full --sample 300
bash run_pipeline.sh                    # clean, resolve, load into Neo4j, analytics

# 4. Dashboard
streamlit run app/streamlit_app.py
```

Evaluate (after labeling):

```bash
python src/evaluation/validate_annotations.py
python src/evaluation/evaluate.py --pred data/processed/llm_predictions_full_v2.json \
       --name "LLM v2" --split heldout --save
```

Tests: `pytest tests/ -v`

## Repository layout

```
app/                 Streamlit dashboard
src/collection/      arXiv download
src/extraction/      baseline, LLM extractor, prompts, schemas, cache, cleaning
src/resolution/      entity resolution (exact, acronym, fuzzy, optional embeddings)
src/graph/           Neo4j client and loader
src/analytics/       PageRank, communities, trends
src/query/           natural language to Cypher, safety guard, test questions
src/evaluation/      annotation tools, validation, scoring
tests/               tests for the Cypher safety guard
data/annotations/    hand-labeled gold set
reports/             results, error analysis, evaluation tables
```

## Design choices worth knowing

- **The LLM never writes the answer.** It only translates a question into a database query; the answer is the
  query result, so it cannot invent facts.
- **Two safety layers for generated queries:** a string-level guard that only allows read queries, and a
  read-only database transaction.
- **Caching and backoff.** Every LLM reply is cached on disk (keyed by model, prompt and abstract), rate-limit
  hints are honored, and a daily quota stops the run cleanly. Reruns cost nothing.
- **No data leakage.** The few-shot examples in the prompt are invented, not taken from the evaluation set.

## Limitations

- Only abstracts are used, not full papers, and the schema is deliberately small (4 entity types, 3 relations).
- The dataset is a sample of `300` papers (from `3,471` collected), limited by LLM API rate limits, not all of arXiv.
- The evaluation set is small (`40` held-out abstracts, `20` dev abstracts) and was labeled without a second annotator, so scores carry uncertainty and there is no inter-annotator agreement.
- Scoring is exact match, which is strict. Near-misses such as a different spelling count as errors.
- The LLM can miss or mislabel entities; see `reports/` for error analysis.
- PageRank here measures how much of the graph points at an entity, not which method is best.

## Acknowledgements

Built as an AI/Python internship project. Uses the arXiv API, SciSpaCy, Neo4j, NetworkX, RapidFuzz, Streamlit,
PyVis and Plotly. Please respect the arXiv API terms of use.
