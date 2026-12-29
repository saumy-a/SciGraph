# PROJECT_CONTEXT.md

> **Read this file first.** It is the single source of truth for this project. Any AI agent (Claude, Copilot, Cursor, Gemini, etc.) helping on this repo should read this fully before writing code or making suggestions.

---

## 1. Project Summary

**Title:** Automated Knowledge Graph Construction from Research Papers using NLP and Large Language Models
**Short name:** SciGraph
**Domain:** Artificial Intelligence: NLP, Knowledge Graphs, LLMs
**Type:** University internship submission (AI/Python intern)
**Timeline:** 1 month (4 weeks)
**Owner:** A university student (intermediate Python; learning ML/NLP). Based in Vadodara, Gujarat, India.

**One-line description:** A system that reads arXiv paper abstracts, extracts scientific entities (Method, Task, Dataset, Metric) and their relationships, stores them in a Neo4j knowledge graph, and lets users query it in natural language through a Streamlit dashboard.

**Abstract (submission version):**
This project builds an end-to-end system that converts unstructured arXiv research abstracts into a queryable knowledge graph. Key entities (Method, Task, Dataset, Metric) and their relationships are extracted using a SciSpaCy baseline and an LLM with structured prompting, then merged through entity resolution. The graph is stored in Neo4j, analysed with PageRank and community detection, and explored through a natural-language-to-Cypher interface in a Streamlit dashboard. Performance is evaluated on a manually annotated sample using precision, recall, and F1.

---

## 2. Problem Statement

Thousands of research papers are published every week. Researchers cannot manually track which methods are applied to which tasks, evaluated on which datasets, and measured by which metrics. This project automates that: unstructured text goes in, a structured and queryable graph comes out.

**Example question the system must answer:**
"Which methods were evaluated on the Natural Questions dataset?" The answer is returned with the supporting papers.

---

## 3. Goals and Non-Goals

### Goals (must have)
1. Collect 2,000-5,000 abstracts on ONE narrow topic from the arXiv API.
2. Extract entities and relations using two approaches: a SciSpaCy baseline and an LLM with structured output.
3. Resolve duplicate entities (e.g., "BERT", "bert-base", "BERT model").
4. Store the graph in Neo4j.
5. Run graph analytics (PageRank, Louvain communities, trends over time).
6. Natural-language question to Cypher query to answer with supporting papers.
7. Evaluate on a hand-labeled set of ~100 abstracts (precision, recall, F1) and compare the two approaches.
8. Streamlit dashboard with graph visualization.
9. Clean GitHub repo, README, short report, demo video.

### Non-Goals (do NOT do these, to avoid scope creep)
- Do NOT process full PDFs. Abstracts only.
- Do NOT add more than 4 entity types or 3 relation types.
- Do NOT train a model from scratch. Use pretrained models and APIs.
- Do NOT switch topic mid-project.
- Do NOT add tools or features that cannot be explained in a viva.

---

## 4. Locked Decisions

| Decision | Value |
|---|---|
| **Topic** | One narrow arXiv area, chosen on Day 1 and then frozen (suggested: "retrieval-augmented generation" in cs.CL, or "LLM hallucination") |
| **Entity types** | `Method`, `Task`, `Dataset`, `Metric` |
| **Relation types** | `EVALUATED_ON`, `USED_FOR`, `IMPROVES` |
| **Main extraction approach** | LLM with structured (JSON) output validated by Pydantic |
| **Baseline approach** | SciSpaCy (`en_core_sci_md`) NER plus rule/dependency-based relations |
| **Graph database** | Neo4j (Docker locally, AuraDB Free for deployment) |
| **UI** | Streamlit |
| **Annotation set size** | ~100 abstracts (start with 20, grow to 100) |

---

## 5. Knowledge Graph Schema

### Node labels
| Label | Meaning | Examples |
|---|---|---|
| `Paper` | An arXiv paper | id, title, abstract, authors, date, category |
| `Method` | Model, algorithm, technique | BERT, RAG-Fusion, LoRA |
| `Task` | Problem being solved | Question Answering, Summarization |
| `Dataset` | Benchmark or corpus | SQuAD, Natural Questions |
| `Metric` | Evaluation measure | F1, BLEU, Exact Match |

### Relationships
| Relationship | From | To | Meaning |
|---|---|---|---|
| `MENTIONS` | Paper | Method/Task/Dataset/Metric | Paper mentions the entity |
| `EVALUATED_ON` | Method | Dataset | Method is tested on dataset |
| `USED_FOR` | Method | Task | Method is applied to task |
| `IMPROVES` | Method | Method | Method claims improvement over another |

Every extracted relation should store `source_paper_id` so answers can cite supporting papers.

