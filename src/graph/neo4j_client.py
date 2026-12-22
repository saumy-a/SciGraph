"""
Shared Neo4j helpers. Every other script imports from here, so connection
details live in ONE place (.env).

.env needs:
    # Local Docker:
    NEO4J_URI=bolt://localhost:7687
    # AuraDB (copy the exact URI from the Aura console):
    # NEO4J_URI=neo4j+s://xxxxxxxx.databases.neo4j.io
    NEO4J_USER=neo4j               # or NEO4J_USERNAME (Aura credentials file)
    NEO4J_PASSWORD=your_password
    NEO4J_DATABASE=neo4j           # only change if your instance uses another name
"""
import os

import certifi
from dotenv import load_dotenv

os.environ.setdefault("SSL_CERT_FILE", certifi.where())
load_dotenv()

from neo4j import GraphDatabase, Query, TrustCustomCAs


def _env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip().strip("\"'")


DB = _env("NEO4J_DATABASE", "neo4j") or "neo4j"
_driver = None


def _get_auth() -> tuple[str, str, str]:
    uri = _env("NEO4J_URI")
    user = _env("NEO4J_USER") or _env("NEO4J_USERNAME") or "neo4j"
    pw = _env("NEO4J_PASSWORD")
    return uri, user, pw


def get_driver():
    global _driver
    if _driver is None:
        uri, user, pw = _get_auth()
        if not uri or not pw:
            raise RuntimeError("Set NEO4J_URI and NEO4J_PASSWORD in .env")
        if "+s://" in uri:
            # Use certifi's CA bundle explicitly on macOS Homebrew Python
            _driver = GraphDatabase.driver(
                uri.replace("+s://", "://", 1),
                auth=(user, pw),
                encrypted=True,
                trusted_certificates=TrustCustomCAs(certifi.where()),
            )
        else:
            _driver = GraphDatabase.driver(uri, auth=(user, pw))
        _driver.verify_connectivity()
    return _driver


def read(cypher: str, params: dict | None = None, timeout: float = 15) -> list[dict]:
    """Run a READ-ONLY query. The database itself rejects writes in this mode,
    which is a second safety layer behind cypher_guard.py."""
    def work(tx):
        return [record.data() for record in tx.run(cypher, params or {})]

    with get_driver().session(database=DB) as session:
        return session.execute_read(work)


def write(cypher: str, params: dict | None = None) -> None:
    def work(tx):
        tx.run(cypher, params or {}).consume()

    with get_driver().session(database=DB) as session:
        session.execute_write(work)


def close() -> None:
    global _driver
    if _driver is not None:
        _driver.close()
        _driver = None


if __name__ == "__main__":
    uri, user, pw = _get_auth()
    print(f"URI      : {uri}")
    print(f"User     : {user}")
    print(f"Database : {DB}")
    print(f"Password : {'<set, len=' + str(len(pw)) + '>' if pw else '<NOT SET>'}")
    try:
        get_driver()
        print("Result   : OK", read("RETURN 1 AS ok"))
    except Exception as e:
        print(f"Result   : FAILED ({type(e).__name__}): {e}")
    finally:
        close()
