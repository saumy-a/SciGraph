"""
Days 12-14: Entity resolution (merge different spellings of the same thing).

Run from the repo root:
    python src/resolution/resolve_entities.py --no-embed              # Day 12: exact + acronym + fuzzy only
    python src/resolution/resolve_entities.py                         # Day 13: adds sentence embeddings
    python src/resolution/resolve_entities.py --fuzzy 90 --embed 0.88 # try other thresholds

Input : data/processed/extractions_clean.json   (from clean_extractions.py)
Output: data/processed/extractions_resolved.json  (entities/relations renamed to canonical names)
        data/processed/alias_map.json             {type: {canonical: [all spellings]}}
        reports/merge_edges.csv                   every merge decision, with method and score

Stages (merging only happens WITHIN the same entity type):
  1. normalized-exact : same text after lowercasing, removing hyphens/punctuation/spaces,
                        and dropping trailing words like "model" or "dataset"
  2. acronym          : "RAG" <-> "Retrieval-Augmented Generation" (initials of the long form)
  3. fuzzy            : RapidFuzz token_sort_ratio >= --fuzzy
  4. embedding        : sentence-transformers cosine similarity >= --embed
Safety guards: keys with different numbers never merge (GPT-3 vs GPT-4), very short keys only
merge when exactly equal, and you can block or force merges in the overrides file.

Overrides file (data/processed/resolution_overrides.json, created on first run):
    {"never_merge": [["BERT", "RoBERTa"]],
     "force_merge": [["Natural Questions", "NQ"]],
     "canonical":   {"retrieval augmented generation": "RAG"}}
"""
import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from rapidfuzz import fuzz, process

IN_DEFAULT = "data/processed/extractions_clean.json"
OUT_DIR = Path("data/processed")
REPORT_DIR = Path("reports")
OVERRIDES_PATH = OUT_DIR / "resolution_overrides.json"

TYPES = ["Method", "Task", "Dataset", "Metric"]
REL_TYPES = {"EVALUATED_ON": ("Method", "Dataset"), "USED_FOR": ("Method", "Task"),
             "IMPROVES": ("Method", "Method")}
GENERIC_SUFFIXES = {"model", "models", "method", "methods", "approach", "framework", "system",
                    "systems", "dataset", "datasets", "benchmark", "benchmarks", "corpus", "task", "tasks"}
ACRONYM_STOP = {"of", "for", "and", "the", "in", "on", "with", "to"}
MIN_FUZZY_LEN = 4   # keys shorter than this (without spaces) only merge when exactly equal
CHUNK = 1000


# ---------- normalization helpers ----------
def norm_key(text: str) -> str:
    t = text.lower()
    t = re.sub(r"[-_/]", " ", t)
    t = re.sub(r"[^\w.+# ]", "", t)
    t = re.sub(r"\s+", " ", t).strip(" .")
    tokens = t.split()
    while len(tokens) > 1 and tokens[-1] in GENERIC_SUFFIXES:
        tokens.pop()
    return " ".join(tokens)


def compact(key: str) -> str:
    return key.replace(" ", "")


def digits(key: str) -> tuple:
    return tuple(sorted(re.findall(r"\d+(?:\.\d+)?", key)))


def initials(key: str) -> str | None:
    toks = [t for t in key.split() if t not in ACRONYM_STOP and t[0].isalpha()]
    return "".join(t[0] for t in toks) if len(toks) >= 3 else None


# ---------- union-find with "never merge" protection ----------
class UnionFind:
    def __init__(self, items):
        self.parent = {i: i for i in items}
        self.members = {i: {i} for i in items}

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b, never_pairs) -> str:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return "same"
        for x, y in never_pairs:
            if (x in self.members[ra] and y in self.members[rb]) or \
               (x in self.members[rb] and y in self.members[ra]):
                return "blocked"
        if len(self.members[ra]) < len(self.members[rb]):
            ra, rb = rb, ra
        self.parent[rb] = ra
        self.members[ra] |= self.members.pop(rb)
        return "merged"


# ---------- candidate generation ----------
def fuzzy_candidates(keys: list[str], threshold: float) -> list[tuple]:
    out = []
    if not keys:
        return out
    for s in range(0, len(keys), CHUNK):
        m = process.cdist(keys[s:s + CHUNK], keys, scorer=fuzz.token_sort_ratio,
                          score_cutoff=threshold, dtype=np.uint8, workers=-1)
        for r, c in zip(*np.nonzero(m)):
            i, j = s + int(r), int(c)
            if i < j:
                out.append((keys[i], keys[j], float(m[r, c])))
    return out


def embed_candidates(keys: list[str], model, threshold: float) -> list[tuple]:
    out = []
    if not keys:
        return out
    emb = model.encode(keys, batch_size=128, normalize_embeddings=True, show_progress_bar=False)
    for s in range(0, len(keys), CHUNK):
        sims = emb[s:s + CHUNK] @ emb.T
        for r, c in zip(*np.where(sims >= threshold)):
            i, j = s + int(r), int(c)
            if i < j:
                out.append((keys[i], keys[j], round(float(sims[r, c]), 3)))
    return out