### Example
Sentence: "We propose RAG-Fusion, which improves retrieval accuracy on the Natural Questions dataset."
- Entities: RAG-Fusion (Method), Natural Questions (Dataset), retrieval accuracy (Metric)
- Relation: (RAG-Fusion) -[:EVALUATED_ON]-> (Natural Questions)

---

## 6. System Pipeline

```
arXiv API -> Raw abstracts (JSON/CSV)
          -> Extraction (SciSpaCy baseline + LLM)
          -> Entity Resolution (embeddings + fuzzy match)
          -> Neo4j load
          -> Graph analytics (NetworkX)
          -> NL -> Cypher query engine
          -> Streamlit dashboard
          -> Evaluation vs manual labels
```

| Step | Module | Description |
|---|---|---|
| 1. Collect | `src/collection/` | Fetch title, abstract, authors, date, category via the `arxiv` package. Save to `data/raw/`. |
| 2. Extract | `src/extraction/` | Run both extractors; output entities and relations as JSON per paper. |
| 3. Resolve | `src/resolution/` | Normalize names, cluster duplicates using sentence-transformers cosine similarity plus RapidFuzz, pick a canonical name. |
| 4. Store | `src/graph/` | Load nodes/relationships into Neo4j with the `neo4j` driver (use MERGE to avoid duplicates). |
| 5. Analyze | `src/analytics/` | PageRank (influential methods), Louvain (communities), trends over time. |
| 6. Query | `src/query/` | LLM converts a question to Cypher, executes it, returns results and supporting papers. |
| 7. Evaluate | `src/evaluation/` | Compare predictions with the gold set; compute precision, recall, F1 per entity and relation type. |
| 8. UI | `app/` | Streamlit dashboard. |

---

## 7. Tech Stack

| Area | Tools |
|---|---|
| Language | Python 3.10+ |
| Data collection | `arxiv`, pandas |
| Baseline NER | SciSpaCy (`en_core_sci_md`) or SciBERT (Hugging Face) |
| LLM extraction | Gemini API (free tier), Groq, OpenAI, or local Ollama (Llama 3 / Qwen). Keep the provider swappable behind one function. |
| Output validation | Pydantic |
| Entity resolution | sentence-transformers (`all-MiniLM-L6-v2`), RapidFuzz |
| Graph DB | Neo4j (Docker / AuraDB Free), `neo4j` Python driver, Cypher |
| Graph analytics | NetworkX, `python-louvain` |
| Evaluation | scikit-learn, Label Studio or spreadsheet for annotation |
| Frontend | Streamlit, pyvis or streamlit-agraph, Plotly |
| Dev | Git, GitHub, Docker, python-dotenv |

**Install starter:**
```bash
pip install arxiv pandas pydantic sentence-transformers rapidfuzz \
            neo4j networkx python-louvain scikit-learn \
            streamlit pyvis plotly python-dotenv spacy
```
SciSpaCy is installed separately (model wheel from the SciSpaCy releases page).

---

## 8. Proposed Repository Structure

```
scigraph/
├── README.md
├── docs/
│   ├── PROJECT_CONTEXT.md    # this file
│   └── ANNOTATION_GUIDELINES.md
├── requirements.txt
├── .env.example              # API keys template (never commit .env)
├── docker-compose.yml        # Neo4j
├── data/
│   ├── raw/                  # arXiv abstracts
│   ├── processed/            # extraction outputs
│   └── annotations/          # gold labels (~100 abstracts)
├── src/
│   ├── collection/
│   ├── extraction/
│   │   ├── baseline_scispacy.py
│   │   ├── llm_extractor.py
│   │   └── schemas.py        # Pydantic models
│   ├── resolution/
│   ├── graph/
│   ├── analytics/
│   ├── query/
│   ├── evaluation/
│   └── utils/
├── app/
│   └── streamlit_app.py
├── notebooks/                # EDA and experiments
├── tests/
└── reports/                  # results, figures, final report
```

---

## 9. Data Formats

### Raw paper record (`data/raw/papers.json`)
```json
{
  "id": "2401.12345",
  "title": "...",
  "abstract": "...",
  "authors": ["A. Author", "B. Author"],
  "published": "2024-01-22",
  "category": "cs.CL"
}
```

### Extraction output (`data/processed/extractions_<method>.json`)
```json
{
  "paper_id": "2401.12345",
  "entities": [
    {"text": "RAG-Fusion", "type": "Method"},
    {"text": "Natural Questions", "type": "Dataset"}
  ],
  "relations": [
    {"head": "RAG-Fusion", "relation": "EVALUATED_ON", "tail": "Natural Questions"}
  ]
}
```

### Pydantic schema (target)
```python
from pydantic import BaseModel
from typing import Literal

class Entity(BaseModel):
    text: str
    type: Literal["Method", "Task", "Dataset", "Metric"]

class Relation(BaseModel):
    head: str
    relation: Literal["EVALUATED_ON", "USED_FOR", "IMPROVES"]
    tail: str

class Extraction(BaseModel):
    paper_id: str
    entities: list[Entity]
    relations: list[Relation]
```

