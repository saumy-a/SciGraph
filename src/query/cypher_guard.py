"""
Safety guard for LLM-generated Cypher. Only plain read queries get through.

This is ONE of two safety layers:
  1. This module rejects anything that is not a simple read query (string checks).
  2. neo4j_client.read() runs the query in a read-only transaction, so even if something
     slipped past layer 1 the database itself would refuse to write.

String literals are blanked out before checking, so a harmless name such as
'set transformer' does not trigger the SET rule.
"""
import re

MAX_LEN = 2000
FORBIDDEN = {"CREATE", "MERGE", "DELETE", "DETACH", "SET", "REMOVE", "DROP", "LOAD", "CALL",
             "FOREACH", "GRANT", "DENY", "REVOKE", "START", "USING"}
_STRING_RE = re.compile(r"'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\"")
_START_RE = re.compile(r"\s*(OPTIONAL\s+MATCH|MATCH|WITH|UNWIND|RETURN)\b")


class UnsafeQuery(ValueError):
    """Raised when a generated query is not an allowed read-only query."""


def validate(query: str, default_limit: int = 100) -> str:
    """Return the query (with a LIMIT added if missing) or raise UnsafeQuery."""
    q = (query or "").strip().rstrip(";").strip()
    if not q:
        raise UnsafeQuery("empty query")
    if len(q) > MAX_LEN:
        raise UnsafeQuery("query too long")

    body = _STRING_RE.sub("''", q)                 # ignore the contents of string literals
    if ";" in body:
        raise UnsafeQuery("multiple statements are not allowed")
    if "//" in body or "/*" in body:
        raise UnsafeQuery("comments are not allowed")
    if "`" in body:
        raise UnsafeQuery("backtick-quoted identifiers are not allowed")

    upper = body.upper()
    if not _START_RE.match(upper):
        raise UnsafeQuery("query must start with MATCH, OPTIONAL MATCH, WITH, UNWIND or RETURN")
    tokens = set(re.findall(r"[A-Z_]+", upper))
    bad = tokens & FORBIDDEN
    if bad:
        raise UnsafeQuery(f"forbidden keyword(s): {sorted(bad)}")
    if "RETURN" not in tokens:
        raise UnsafeQuery("query must contain RETURN")

    if "LIMIT" not in tokens:
        q = f"{q} LIMIT {default_limit}"
    return q
