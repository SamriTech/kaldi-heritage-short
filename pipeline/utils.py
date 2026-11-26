"""Shared utilities: input-hash cache, retry helper, run logger."""

import hashlib
import json
import time
import functools
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
OUTPUTS = ROOT / "outputs"
CACHE_PATH = OUTPUTS / ".cache.json"
RUNS_PATH = ROOT / "runs.jsonl"


# ── SHA-256 input-hash cache ────────────────────────────────────────────────

def _load_cache() -> dict[str, str]:
    if CACHE_PATH.exists():
        with open(CACHE_PATH, encoding="utf-8") as f:
            return json.load(f)
    return {}


def _save_cache(cache: dict[str, str]) -> None:
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=2)


def input_hash(*parts: Any) -> str:
    """Compute a stable SHA-256 hex digest from arbitrary inputs."""
    h = hashlib.sha256()
    for part in parts:
        h.update(json.dumps(part, sort_keys=True, ensure_ascii=False).encode())
    return h.hexdigest()


def is_cached(cache_key: str, current_hash: str) -> bool:
    """Return True if the cache already holds this exact hash for the key."""
    return _load_cache().get(cache_key) == current_hash


def mark_cached(cache_key: str, current_hash: str) -> None:
    """Write the hash into the cache file."""
    cache = _load_cache()
    cache[cache_key] = current_hash
    _save_cache(cache)


def check_cache(cache_key: str, current_hash: str, output_path: Path) -> bool:
    """Return True if output exists AND its inputs haven't changed."""
    if not output_path.exists():
        return False
    return is_cached(cache_key, current_hash)


# ── Exponential-backoff retry ───────────────────────────────────────────────

def retry(
    max_retries: int = 5,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    retryable: tuple[type[Exception], ...] = (Exception,),
):
    """Decorator: retry with jittered exponential backoff."""

    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            last_exc: BaseException | None = None
            for attempt in range(max_retries + 1):
                try:
                    return fn(*args, **kwargs)
                except retryable as exc:
                    last_exc = exc
                    if attempt == max_retries:
                        raise
                    delay = min(base_delay * (2 ** attempt), max_delay)
                    jitter = random.uniform(0, delay * 0.5)
                    print(f"  ⟳ Retry {attempt + 1}/{max_retries} "
                          f"after {delay + jitter:.1f}s — {exc}")
                    time.sleep(delay + jitter)
            assert last_exc is not None  # unreachable: loop always raises on last attempt
            raise last_exc

        return wrapper

    return decorator


# ── Run logger ──────────────────────────────────────────────────────────────

def log_run(
    stage: str,
    shot_id: str = "",
    model: str = "",
    params: dict | None = None,
    seed: int | None = None,
    latency_sec: float = 0.0,
    estimated_cost_usd: float = 0.0,
    status: str = "ok",
    **extra,
) -> None:
    """Append one JSON-lines record to runs.jsonl."""
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "stage": stage,
        "shot_id": shot_id,
        "model": model,
        "params": params or {},
        "seed": seed,
        "latency_sec": round(latency_sec, 3),
        "estimated_cost_usd": round(estimated_cost_usd, 6),
        "status": status,
    }
    record.update(extra)
    RUNS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(RUNS_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
