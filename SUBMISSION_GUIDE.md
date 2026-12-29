# Submission Guide: everything left to finish

Today is 29 December 2026. Work through the sections in order. Tick boxes as you go.

---

## 1. Runbook

### A. Extraction (start first, runs in the background, about 35 to 40 minutes)
```bash
LLM_MIN_DELAY=7 python src/extraction/llm_extractor.py --source full --sample 300
```
- Keep the prompt, model and settings unchanged so the cache stays valid.
- You can press Ctrl+C at any time. Progress is saved and the sample stays balanced across years.
- If it prints "STOPPED EARLY", the message names the limit. Note it for your report and move on with what you have.
- [ ] Done. `data/processed/llm_predictions_full_v2.json` exists.

### B. Rebuild everything downstream (about 5 minutes)
```bash
bash run_pipeline.sh
```
Runs cleaning, entity resolution (no embeddings), the Neo4j load (with reset) and analytics.
- [ ] Every row of the load table says OK.

### C. Build the held-out set, then label it blind (about 4 hours)
```bash
python src/evaluation/extend_annotation_sample.py --pred data/processed/llm_predictions_full_v2.json --n 40
```
- Label rows 21 to 60 in `entities.csv` and `relations.csv` using `ANNOTATION_GUIDELINES.md`.
- **Do not open any model output while labeling.**
- Papers with nothing to extract: add the id to `data/annotations/no_entities.txt`.
- After every 10 abstracts: `python src/evaluation/validate_annotations.py` (aim for 0 errors).
- [ ] 40 abstracts labeled, validation shows 0 errors and "Labeled: 60 / 60".

### D. Score the systems (about 10 minutes)
```bash
rm -f reports/eval_summary.csv
python src/extraction/baseline_scispacy.py        # reruns the baseline on all 60 papers
for SPLIT in dev heldout; do
  python src/evaluation/evaluate.py --pred data/processed/baseline_predictions.json    --name "SciSpaCy v1" --split $SPLIT --save
  python src/evaluation/evaluate.py --pred data/processed/baseline_v2_predictions.json --name "SciSpaCy v2" --split $SPLIT --save
  python src/evaluation/evaluate.py --pred data/processed/llm_predictions_full_v2.json  --name "LLM v2"      --split $SPLIT --save
done
```
Ignore the table the baseline script prints itself; it counts unlabeled papers as empty. Use only `evaluate.py`.
If a score run warns about papers with no prediction, those count as empty and lower recall. Mention it.
- [ ] `reports/eval_summary.csv` has 6 rows. Copy the numbers into the README and report.
- [ ] Run `evaluate.py --split heldout --per-paper` for the LLM and note the weakest papers for your error analysis.

### E. Error analysis (about 30 minutes)
```bash
python src/evaluation/error_examples.py --pred data/processed/llm_predictions_full_v2.json
```
Read `reports/failures_llm_predictions_full_v2.md`. Group the errors into 3 or 4 patterns and write 5 to 8
concrete examples in your report (section 5.4).
- [ ] Done.

### F. Query-interface test (about 15 minutes)
1. Open `src/query/test_questions.json` and **add 10 questions of your own at the end**, written in your own words,
   using real entity names from your graph (no placeholders).
2. Run: `LLM_MIN_DELAY=7 python src/query/nl2cypher.py --test src/query/test_questions.json`
3. Open `reports/nl2cypher_eval.csv` and grade every row yourself in the last column (yes or no). Check the
   rows against the graph. "Ran without error" is not the same as "correct".
4. Report questions 1 to 20 (template, similar to the prompt examples) and 21 to 30 (your own) separately.
- [ ] 30 rows graded by you.

### G. Spot-check the graph (about 20 minutes)
In the Aura query tool run query 7 or 8 from `src/graph/verification_queries.cypher`. Take 10 relationships,
open the cited papers, and read the abstracts. Count how many are correct. Put "x of 10 correct" in the report.
- [ ] Done.

### H. Dashboard check and screenshots (about 20 minutes)
```bash
streamlit run app/streamlit_app.py
```
Take screenshots of: Ask (with the Cypher expanded), Explore graph, Analytics, Evaluation. Save them in `docs/`.
- [ ] 4 screenshots saved.

### I. Optional: deploy (time-box to 45 minutes, skip if it fights you)
1. Push the repo to GitHub. Make sure `.env`, the Aura credentials file, `data/cache/` and `*.log` are NOT in it.
2. On Streamlit Community Cloud: New app, pick the repo, main file `app/streamlit_app.py`, Python 3.11.
3. In the app's Secrets, add: `NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD`, `NEO4J_DATABASE`, `LLM_PROVIDER`,
   `LLM_MODEL`, the API key, `LLM_MIN_DELAY=7`, and **`APP_PASSCODE`** (a public app without it lets strangers
   spend your LLM quota). Top-level secrets are normally exposed to the app as environment variables; if the
   app cannot connect, check Streamlit's secrets documentation.
4. Check that the Aura instance is running, not paused.
- [ ] Deployed and working, or decided to skip. The repo plus the demo video are enough.

### J. Writing (about 2 to 3 hours)
- [ ] Fill every `[FILL]` in `README.md` with real numbers.
- [ ] Fill `REPORT_TEMPLATE.md` and rename it to `REPORT.md` (convert to Word or PDF if required).
- [ ] Update the status checklist in `PROJECT_CONTEXT.md`.
- [ ] Finish the logbook (section 5 below).

### K. Final repo cleanup
```bash
pytest tests/ -v                       # all tests pass
git ls-files | grep -i -E "\.env|neo4j-.*\.txt|\.log|data/cache"    # must print nothing
git status                             # nothing unexpected
git add -A && git commit -m "Final submission" && git push
git tag v1.0 && git push --tags
```
- [ ] Pushed and tagged.

