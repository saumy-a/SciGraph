"""
Days 20-21: Ask questions in plain English, get answers from the knowledge graph.

Run from the repo root:
    python src/query/nl2cypher.py "Which methods were evaluated on Natural Questions?"
    python src/query/nl2cypher.py --test src/query/test_questions.json     # batch test + CSV for manual grading

Pipeline:
    question -> LLM writes ONE Cypher query -> cypher_guard.validate() -> read-only run in Neo4j
             -> rows (+ supporting papers looked up from the paper ids in the rows)
If the query is rejected or fails, the error is sent back to the LLM ONCE for a corrected query.

Design choice worth explaining in your viva: the answer is the query RESULT, not prose written by the LLM,
so the system cannot invent facts. The LLM only translates the question; the database provides the facts.
"""
import argparse
import csv
import json
import os
import re
import sys
import time
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
for d in ("extraction", "graph"):
    sys.path.insert(0, str(SRC / d))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cypher_guard import UnsafeQuery, validate  # noqa: E402
from llm_client import call_llm  # noqa: E402
from neo4j_client import read  # noqa: E402

MAX_ROWS = 50
MAX_PAPERS = 10

SYSTEM_PROMPT = """You translate questions about a scientific knowledge graph into ONE read-only Cypher query.

GRAPH SCHEMA
Nodes:
  (:Paper {id, title, abstract, published, year, category})
  (:Method {name, pagerank, community})   (:Task {name, pagerank, community})
  (:Dataset {name, pagerank, community})  (:Metric {name, pagerank, community})
Relationships:
  (:Paper)-[:MENTIONS]->(:Method|:Task|:Dataset|:Metric)
  (:Method)-[:EVALUATED_ON {papers, count}]->(:Dataset)
  (:Method)-[:USED_FOR {papers, count}]->(:Task)
  (:Method)-[:IMPROVES {papers, count}]->(:Method)   the head is the BETTER method, the tail is the baseline it beats
`papers` is the list of paper ids supporting a relationship; `count` is the length of that list.
`year` is an integer.

RULES
1. Read-only queries only: MATCH, OPTIONAL MATCH, WITH, UNWIND, WHERE, RETURN, ORDER BY, LIMIT.
   Never use CREATE, MERGE, SET, DELETE, REMOVE, CALL, LOAD or comments.
2. Match entity names case-insensitively: WHERE toLower(n.name) = 'name in lowercase'.
   Use CONTAINS only when the user gives a partial name.
3. Use only the labels, relationship types and properties listed above.
4. When a query uses EVALUATED_ON, USED_FOR or IMPROVES, return r.papers AS paper_ids and r.count AS papers.
   When it returns Paper nodes, return p.id AS paper_id and p.title AS title.
5. Add ORDER BY when ranking, and LIMIT (at most 50).
6. Give columns readable aliases.
7. If the question cannot be answered from this schema, return {"cypher": "UNSUPPORTED"}.
8. Count papers with count(DISTINCT p). To return supporting papers of a relationship, return r.papers itself,
   never collect(r.papers).

Reply with ONLY a JSON object: {"cypher": "<the query>"}

EXAMPLES
Question: Which methods were evaluated on Natural Questions?
{"cypher": "MATCH (m:Method)-[r:EVALUATED_ON]->(d:Dataset) WHERE toLower(d.name) = 'natural questions' RETURN m.name AS method, r.count AS papers, r.papers AS paper_ids ORDER BY papers DESC LIMIT 25"}

Question: Which datasets are mentioned in the most papers?
{"cypher": "MATCH (p:Paper)-[:MENTIONS]->(d:Dataset) RETURN d.name AS dataset, count(DISTINCT p) AS papers ORDER BY papers DESC LIMIT 15"}

Question: Which methods improve on BM25?
{"cypher": "MATCH (m:Method)-[r:IMPROVES]->(b:Method) WHERE toLower(b.name) = 'bm25' RETURN m.name AS method, r.count AS papers, r.papers AS paper_ids ORDER BY papers DESC LIMIT 25"}

Question: How many papers were published each year?
{"cypher": "MATCH (p:Paper) RETURN p.year AS year, count(*) AS papers ORDER BY year LIMIT 50"}

Question: What is the weather in Paris?
{"cypher": "UNSUPPORTED"}
"""


def parse_cypher(raw: str) -> str:
    text = re.sub(r"```(?:json)?", "", raw).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("no JSON object in the LLM reply")
    data = json.loads(text[start: end + 1])
    if "cypher" not in data:
        raise ValueError("JSON has no 'cypher' key")
    return str(data["cypher"]).strip()


def generate(question: str, prev: str | None = None, error: str | None = None) -> str:
    user = f"Question: {question}"
    if prev:
        user += f"\n\nYour previous query was:\n{prev}\nIt failed with: {error}\nReturn a corrected query."
    return parse_cypher(call_llm(SYSTEM_PROMPT, user))


