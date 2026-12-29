"""
SciGraph dashboard (Days 22-24).

Run from the repo root:
    pip install streamlit pyvis plotly pandas
    streamlit run app/streamlit_app.py

Tabs:
    Ask             natural-language question -> Cypher -> answer + supporting papers
    Explore graph   interactive neighborhood of one entity (pyvis)
    Analytics       most mentioned, PageRank, communities, trends over time
    Evaluation      extraction scores and query-interface results (read from reports/)
    About           what this is, how it works, limitations

Optional environment variable:
    APP_PASSCODE    if set, the Ask tab asks for it. Use this on a public demo so strangers cannot
                    spend your LLM quota.
"""
import json
import os
import sys
import tempfile
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
import streamlit.components.v1 as components
from pyvis.network import Network

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
for sub in ("graph", "query"):
    sys.path.insert(0, str(ROOT / "src" / sub))

from neo4j_client import read  # noqa: E402

LABELS = ["Method", "Task", "Dataset", "Metric"]
COLORS = {"Method": "#4C78A8", "Task": "#F58518", "Dataset": "#54A24B", "Metric": "#B279A2"}
REL_COLORS = {"EVALUATED_ON": "#54A24B", "USED_FOR": "#F58518", "IMPROVES": "#E45756"}
EXAMPLES = [
    "Which datasets are mentioned in the most papers?",
    "How many papers were published each year?",
    "Which methods are used for question answering?",
    "Which baselines are beaten by the most methods?",
]

st.set_page_config(page_title="SciGraph", layout="wide")


# ---------- helpers ----------
@st.cache_data(ttl=600, show_spinner=False)
def q(cypher: str, params_json: str = "{}") -> list[dict]:
    """Cached read-only query (cache expires after 10 minutes)."""
    return read(cypher, json.loads(params_json))


def arxiv_link(paper_id: str) -> str:
    return f"https://arxiv.org/abs/{paper_id}"


def tidy(rows: list[dict]) -> pd.DataFrame:
    """Show list columns (such as paper ids) as short counts so tables stay readable."""
    df = pd.DataFrame(rows)
    for col in df.columns:
        if df[col].map(lambda v: isinstance(v, list)).any():
            df[col] = df[col].map(lambda v: f"{len(v)} item(s)" if isinstance(v, list) else v)
    return df


def show_papers(papers: list[dict]) -> None:
    for p in papers:
        st.markdown(f"- [{p['id']}]({arxiv_link(p['id'])}) ({p['published']}): {p['title']}")


# ---------- connection check ----------
try:
    q("RETURN 1 AS ok")
except Exception as e:  # noqa: BLE001
    st.error("Cannot reach the Neo4j database. Check NEO4J_URI, NEO4J_USERNAME and NEO4J_PASSWORD in .env "
             "(run `python src/graph/neo4j_client.py` for a diagnosis).")
    st.caption(f"Details: {str(e)[:200]}")
    st.stop()

# ---------- sidebar ----------
counts = {r["label"]: r["n"] for r in q("MATCH (n) RETURN labels(n)[0] AS label, count(*) AS n")}
rel_counts = {r["type"]: r["n"] for r in q("MATCH ()-[r]->() RETURN type(r) AS type, count(*) AS n")}
st.sidebar.title("SciGraph")
st.sidebar.caption("A knowledge graph of research papers, built from arXiv abstracts with NLP and an LLM.")
st.sidebar.metric("Papers", counts.get("Paper", 0))
c1, c2 = st.sidebar.columns(2)
for i, label in enumerate(LABELS):
    (c1 if i % 2 == 0 else c2).metric(f"{label}s", counts.get(label, 0))
st.sidebar.caption("Relationships: " + ", ".join(f"{k} {v}" for k, v in sorted(rel_counts.items())))

st.title("SciGraph: exploring research papers as a knowledge graph")
tab_ask, tab_graph, tab_an, tab_eval, tab_about = st.tabs(
    ["Ask", "Explore graph", "Analytics", "Evaluation", "About"])