---

## 2. Suggested time plan (deadline 31 December)

| When | What |
|---|---|
| Today | A, B, C started. Label as much as you can. G and H while waiting on runs. |
| Tomorrow | Finish labeling, then D, E, F. Start the README and report. |
| Last day | I (optional), J, K, record the demo video, submit. |

If you are running late, cut in this order: deployment, the 10 extra own questions (keep the 20), the graph
spot-check size. Never cut: the held-out evaluation, the error analysis, the README, the logbook.

---

## 3. Demo video script (3 to 4 minutes)

Record with the Mac screen recorder (Shift+Command+5). Prepare the questions beforehand and make sure Neo4j is awake.

| Time | Show | Say |
|---|---|---|
| 0:00 | Title slide or README | The problem: too many papers to read; I turn abstracts into a queryable graph. |
| 0:25 | Architecture diagram | The pipeline in one sentence per stage. |
| 0:55 | Dashboard, Ask tab | Ask 2 questions. Expand the Cypher. Open a supporting paper link. Explain that the answer is the database result, not model text. |
| 1:55 | Explore graph | Pick a dataset or method, show the neighborhood, hover an edge to show the paper count. |
| 2:30 | Analytics | PageRank list, one trend chart (say it uses share of papers per year). |
| 3:00 | Evaluation tab or a results slide | The held-out numbers for baseline versus LLM, stated honestly with the set size. |
| 3:30 | Closing | Main limitation (small labeled set, abstracts only) and what you would do next. |

Tips: do one practice run first; keep questions that you know work; do not read your screen aloud, explain why.

---

## 4. Viva questions and short answers

| Question | Answer |
|---|---|
| What problem does it solve? | It turns the unstructured text of paper abstracts into a graph where methods, tasks, datasets and metrics are connected, so you can query it instead of reading papers. |
| Why a graph database? | The value is in the relationships, and multi-hop questions (methods that share a dataset with method X) are natural in a graph. |
| Why abstracts only? | Scope for one month; abstracts hold the key claims in compact form. Full text is future work. |
| Why a baseline? | To have a measured reference, so the LLM's improvement is a number, not a claim. |
| How does the LLM extractor work? | A prompt with rules and invented examples asks for JSON; Pydantic validates it; a filter drops entities not found in the abstract; results are cached. |
| How did you evaluate? | I hand-labeled abstracts and scored by exact match: precision, recall, F1 for entities (with and without type) and relations. |
| Why dev and held-out? | I tuned the prompt on the dev set, so its scores are optimistic. The held-out abstracts were never used for tuning and were labeled without seeing model output, so they are the honest result. |
| What is data leakage and how did you avoid it? | Showing the model the answers it is tested on. My few-shot examples are invented, not from the labeled set. |
| What are the limitations of your evaluation? | Small held-out set, one annotator, exact-match scoring that penalizes near misses. Differences of a few points are within noise. |
| How does entity resolution work? | Normalize names, match acronyms to long forms, fuzzy-match with RapidFuzz, optionally compare embeddings. Guards stop different numbers (GPT-3 vs GPT-4) from merging, and manual overrides block bad merges. |
| Can the question interface damage the database? | No. Generated queries pass a guard that allows only read queries, and they run in a read-only transaction, so the database itself refuses writes. |
| Can the interface make up answers? | The answer is the query result, so it cannot. It can still write a wrong query; I measured that on [FILL] graded questions. |
| What does PageRank mean here? | How much the rest of the graph points at an entity. It finds heavily used datasets and often-beaten baselines, not the best method. |
| How did you handle API rate limits? | Spacing between calls, exponential backoff, honoring the provider's retry hints, stopping cleanly on a daily quota, and an on-disk cache so reruns cost nothing. |
| Why is the dataset not bigger? | LLM API limits. I chose a year-balanced sample of [FILL] papers over a larger lopsided one. |
| What was the hardest part? | [FILL: your honest answer, e.g. deciding what counts as an entity, rate limits, or relation direction for IMPROVES.] |
| What would you do with more time? | A larger labeled set with a second annotator, full-text papers, better entity linking, and a fine-tuned extraction model. |

---

## 5. Logbook: sentences for the remaining work

Use only the ones that match what you really did, and write the real date next to each.

- Implemented a SciSpaCy baseline and evaluated it against hand-labeled abstracts.
- Built an LLM extraction pipeline with structured output, schema validation, caching and rate-limit handling.
- Analyzed extraction errors and tuned the prompt, tracking each version's results.
- Ran the extraction on a year-balanced sample of the dataset.
- Cleaned the extractions and implemented entity resolution with fuzzy matching and manual overrides.
- Loaded the knowledge graph into Neo4j and verified it with Cypher queries.
- Computed PageRank, communities and trends from the graph.
- Built a natural-language to Cypher interface with a read-only safety guard and automated tests.
- Built the Streamlit dashboard (question answering, graph explorer, analytics, evaluation).
- Extended the labeled evaluation set and evaluated the baseline and the LLM on held-out abstracts.
- Wrote the README, project report and demo video, and prepared the repository for submission.

---

## 6. Final checklist before you submit

- [ ] Held-out scores in the README and report match `reports/eval_summary.csv`
- [ ] Every `[FILL]` replaced; no number you did not measure
- [ ] Limitations section is honest (set size, one annotator, quota-limited dataset)
- [ ] `pytest` passes; no secrets in the repo; repo pushed and tagged
- [ ] Demo video recorded and linked
- [ ] Logbook complete, dates truthful, mentor signatures collected
- [ ] You can answer every question in section 4 in your own words