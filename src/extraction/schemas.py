"""
Pydantic schemas for LLM extraction output, plus a cleaning step.

Two layers of protection against bad LLM output:
  1. Pydantic rejects anything that does not match the schema (wrong types, bad JSON shape).
  2. clean_output() removes hallucinations: entities that are not in the abstract,
     relations whose endpoints were not extracted, and relations with the wrong
     entity types (e.g. EVALUATED_ON must go Method -> Dataset).
"""
from typing import Literal

from pydantic import BaseModel, Field, field_validator

EntityType = Literal["Method", "Task", "Dataset", "Metric"]
RelationType = Literal["EVALUATED_ON", "USED_FOR", "IMPROVES"]

# (head type, tail type) allowed for each relation
RELATION_RULES = {
    "EVALUATED_ON": ("Method", "Dataset"),
    "USED_FOR": ("Method", "Task"),
    "IMPROVES": ("Method", "Method"),
}


def _strip_nonempty(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("must not be empty")
    return v


class Entity(BaseModel):
    text: str
    type: EntityType

    _strip = field_validator("text")(_strip_nonempty)


class Relation(BaseModel):
    head: str
    relation: RelationType
    tail: str

    _strip_head = field_validator("head")(_strip_nonempty)
    _strip_tail = field_validator("tail")(_strip_nonempty)


class LLMOutput(BaseModel):
    """What we ask the LLM to return (no paper_id; we add that ourselves)."""
    entities: list[Entity] = Field(default_factory=list)
    relations: list[Relation] = Field(default_factory=list)


class Extraction(BaseModel):
    """Final cleaned result for one paper."""
    paper_id: str
    entities: list[Entity]
    relations: list[Relation]


def clean_output(paper_id: str, abstract: str, out: LLMOutput) -> tuple[Extraction, dict]:
    """Validate an LLMOutput against the abstract. Returns (Extraction, stats)."""
    stats = {"entities_dropped": 0, "relations_dropped": 0}
    lower_abs = abstract.lower()

    # --- entities: must appear in the abstract; use the abstract's exact spelling ---
    entities, lookup = [], {}
    for e in out.entities:
        idx = lower_abs.find(e.text.lower())
        if idx == -1:
            stats["entities_dropped"] += 1
            continue
        exact = abstract[idx: idx + len(e.text)]
        key = exact.lower()
        if key in lookup:                      # duplicate
            continue
        lookup[key] = (exact, e.type)
        entities.append(Entity(text=exact, type=e.type))

    # --- relations: endpoints must exist and types must fit the relation ---
    relations, seen = [], set()
    for r in out.relations:
        h, t = lookup.get(r.head.lower()), lookup.get(r.tail.lower())
        if not h or not t or (h[1], t[1]) != RELATION_RULES[r.relation]:
            stats["relations_dropped"] += 1
            continue
        key = (h[0].lower(), r.relation, t[0].lower())
        if key in seen:
            continue
        seen.add(key)
        relations.append(Relation(head=h[0], relation=r.relation, tail=t[0]))

    return Extraction(paper_id=paper_id, entities=entities, relations=relations), stats