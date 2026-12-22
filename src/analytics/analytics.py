"""
Days 18-19: Graph analytics on the Neo4j graph.

Run from the repo root:
    python src/analytics/analytics.py
    python src/analytics/analytics.py --no-writeback     # do not store scores in Neo4j

Outputs (reports/):
    top_entities.csv         most-mentioned entities per type
    analytics_pagerank.csv   PageRank + degree per entity
    analytics_communities.csv  Louvain communities with their top members
    trends_<type>.csv        yearly mention counts and share for the top-10 entities of each type
and (unless --no-writeback) stores `pagerank` and `community` on the nodes in Neo4j for the dashboard.

HOW TO INTERPRET (say this in your report; it is easy to over-claim):
  * The relation graph has edges Method->Dataset, Method->Task and Method->Method (better -> baseline).
    PageRank therefore measures "how much the rest of the graph points to this entity": heavily used
    datasets and tasks, and methods that are frequently used as baselines. It is NOT a measure of
    which method is best.
  * Louvain finds groups of entities that are densely connected to each other. Treat them as
    candidate research clusters and name them by reading their top members.
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

import networkx as nx
import pandas as pd
from networkx.algorithms.community import louvain_communities

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "graph"))
from neo4j_client import read, write  # noqa: E402

LABELS = ["Method", "Task", "Dataset", "Metric"]
OUT = Path("reports")


def build_graph() -> nx.DiGraph:
    rows = read("""
        MATCH (a)-[r:EVALUATED_ON|USED_FOR|IMPROVES]->(b)
        RETURN labels(a)[0] AS la, a.name AS a, labels(b)[0] AS lb, b.name AS b, r.count AS w
    """)
    G = nx.DiGraph()
    for r in rows:
        u, v = (r["la"], r["a"]), (r["lb"], r["b"])      # (label, name): same name may exist under two types
        w = r["w"] or 1
        if G.has_edge(u, v):
            G[u][v]["weight"] += w
        else:
            G.add_edge(u, v, weight=w)
    return G


def pagerank_report(G: nx.DiGraph, top: int) -> dict:
    pr = nx.pagerank(G, alpha=0.85, weight="weight")
    rows = [{"label": n[0], "name": n[1], "pagerank": s,
             "in_degree": G.in_degree(n), "out_degree": G.out_degree(n),
             "weighted_in": G.in_degree(n, weight="weight")} for n, s in pr.items()]
    df = pd.DataFrame(rows).sort_values("pagerank", ascending=False)
    df.to_csv(OUT / "analytics_pagerank.csv", index=False)
    for label in LABELS:
        sub = df[df["label"] == label].head(top)
        if sub.empty:
            continue
        print(f"\nTop {len(sub)} {label}s by PageRank")
        print(sub[["name", "pagerank", "in_degree", "weighted_in"]].to_string(index=False, float_format=lambda x: f"{x:.4f}"))
    return pr


def community_report(G: nx.DiGraph, pr: dict) -> dict:
    U = nx.Graph()
    for u, v, d in G.edges(data=True):
        if U.has_edge(u, v):
            U[u][v]["weight"] += d["weight"]
        else:
            U.add_edge(u, v, weight=d["weight"])
    comms = sorted(louvain_communities(U, weight="weight", seed=42), key=len, reverse=True)

    membership, rows = {}, []
    for cid, nodes in enumerate(comms):
        for n in nodes:
            membership[n] = cid
        ranked = sorted(nodes, key=lambda n: -pr.get(n, 0))
        comp = Counter(n[0] for n in nodes)
        rows.append({"community": cid, "size": len(nodes),
                     **{f"{t.lower()}s": comp.get(t, 0) for t in LABELS},
                     "top_members": "; ".join(f"{n[1]} ({n[0]})" for n in ranked[:8])})
    pd.DataFrame(rows).to_csv(OUT / "analytics_communities.csv", index=False)

    print(f"\nLouvain found {len(comms)} communities; the 8 largest:")
    for r in rows[:8]:
        print(f"  #{r['community']} size {r['size']}: {r['top_members']}")
    return membership


def writeback(pr: dict, membership: dict) -> None:
    for label in LABELS:
        rows = [{"name": n[1], "pr": float(s), "comm": int(membership[n])}
                for n, s in pr.items() if n[0] == label]
        for i in range(0, len(rows), 1000):
            write(f"UNWIND $rows AS row MATCH (n:{label} {{name: row.name}}) "
                  f"SET n.pagerank = row.pr, n.community = row.comm", {"rows": rows[i:i + 1000]})
    print("\nStored pagerank and community on the nodes in Neo4j.")


def top_entities_and_trends() -> None:
    per_year = {r["year"]: r["n"] for r in read(
        "MATCH (p:Paper) WHERE p.year IS NOT NULL RETURN p.year AS year, count(*) AS n")}
    print("\nPapers per year:", dict(sorted(per_year.items())))

    top_rows = []
    for label in LABELS:
        top = read(f"MATCH (p:Paper)-[:MENTIONS]->(n:{label}) "
                   f"RETURN n.name AS name, count(p) AS papers ORDER BY papers DESC LIMIT 20")
        top_rows += [{"label": label, **r} for r in top]

        rows = read(f"MATCH (p:Paper)-[:MENTIONS]->(n:{label}) WHERE p.year IS NOT NULL "
                    f"RETURN p.year AS year, n.name AS name, count(DISTINCT p) AS papers")
        if not rows:
            continue
        df = pd.DataFrame(rows)
        keep = df.groupby("name")["papers"].sum().nlargest(10).index
        sub = df[df["name"].isin(keep)].copy()
        sub["share"] = sub.apply(lambda r: r["papers"] / per_year[r["year"]], axis=1)
        sub.sort_values(["name", "year"]).to_csv(OUT / f"trends_{label.lower()}.csv", index=False)
        if label in ("Method", "Dataset"):
            print(f"\n{label} mentions per year (top 5):")
            top5 = sub.groupby("name")["papers"].sum().nlargest(5).index
            print(sub[sub["name"].isin(top5)].pivot(index="year", columns="name", values="papers")
                  .fillna(0).astype(int).to_string())
    pd.DataFrame(top_rows).to_csv(OUT / "top_entities.csv", index=False)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-writeback", action="store_true")
    ap.add_argument("--top", type=int, default=10)
    args = ap.parse_args()
    OUT.mkdir(exist_ok=True)

    G = build_graph()
    print(f"Relation graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    if G.number_of_edges() == 0:
        raise SystemExit("No relationships found. Load the graph first (src/graph/load_graph.py).")

    pr = pagerank_report(G, args.top)
    membership = community_report(G, pr)
    if not args.no_writeback:
        writeback(pr, membership)
    top_entities_and_trends()
    print("\nCSV files saved in reports/")


if __name__ == "__main__":
    main()