# ---------- Ask ----------
with tab_ask:
    st.subheader("Ask the knowledge graph")
    st.caption("Your question is translated into a read-only database query. The answer is the query result, "
               "not text written by the model, so nothing is made up.")

    passcode = os.getenv("APP_PASSCODE")
    allowed = True
    if passcode:
        allowed = st.text_input("Passcode (needed to use the Ask tab)", type="password") == passcode
        if not allowed:
            st.info("Enter the passcode to ask questions.")

    if allowed:
        def set_question(text: str) -> None:
            st.session_state["question"] = text

        st.write("Try an example:")
        cols = st.columns(len(EXAMPLES))
        for col, ex in zip(cols, EXAMPLES):
            col.button(ex, on_click=set_question, args=(ex,), key=f"ex_{ex}")

        question = st.text_input("Your question", key="question",
                                 placeholder="For example: Which methods improve on BM25?")
        if st.button("Ask", type="primary") and question.strip():
            try:
                from nl2cypher import answer
            except Exception as e:  # noqa: BLE001
                st.error(f"The query engine could not be loaded: {str(e)[:200]}")
                st.stop()
            with st.spinner("Translating the question and querying the graph..."):
                res = answer(question.strip())

            if res["status"] == "ok":
                if res["rows"]:
                    st.dataframe(tidy(res["rows"]), hide_index=True)
                else:
                    st.info("The query ran, but the graph has no matching data.")
                if res["papers"]:
                    st.markdown("**Supporting papers**")
                    show_papers(res["papers"][:8])
            elif res["status"] == "unsupported":
                st.warning("This question cannot be answered from the graph's schema "
                           "(papers, methods, tasks, datasets, metrics and their relationships).")
            else:
                st.error("Could not answer this question. Try rephrasing it.")
                if res["error"]:
                    st.caption(f"Details: {res['error'][:250]}")
            if res["cypher"]:
                with st.expander("Show the generated Cypher query"):
                    st.code(res["cypher"], language="sql")

# ---------- Explore graph ----------
with tab_graph:
    st.subheader("Explore an entity's neighborhood")
    left, right, third = st.columns([1, 2, 1])
    label = left.selectbox("Entity type", LABELS, key="graph_label")
    options = q(f"MATCH (p:Paper)-[:MENTIONS]->(n:{label}) RETURN n.name AS name, count(DISTINCT p) AS papers "
                f"ORDER BY papers DESC, name LIMIT 500")
    papers_of = {o["name"]: o["papers"] for o in options}
    if not options:
        st.info(f"No {label} nodes in the graph yet.")
    else:
        name = right.selectbox("Entity (type to search)", list(papers_of),
                               format_func=lambda n: f"{n}  ({papers_of[n]} papers)", key="graph_entity")
        limit = third.slider("Max connections", 10, 80, 30, step=5)

        edge_rows = q(
            f"MATCH (c:{label} {{name: $name}})-[r:EVALUATED_ON|USED_FOR|IMPROVES]-(o) "
            "RETURN startNode(r).name AS src, labels(startNode(r))[0] AS src_label, "
            "endNode(r).name AS dst, labels(endNode(r))[0] AS dst_label, type(r) AS rel, r.count AS weight "
            "ORDER BY r.count DESC LIMIT $limit",
            json.dumps({"name": name, "limit": limit}))

        if not edge_rows:
            st.info("This entity is mentioned in papers but has no extracted relationships, "
                    "so there is nothing to draw. The papers are listed below.")
        else:
            net = Network(height="560px", width="100%", directed=True, cdn_resources="remote",
                          bgcolor="#ffffff", font_color="#222222")
            seen = set()

            def add_node(lbl: str, nm: str) -> str:
                node_id = f"{lbl}|{nm}"
                if node_id not in seen:
                    is_center = (lbl, nm) == (label, name)
                    short = nm if len(nm) <= 28 else nm[:26] + "..."
                    net.add_node(node_id, label=short, title=f"{lbl}: {nm}", color=COLORS[lbl],
                                 size=32 if is_center else 18)
                    seen.add(node_id)
                return node_id

            add_node(label, name)
            for r in edge_rows:
                src, dst = add_node(r["src_label"], r["src"]), add_node(r["dst_label"], r["dst"])
                weight = r["weight"] or 1
                net.add_edge(src, dst, title=f"{r['rel']} ({weight} paper(s))",
                             color=REL_COLORS.get(r["rel"], "#999999"), width=1 + min(weight, 6))

            try:
                html = net.generate_html()
            except Exception:  # older pyvis versions
                tmp = Path(tempfile.mkdtemp()) / "graph.html"
                net.write_html(str(tmp))
                html = tmp.read_text(encoding="utf-8")
            components.html(html, height=580, scrolling=False)

            legend = " &nbsp; ".join(f"<span style='color:{c}'>&#9632;</span> {l}" for l, c in COLORS.items())
            legend += " &nbsp;|&nbsp; edges: " + " &nbsp; ".join(
                f"<span style='color:{c}'>&#9632;</span> {r}" for r, c in REL_COLORS.items())
            st.markdown(legend, unsafe_allow_html=True)
            st.caption("Arrows point from the head to the tail of the relationship. For IMPROVES the arrow "
                       "points from the better method to the baseline it beats. Hover over an edge to see "
                       "how many papers support it.")

        st.markdown(f"**Papers that mention {name}**")
        papers = q(f"MATCH (p:Paper)-[:MENTIONS]->(n:{label} {{name: $name}}) "
                   "RETURN p.id AS id, p.title AS title, p.published AS published "
                   "ORDER BY p.published DESC LIMIT 20", json.dumps({"name": name}))
        show_papers(papers)