def _flatten_strings(value):
    """Yield every string in a value that may be a string or a (nested) list of strings."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from _flatten_strings(item)


def paper_ids_from(rows: list[dict]) -> list[str]:
    ids = []
    for r in rows:
        for key in ("paper_ids", "paper_id"):
            ids.extend(_flatten_strings(r.get(key)))   # handles collect(r.papers) -> list of lists
    return list(dict.fromkeys(ids))[:MAX_PAPERS]       # unique, keep order


def answer(question: str) -> dict:
    """Run the full pipeline. status is one of: ok, unsupported, unsafe, error."""
    result = {"question": question, "cypher": None, "status": "error",
              "rows": [], "papers": [], "error": None}
    prev = err = None
    for _attempt in (1, 2):                              # second attempt = self-correction
        try:
            cypher = generate(question, prev, err)
        except Exception as e:                           # LLM/network/parse problem
            result["error"] = f"LLM or parse error: {str(e)[:200]}"
            return result
        result["cypher"] = cypher
        if cypher.upper() == "UNSUPPORTED":
            result["status"] = "unsupported"
            return result
        try:
            safe = validate(cypher)
            rows = read(safe)
        except UnsafeQuery as e:
            prev, err = cypher, f"rejected by the safety check: {e}"
            result.update(status="unsafe", error=err)
            continue
        except Exception as e:                           # Cypher syntax/runtime error
            prev, err = cypher, str(e)[:300]
            result.update(status="error", error=err)
            continue
        result.update(cypher=safe, rows=rows[:MAX_ROWS], status="ok", error=None)
        ids = paper_ids_from(rows)
        if ids:
            result["papers"] = read(
                "MATCH (p:Paper) WHERE p.id IN $ids "
                "RETURN p.id AS id, p.title AS title, p.published AS published ORDER BY p.published DESC",
                {"ids": ids})
        return result
    return result


def show(res: dict) -> None:
    print("\nCypher:\n  " + (res["cypher"] or "-"))
    print(f"\nStatus: {res['status']}" + (f"  ({res['error']})" if res["error"] else ""))
    if res["status"] == "ok" and not res["rows"]:
        print("No matching data in the graph.")
    for r in res["rows"][:15]:
        print("  ", {k: (f"[{len(v)} papers]" if isinstance(v, list) else v) for k, v in r.items()})
    if res["papers"]:
        print("\nSupporting papers:")
        for p in res["papers"][:5]:
            print(f"  {p['id']} ({p['published']}) {p['title']}")


# ---------- batch test mode ----------
PLACEHOLDER_QUERIES = {
    "METHOD": "MATCH (m:Method)-[r:EVALUATED_ON]->(:Dataset) RETURN m.name AS name, sum(r.count) AS c ORDER BY c DESC LIMIT 2",
    "DATASET": "MATCH (:Method)-[r:EVALUATED_ON]->(d:Dataset) RETURN d.name AS name, sum(r.count) AS c ORDER BY c DESC LIMIT 1",
    "TASK": "MATCH (:Method)-[r:USED_FOR]->(t:Task) RETURN t.name AS name, sum(r.count) AS c ORDER BY c DESC LIMIT 1",
    "BASELINE": "MATCH (:Method)-[r:IMPROVES]->(b:Method) RETURN b.name AS name, sum(r.count) AS c ORDER BY c DESC LIMIT 1",
    "METRIC": "MATCH (p:Paper)-[:MENTIONS]->(m:Metric) RETURN m.name AS name, count(p) AS c ORDER BY c DESC LIMIT 1",
}


def placeholder_values() -> dict:
    """Fill {METHOD}, {DATASET}... with real entities from YOUR graph, so test questions are answerable."""
    vals = {}
    for key, q in PLACEHOLDER_QUERIES.items():
        rows = read(q)
        if rows:
            vals[key] = rows[0]["name"]
        if key == "METHOD" and len(rows) > 1:
            vals["METHOD2"] = rows[1]["name"]
    return vals


def run_tests(path: str) -> None:
    questions = json.loads(Path(path).read_text(encoding="utf-8"))
    vals = placeholder_values()
    delay = float(os.getenv("LLM_MIN_DELAY", "2"))
    out_path = Path("reports/nl2cypher_eval.csv")
    out_path.parent.mkdir(exist_ok=True)

    rows, counts = [], {}
    for i, template in enumerate(questions, 1):
        try:
            question = template.format_map(vals)
        except KeyError as e:
            print(f"[{i}] skipped (no data for placeholder {e}): {template}")
            continue
        res = answer(question)
        counts[res["status"]] = counts.get(res["status"], 0) + 1
        print(f"[{i}/{len(questions)}] {res['status']:<11} {len(res['rows']):>3} rows | {question}")
        rows.append({"id": i, "question": question, "status": res["status"], "n_rows": len(res["rows"]),
                     "cypher": res["cypher"], "error": res["error"], "correct (fill yes/no)": ""})
        time.sleep(delay)

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nStatus counts: {counts}")
    print(f"Saved {out_path}. Open it and fill the last column yourself (yes/no): "
          "'ran without error' is not the same as 'gave the right answer'.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("question", nargs="?")
    ap.add_argument("--test", help="path to a JSON list of test questions")
    args = ap.parse_args()
    if args.test:
        run_tests(args.test)
    elif args.question:
        show(answer(args.question))
    else:
        ap.error("give a question or --test FILE")


if __name__ == "__main__":
    main()
