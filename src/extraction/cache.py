"""
On-disk cache for raw LLM responses.

The key is a hash of: provider + model + prompt version + system prompt + the
abstract. So the cache is reused only when EVERYTHING that affects the answer is
identical. Change the model, the prompt text or PROMPT_VERSION and you
automatically get fresh API calls; change nothing and a rerun costs nothing.

We cache the RAW reply (before cleaning), so you can improve the cleaning
logic later and re-process every paper without any new API calls.
"""
import hashlib
import json
import os
from pathlib import Path

CACHE_DIR = Path("data/cache/llm")


def make_key(provider: str, model: str, prompt_version: str, system: str, user: str) -> str:
    blob = "\x1f".join([provider, model, prompt_version, system, user])
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def get(key: str) -> str | None:
    """Return the cached raw reply, or None if missing or unreadable."""
    path = CACHE_DIR / f"{key}.json"
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))["raw"]
    except (json.JSONDecodeError, KeyError, OSError):
        return None  # corrupt entry: behave as a cache miss


def put(key: str, raw: str, meta: dict) -> None:
    """Save a reply. Writes to a temp file first so a crash never leaves a half-written entry."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = CACHE_DIR / f"{key}.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"raw": raw, **meta}, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)