# ---------- Analytics ----------
with tab_an:
    st.subheader("Analytics")
    a_label = st.selectbox("Entity type", LABELS, key="an_label")
    col_a, col_b = st.columns(2)

    with col_a:
        st.markdown(f"**Most mentioned {a_label.lower()}s** (number of papers)")
        top = pd.DataFrame(q(f"MATCH (p:Paper)-[:MENTIONS]->(n:{a_label}) RETURN n.name AS name, "
                             f"count(DISTINCT p) AS papers ORDER BY papers DESC LIMIT 15"))
        if not top.empty:
            fig = px.bar(top.sort_values("papers"), x="papers", y="name", orientation="h")
            fig.update_layout(height=460, margin=dict(l=0, r=0, t=10, b=0), yaxis_title=None)
            st.plotly_chart(fig)

    with col_b:
        st.markdown(f"**Highest PageRank among {a_label.lower()}s**")
        pr = pd.DataFrame(q(f"MATCH (n:{a_label}) WHERE n.pagerank IS NOT NULL "
                            f"RETURN n.name AS name, n.pagerank AS pagerank, n.community AS community "
                            f"ORDER BY pagerank DESC LIMIT 15"))
        if pr.empty:
            st.info("No PageRank scores stored yet. Run `python src/analytics/analytics.py`.")
        else:
            pr["pagerank"] = pr["pagerank"].round(4)
            st.dataframe(pr, hide_index=True)
        st.caption("PageRank here means how much of the graph points at an entity (heavily used datasets and "
                   "tasks, often-beaten baselines). It does not measure which method is best.")

    st.markdown("**Papers per year**")
    per_year = pd.DataFrame(q("MATCH (p:Paper) WHERE p.year IS NOT NULL RETURN p.year AS year, "
                              "count(*) AS papers ORDER BY year"))
    if not per_year.empty:
        fig = px.bar(per_year, x="year", y="papers")
        fig.update_layout(height=260, margin=dict(l=0, r=0, t=10, b=0))
        fig.update_xaxes(dtick=1)
        st.plotly_chart(fig)

    st.markdown("**Research communities** (groups of densely connected entities, found with Louvain)")
    comm_path = REPORTS / "analytics_communities.csv"
    if comm_path.exists():
        comm = pd.read_csv(comm_path)
        min_size = st.slider("Minimum community size", 2, 20, 4)
        st.dataframe(comm[comm["size"] >= min_size][["community", "size", "top_members"]], hide_index=True)
        st.caption("On a small graph most communities are tiny. Read the top members to judge whether a group "
                   "forms a meaningful research theme.")
    else:
        st.info("Run `python src/analytics/analytics.py` to create the communities file.")

    st.markdown("**Trends over time**")
    trend_path = REPORTS / f"trends_{a_label.lower()}.csv"
    if trend_path.exists():
        tdf = pd.read_csv(trend_path)
        names = sorted(tdf["name"].unique())
        default = list(tdf.groupby("name")["papers"].sum().nlargest(4).index)
        chosen = st.multiselect("Entities to compare", names, default=default)
        measure = st.radio("Measure", ["Share of that year's papers", "Number of papers"], horizontal=True)
        col = "share" if measure.startswith("Share") else "papers"
        sub = tdf[tdf["name"].isin(chosen)].sort_values("year")
        if not sub.empty:
            fig = px.line(sub, x="year", y=col, color="name", markers=True)
            fig.update_xaxes(dtick=1)
            fig.update_layout(height=380, margin=dict(l=0, r=0, t=10, b=0))
            st.plotly_chart(fig)
        st.caption("Share = mentions divided by all papers in the dataset for that year. Use it instead of raw "
                   "counts, because the number of papers per year differs. Years with very few papers give "
                   "noisy shares.")
    else:
        st.info("Run `python src/analytics/analytics.py` to create the trend files.")