---

## 10. LLM Usage Guidelines

**Extraction prompt rules**
- Instruct the model to return JSON only, matching the schema above.
- Allow only the 4 entity types and 3 relation types; ignore everything else.
- Extract only what is explicitly stated in the abstract. Do not infer or invent.
- Include 2-3 few-shot examples in the prompt.
- Validate output with Pydantic; on failure, retry once, then log and skip.

**NL-to-Cypher rules**
- Provide the graph schema (Section 5) in the prompt.
- Generate read-only queries (`MATCH`/`RETURN`). Never allow `DELETE`, `SET`, `CREATE`, `MERGE`, or `DROP` from user questions.
- Return supporting paper IDs/titles with every answer.
- If the query returns nothing, say so; do not fabricate an answer.

**Cost and reliability**
- Cache every LLM response on disk (keyed by paper ID plus prompt version).
- Test on 10-20 abstracts before running the full set.
- Add rate-limit handling and retries.
- Keep API keys in `.env`; never hardcode or commit them.

---

## 11. Entity Resolution Approach

1. Normalize: lowercase, strip punctuation and suffixes like "model", "dataset".
2. Fuzzy match with RapidFuzz (token set ratio threshold, e.g., >= 90).
3. Embedding match with `all-MiniLM-L6-v2` cosine similarity (threshold ~0.85, tune on examples).
4. Cluster matches, then pick the most frequent surface form as the canonical name.
5. Keep an alias map (`canonical -> [aliases]`) and save it for transparency.
6. Manually inspect a sample of merges to catch false positives (e.g., "BERT" vs "RoBERTa" must NOT merge).

---

## 12. Evaluation Plan

- **Gold set:** ~100 abstracts manually labeled with entities and relations (start with 20, extend later). Store in `data/annotations/`.
- **Metrics:** Precision, recall, F1, reported per entity type and per relation type. Use exact match first, then optionally relaxed (partial/normalized) match.
- **Comparison table (required in report):**

| Approach | Entity F1 | Relation F1 |
|---|---|---|
| SciSpaCy baseline (v2, 40 held-out) | 0.25 | 0.01 |
| LLM (structured output v2, 40 held-out) | 0.77 | 0.48 |
| LLM + entity resolution (`--no-embed`, 300 papers) | 969 unique nodes | 624 relations |

- Also report: error analysis (common failure cases), entity resolution quality, and NL-to-Cypher success rate on ~20 test questions.

---

## 12b. Graph Analytics

- **PageRank:** most influential methods/datasets.
- **Louvain community detection:** research clusters.
- **Trends:** entity mentions per month/year.
- **Degree stats:** most-used datasets and metrics.

---

## 13. Dashboard Requirements (Streamlit)

1. **Search/Ask:** text box for natural-language questions, with generated Cypher shown, results, and supporting papers.
2. **Graph view:** interactive visualization (pyvis / streamlit-agraph) of an entity's neighborhood.
3. **Analytics tab:** PageRank table, community view, trend charts (Plotly).
4. **Evaluation tab:** results table comparing the approaches.
5. **About:** short project description.

---

## 14. Timeline (4 weeks)

| Week | Focus | Deliverables |
|---|---|---|
| **1** | Setup, topic and schema freeze, data collection, SciSpaCy baseline | Repo, 2,000+ abstracts, first 20 labeled abstracts, baseline running |
| **2** | LLM extraction, relation extraction, entity resolution | Extraction JSON, alias map, caching in place |
| **3** | Neo4j load, analytics, NL-to-Cypher interface | Working graph, query engine, analytics outputs |
| **4** | Evaluation, dashboard polish, README, report, demo video | Metrics table, deployed demo, final submission |

**First 3 days:**
- Day 1: Install tools, test `arxiv`, fix topic and schema.
- Day 2: Collect 2,000+ abstracts; inspect.
- Day 3: Hand-label 20 abstracts.

---

## 15. Risks and Mitigations

| Risk | Mitigation |
|---|---|
| Scope creep | Stick to Non-Goals; abstracts only; small schema |
| Noisy extraction | Budget time for labeling, few-shot prompts, error analysis |
| LLM cost / rate limits | Free tiers, caching, small test batches |
| Entity resolution false merges | Manual inspection, conservative thresholds |
| Cypher hallucination | Schema in prompt, read-only guard, show query to user |
| Time overrun | Cut optional features first (see below) |

**Cut order if short on time:** (1) trend charts, (2) community detection, (3) relaxed-match evaluation, (4) deployment. Never cut: extraction, resolution, Neo4j, evaluation, basic dashboard.

---

## 16. Coding Conventions (for agents)