# ---------- main ----------
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--inp", default=IN_DEFAULT)
    ap.add_argument("--fuzzy", type=float, default=92, help="RapidFuzz threshold, 0-100")
    ap.add_argument("--embed", type=float, default=0.90, help="cosine similarity threshold, 0-1")
    ap.add_argument("--no-embed", action="store_true", help="skip the embedding stage")
    args = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(exist_ok=True)
    if not OVERRIDES_PATH.exists():
        OVERRIDES_PATH.write_text(json.dumps(
            {"never_merge": [], "force_merge": [], "canonical": {}}, indent=2), encoding="utf-8")
        print(f"Created empty overrides file: {OVERRIDES_PATH}")
    ov = json.loads(OVERRIDES_PATH.read_text(encoding="utf-8"))
    never_pairs = [(norm_key(a), norm_key(b)) for a, b in ov.get("never_merge", [])]
    force_pairs = [(norm_key(a), norm_key(b)) for a, b in ov.get("force_merge", [])]
    canon_override = {norm_key(k): v for k, v in ov.get("canonical", {}).items()}

    preds = json.loads(Path(args.inp).read_text(encoding="utf-8"))

    # collect mentions per type
    raw_counts = {t: defaultdict(Counter) for t in TYPES}   # key -> Counter(raw text)
    paper_sets = {t: defaultdict(set) for t in TYPES}       # key -> set(paper ids)
    for p in preds:
        for e in p["entities"]:
            k = norm_key(e["text"])
            if k:
                raw_counts[e["type"]][k][e["text"]] += 1
                paper_sets[e["type"]][k].add(p["paper_id"])

    model = None
    if not args.no_embed:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer("all-MiniLM-L6-v2")

    mapping, alias_map, edge_rows = {}, {}, []
    for etype in TYPES:
        keys = sorted(raw_counts[etype])
        if not keys:
            continue
        uf = UnionFind(keys)
        pcount = {k: len(paper_sets[etype][k]) for k in keys}

        def try_merge(a, b, method, score, respect_never=True):
            status = uf.union(a, b, never_pairs if respect_never else [])
            if status == "merged":
                edge_rows.append([etype, a, b, method, score, pcount[a], pcount[b]])

        for a, b in force_pairs:                                  # manual merges first
            if a in uf.parent and b in uf.parent:
                try_merge(a, b, "manual", 1.0, respect_never=False)

        groups = defaultdict(list)                                # stage 1: normalized-exact
        for k in keys:
            groups[compact(k)].append(k)
        for g in groups.values():
            for k in g[1:]:
                try_merge(g[0], k, "normalized-exact", 1.0)

        keyset = set(keys)                                        # stage 2: acronym
        for k in keys:
            ini = initials(k)
            if ini and ini in keyset:
                try_merge(k, ini, "acronym", 1.0)

        eligible = [k for k in keys if len(compact(k)) >= MIN_FUZZY_LEN]
        cands = [(a, b, s / 100) for a, b, s in fuzzy_candidates(eligible, args.fuzzy)]   # stage 3: fuzzy
        for a, b, s in sorted(cands, key=lambda x: -x[2]):
            if digits(a) == digits(b):
                try_merge(a, b, "fuzzy", round(s, 3))

        if model is not None:                                     # stage 4: embeddings
            cands = embed_candidates(eligible, model, args.embed)
            for a, b, s in sorted(cands, key=lambda x: -x[2]):
                if digits(a) == digits(b):
                    try_merge(a, b, "embedding", s)

        clusters = defaultdict(list)
        for k in keys:
            clusters[uf.find(k)].append(k)

        alias_map[etype] = {}
        for members in clusters.values():
            override = next((canon_override[m] for m in members if m in canon_override), None)
            best = sorted(members, key=lambda k: (-pcount[k], len(k), k))[0]
            canonical = override or raw_counts[etype][best].most_common(1)[0][0]
            for k in members:
                mapping[(etype, k)] = canonical
            spellings = sorted({raw for k in members for raw in raw_counts[etype][k]})
            if len(spellings) > 1:
                alias_map[etype][canonical] = spellings

        print(f"{etype:8s}: {len(keys):6d} distinct names -> {len(clusters):6d} after merging "
              f"({len(alias_map[etype])} merged groups)")

    # rewrite every paper with canonical names
    resolved = []
    for p in preds:
        ents, seen = [], set()
        for e in p["entities"]:
            k = norm_key(e["text"])
            canon = mapping.get((e["type"], k))
            if not canon or (e["type"], canon.lower()) in seen:
                continue
            seen.add((e["type"], canon.lower()))
            ents.append({"text": canon, "type": e["type"]})
        rels, rseen = [], set()
        for r in p["relations"]:
            ht, tt = REL_TYPES[r["relation"]]
            h, t = mapping.get((ht, norm_key(r["head"]))), mapping.get((tt, norm_key(r["tail"])))
            if not h or not t or (ht == tt and h.lower() == t.lower()):
                continue
            key = (h.lower(), r["relation"], t.lower())
            if key not in rseen:
                rseen.add(key)
                rels.append({"head": h, "relation": r["relation"], "tail": t})
        resolved.append({"paper_id": p["paper_id"], "entities": ents, "relations": rels})

    (OUT_DIR / "extractions_resolved.json").write_text(json.dumps(resolved, indent=2), encoding="utf-8")
    (OUT_DIR / "alias_map.json").write_text(json.dumps(alias_map, indent=2, ensure_ascii=False), encoding="utf-8")
    edge_rows.sort(key=lambda r: (r[3] == "manual", r[4]))      # least confident first
    with open(REPORT_DIR / "merge_edges.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["type", "name_a", "name_b", "method", "score", "papers_a", "papers_b", "verdict"])
        w.writerows([r + [""] for r in edge_rows])

    print(f"\n{len(edge_rows)} merges made. Methods used: {dict(Counter(r[3] for r in edge_rows))}")
    big = sorted(((len(v), c, t) for t, d in alias_map.items() for c, v in d.items()), reverse=True)[:8]
    print("Largest merged groups (check these for chaining mistakes):")
    for size, canon, t in big:
        print(f"  {size:3d} spellings -> [{t}] {canon}")
    print("\nReview reports/merge_edges.csv, lowest scores first. Block bad merges via never_merge in",
          OVERRIDES_PATH)


if __name__ == "__main__":
    main()