"""
Tests for the Cypher safety guard. Run from the repo root:
    pip install pytest
    pytest tests/ -v
"""
import sys

import pytest

sys.path.insert(0, "src/query")
from cypher_guard import UnsafeQuery, validate  # noqa: E402


def test_simple_read_query_passes():
    q = validate("MATCH (m:Method) RETURN m.name LIMIT 5")
    assert q == "MATCH (m:Method) RETURN m.name LIMIT 5"


def test_limit_is_added_when_missing():
    assert validate("MATCH (m:Method) RETURN m.name").endswith("LIMIT 100")


def test_trailing_semicolon_is_removed():
    assert not validate("MATCH (m:Method) RETURN m.name LIMIT 5;").endswith(";")


def test_keyword_inside_string_literal_is_allowed():
    q = "MATCH (m:Method) WHERE toLower(m.name) = 'set transformer' RETURN m.name"
    assert "set transformer" in validate(q)


@pytest.mark.parametrize("bad", [
    "MATCH (n) DETACH DELETE n",
    "MATCH (n) SET n.name = 'x' RETURN n",
    "CREATE (n:Method {name: 'x'}) RETURN n",
    "MATCH (n) MERGE (m:Method {name: 'x'}) RETURN m",
    "MATCH (n) REMOVE n.name RETURN n",
    "CALL dbms.components()",
    "MATCH (n) CALL { MATCH (m) RETURN m } RETURN n",
    "LOAD CSV FROM 'http://example.com/x.csv' AS row RETURN row",
])
def test_write_and_procedure_queries_are_rejected(bad):
    with pytest.raises(UnsafeQuery):
        validate(bad)


def test_multiple_statements_are_rejected():
    with pytest.raises(UnsafeQuery):
        validate("MATCH (n) RETURN n; MATCH (m) RETURN m")


def test_comments_are_rejected():
    with pytest.raises(UnsafeQuery):
        validate("MATCH (n) RETURN n // hidden")


def test_backticks_are_rejected():
    with pytest.raises(UnsafeQuery):
        validate("MATCH (n:`Method`) RETURN n")


def test_query_without_return_is_rejected():
    with pytest.raises(UnsafeQuery):
        validate("MATCH (n:Method)")


def test_empty_query_is_rejected():
    with pytest.raises(UnsafeQuery):
        validate("   ")