- Python 3.10+, type hints, docstrings on public functions.
- Follow PEP 8; format with `black`, lint with `ruff` if available.
- Small, single-purpose modules; no giant notebooks as the main logic. Notebooks are for exploration only.
- Config and secrets via `.env` (`python-dotenv`); provide `.env.example`.
- Use `logging`, not bare `print`, in `src/`.
- Make scripts runnable via CLI (`argparse`) and reproducible (fixed seeds, saved outputs).
- Add a few tests for critical logic (schema validation, entity resolution, Cypher safety guard).
- Commit small and often with clear messages.

---

## 17. Instructions for AI Agents

1. **Read this file fully** before acting.
2. **Respect the locked decisions** in Section 4 and the Non-Goals in Section 3. Do not propose changing the topic, schema, or stack unless asked.
3. **Keep it simple.** The owner is a student who must understand and defend every line in a viva. Prefer clear code over clever code, and explain non-obvious choices briefly.
4. **Do not invent results.** Never fabricate metrics, dataset statistics, or citations. Leave placeholders (`?`) until real numbers exist.
5. **Do not hardcode secrets.** Use environment variables.
6. **Prefer free tools** (free API tiers, local models, Neo4j AuraDB Free).
7. **When adding code,** place it in the matching `src/` module, update `requirements.txt`, and mention how to run it.
8. **When unsure,** ask the owner one concise question rather than guessing.
9. **Update Section 18 (Status)** when a milestone is completed.
10. **Language:** The owner sometimes writes in Hinglish; reply in the language they use, in simple English by default.

---

## 18. Project Status Tracker

Update this as work progresses.

- [x] Topic finalized: `Retrieval-Augmented Generation (RAG) in cs.CL, cs.IR, cs.AI, cs.LG`
- [ ] Repo created and structured
- [x] Neo4j running (Docker/AuraDB) (AuraDB instance `1a994cda` connected via `neo4j_client.py`)
- [x] arXiv collection script working
- [x] 2,000+ abstracts collected (3,471 abstracts in `data/raw/papers.json`)
- [x] 20 abstracts hand-labeled (119 entities, 50 relations in `data/annotations/`)
- [x] SciSpaCy baseline implemented (`v1: 0.09` typed / `0.14` span, `v2: 0.21` typed / `0.31` span on 20-abstract dev set; see `reports/results.md`)
- [x] LLM extractor implemented (with caching) (`20/20` gold abstracts cached in `data/cache/llm/`, `0` failures)
- [x] Entity resolution implemented (`300` papers resolved -> `data/processed/extractions_resolved.json`)
- [x] Graph loaded into Neo4j (`300` papers, `969` entity nodes, `624` relations)
- [x] Analytics (PageRank, Louvain) (`reports/analytics_*.csv`, `trends_*.csv`)
- [x] NL-to-Cypher interface (`20/20` ran, `19/20` judged correct; `17/17` guard tests pass)
- [ ] 100 abstracts labeled
- [x] Evaluation complete (metrics table filled) (`20` dev + `40` held-out abstracts in `reports/eval_summary.csv`)
- [x] Streamlit dashboard complete (`app/streamlit_app.py`)
- [x] README and report written (`README.md`, `reports/report.md`, `reports/results.md`)
- [ ] Demo video recorded
- [ ] Final submission

---

## 19. Viva / Presentation Cheat Sheet

**30-second pitch:** "Hundreds of papers are published daily and nobody can read them all. My system reads arXiv abstracts, extracts methods, tasks, datasets, and metrics, and stores their connections in a knowledge graph. You can then ask questions in plain English, such as 'Which methods were tested on SQuAD?', and get answers with supporting papers."

| Likely question | Short answer |
|---|---|
| Why a graph instead of a normal database? | Relationships are the core; graphs make multi-hop queries natural. |
| Why two extraction approaches? | To compare a classical baseline with an LLM and measure the improvement. |
| How did you evaluate? | Manually labeled ~100 abstracts; computed precision, recall, F1. |
| Hardest part? | Entity resolution and noisy relation extraction. |
| Limitations? | Abstracts only, small schema, LLM can hallucinate. |
| Future work? | Full-text PDFs, more entity types, fine-tuned dedicated model. |

---

## 20. Glossary

- **NER:** Named Entity Recognition, finding and typing entities in text.
- **Relation Extraction:** Finding how two entities are related.
- **Knowledge Graph:** Data stored as nodes (entities) and edges (relationships).
- **Entity Resolution:** Merging different names that refer to the same thing.
- **Cypher:** Neo4j's query language.
- **PageRank:** An algorithm that scores node importance by connections.
- **Louvain:** A community detection algorithm.
- **Precision / Recall / F1:** Correctness of predictions, coverage of true items, and their harmonic mean.

---

*Last updated: December 2026. Keep this file current; it is the contract between the project owner and every agent that works on it.*
