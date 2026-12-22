"""
Days 15-16: Load the resolved extractions into Neo4j.

Run from the repo root:
    python src/graph/load_graph.py            # load (safe to re-run: uses MERGE, no duplicates)
    python src/graph/load_graph.py --reset    # wipe the database first, then load

Graph model:
    (:Paper {id, title, abstract, published, year, category})
    (:Method|:Task|:Dataset|:Metric {name})
    (:Paper)-[:MENTIONS]->(entity)
    (:Method)-[:EVALUATED_ON {papers, count}]->(:Dataset)
    (:Method)-[:USED_FOR {papers, count}]->(:Task)
    (:Method)-[:IMPROVES {papers, count}]->(:Method)     head = better method, tail = baseline
`papers` is the list of paper ids supporting that relationship and `count` is its length, so every
answer can cite its sources. One relationship per (head, tail, type), not one per paper.

At the end it compares what is in Neo4j with what the JSON file says it should contain.
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path

from neo4j_client import DB, get_driver, read

TYPES = ["Method", "Task", "Dataset", "Metric"]
REL = {"EVALUATED_ON": ("Method", "Dataset"), "USED_FOR": ("Method", "Task"), "IMPROVES": ("Method", "Method")}
BATCH = 1000


def chunks(rows: list, n: int = BATCH):
    for i in range(0, len(rows), n):
        yield rows[i:i + n]


def run_batches(session, query: str, rows: list) -> None:
    for batch in chunks(rows):
        session.execute_write(lambda tx, b=batch: tx.run(query, rows=b).consume())


def reset_database(session) -> None:
    while True:
        deleted = session.run("MATCH (n) WITH n LIMIT 5000 DETACH DELETE n RETURN count(*) AS c").single()["c"]
        if deleted == 0:
            break


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--inp", default="data/processed/extractions_resolved.json")
    ap.add_argument("--papers", default="data/raw/papers.json")
    ap.add_argument("--reset", action="store_true", help="delete ALL data in the database first")
    args = ap.parse_args()

    preds = json.loads(Path(args.inp).read_text(encoding="utf-8"))
    meta = {p["id"]: p for p in json.loads(Path(args.papers).read_text(encoding="utf-8"))}

    # ---- collect everything in Python first (deduplicated) ----
    ents = {t: set() for t in TYPES}
    mentions = {t: set() for t in TYPES}                    # (paper_id, name)
    rels = {r: defaultdict(set) for r in REL}               # (head, tail) -> {paper ids}
    for p in preds:
        pid = p["paper_id"]
        for e in p["entities"]:
            ents[e["type"]].add(e["text"])
            mentions[e["type"]].add((pid, e["text"]))
        for r in p["relations"]:
            ht, tt = REL[r["relation"]]
            ents[ht].add(r["head"])
            ents[tt].add(r["tail"])
            rels[r["relation"]][(r["head"], r["tail"])].add(pid)

    paper_rows = []
    for p in preds:
        m = meta.get(p["paper_id"], {})
        published = m.get("published")
        paper_rows.append({
            "id": p["paper_id"], "title": m.get("title", ""), "abstract": m.get("abstract", ""),
            "published": published, "year": int(published[:4]) if published else None,
            "category": m.get("category"),
        })

    driver = get_driver()
    with driver.session(database=DB) as session:
        if args.reset:
            if input("This DELETES everything in the database. Type 'yes' to continue: ").strip() != "yes":
                raise SystemExit("Cancelled.")
            reset_database(session)
            print("Database cleared.")

        # ---- constraints (also create indexes, which makes MERGE fast) ----
        session.run("CREATE CONSTRAINT paper_id IF NOT EXISTS FOR (p:Paper) REQUIRE p.id IS UNIQUE").consume()
        for t in TYPES:
            session.run(f"CREATE CONSTRAINT {t.lower()}_name IF NOT EXISTS FOR (n:{t}) REQUIRE n.name IS UNIQUE").consume()

        # ---- nodes ----
        run_batches(session, """
            UNWIND $rows AS row
            MERGE (p:Paper {id: row.id})
            SET p.title = row.title, p.abstract = row.abstract, p.published = row.published,
                p.year = row.year, p.category = row.category""", paper_rows)
        print(f"Papers loaded: {len(paper_rows)}")
        for t in TYPES:
            run_batches(session, f"UNWIND $rows AS row MERGE (n:{t} {{name: row.name}})",
                        [{"name": n} for n in sorted(ents[t])])
            print(f"{t} nodes loaded: {len(ents[t])}")

        # ---- relationships ----
        for t in TYPES:
            run_batches(session, f"""
                UNWIND $rows AS row
                MATCH (p:Paper {{id: row.paper_id}})
                MATCH (n:{t} {{name: row.name}})
                MERGE (p)-[:MENTIONS]->(n)""",
                        [{"paper_id": pid, "name": n} for pid, n in sorted(mentions[t])])
        for rel, (ht, tt) in REL.items():
            rows = [{"head": h, "tail": t, "papers": sorted(ps)} for (h, t), ps in sorted(rels[rel].items())]
            run_batches(session, f"""
                UNWIND $rows AS row
                MATCH (h:{ht} {{name: row.head}})
                MATCH (t:{tt} {{name: row.tail}})
                MERGE (h)-[r:{rel}]->(t)
                SET r.papers = row.papers, r.count = size(row.papers)""", rows)
            print(f"{rel} relationships loaded: {len(rows)}")

    # ---- verify: expected (from JSON) vs actual (in Neo4j) ----
    checks = [("Paper nodes", len(paper_rows),
               read("MATCH (n:Paper) RETURN count(n) AS c")[0]["c"])]
    for t in TYPES:
        checks.append((f"{t} nodes", len(ents[t]), read(f"MATCH (n:{t}) RETURN count(n) AS c")[0]["c"]))
    checks.append(("MENTIONS", sum(len(v) for v in mentions.values()),
                   read("MATCH ()-[r:MENTIONS]->() RETURN count(r) AS c")[0]["c"]))
    for rel in REL:
        checks.append((rel, len(rels[rel]), read(f"MATCH ()-[r:{rel}]->() RETURN count(r) AS c")[0]["c"]))

    print(f"\n{'Check':<18}{'Expected':>10}{'In Neo4j':>10}  Result")
    ok = True
    for name, exp, act in checks:
        good = exp == act
        ok &= good
        print(f"{name:<18}{exp:>10}{act:>10}  {'OK' if good else 'MISMATCH'}")
    print("\nAll counts match." if ok else "\nSome counts differ. Do not continue until you know why "
          "(a common cause: old data from an earlier load; rerun with --reset).")


if __name__ == "__main__":
    main()