# ---------- Evaluation ----------
with tab_eval:
    st.subheader("Evaluation")
    st.markdown("**Extraction quality** (exact match against hand-labeled abstracts)")
    summary_path = REPORTS / "eval_summary.csv"
    if summary_path.exists():
        st.dataframe(pd.read_csv(summary_path), hide_index=True)
        st.caption("`dev` = abstracts used while tuning the prompt. `heldout` = abstracts never used for tuning, "
                   "so those are the honest numbers.")
    else:
        st.info("No results yet. Run `python src/evaluation/evaluate.py --pred ... --name ... --save`.")

    st.markdown("**Natural-language query interface**")
    nl_path = REPORTS / "nl2cypher_eval.csv"
    if nl_path.exists():
        nl = pd.read_csv(nl_path)
        grade_col = next((c for c in nl.columns if c.startswith("correct")), None)
        m1, m2 = st.columns(2)
        m1.metric("Ran without error", f"{(nl['status'] == 'ok').sum()} / {len(nl)}")
        if grade_col:
            graded = nl[grade_col].astype(str).str.strip().str.lower().isin(["yes", "no"])
            right = nl[grade_col].astype(str).str.strip().str.lower().eq("yes").sum()
            m2.metric("Judged correct (manual grading)", f"{right} / {int(graded.sum())}")
        with st.expander("Show all test questions"):
            st.dataframe(nl[["question", "status", "n_rows"]], hide_index=True)
    else:
        st.info("No query-interface results yet.")

# ---------- About ----------
with tab_about:
    st.subheader("About this project")
    st.markdown("""
**What it does.** It reads research-paper abstracts from arXiv and extracts four kinds of things:
*methods, tasks, datasets and metrics*, plus three kinds of relationships between them
(*evaluated on*, *used for*, *improves*). Everything is stored in a Neo4j knowledge graph that you can
explore visually or query in plain English.

**Pipeline.** arXiv API, then extraction (a SciSpaCy baseline and an LLM with structured output),
then cleaning, then entity resolution (merging different spellings of the same thing), then Neo4j,
then graph analytics, then a natural-language to Cypher query interface.

**Safety.** Questions are turned into read-only queries. They pass a string-level safety check and run
in a read-only database transaction, so the interface cannot modify the data.

**Limitations.** Only abstracts are used, not full papers. The schema is deliberately small. The LLM can
miss or mislabel entities (see the Evaluation tab). The dataset is a sample of arXiv papers, not all of them.
""")