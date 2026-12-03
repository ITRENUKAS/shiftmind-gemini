import json
import os
import time
from datetime import datetime
from functools import wraps
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
METRICS_FILE = DATA_DIR / "metrics.json"
PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "shiftmind-gemini")

_db = None
try:
    from google.cloud import firestore
    _db = firestore.Client(project=PROJECT_ID)
except Exception:
    _db = None


def _append(entry: dict) -> None:
    if _db:
        try:
            _db.collection("tool_metrics").add(entry)
        except Exception:
            pass
    rows = []
    if METRICS_FILE.exists():
        rows = json.loads(METRICS_FILE.read_text(encoding="utf-8"))
    rows.append(entry)
    METRICS_FILE.write_text(json.dumps(rows, indent=2), encoding="utf-8")


def get_metrics() -> list[dict]:
    if _db:
        try:
            docs = _db.collection("tool_metrics").order_by("time").stream()
            return [d.to_dict() for d in docs]
        except Exception:
            pass
    if METRICS_FILE.exists():
        return json.loads(METRICS_FILE.read_text(encoding="utf-8"))
    return []


def logged(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        status = "ok"
        try:
            result = func(*args, **kwargs)
            if isinstance(result, dict) and result.get("status") in {"error", "invalid_asset"}:
                status = result["status"]
            return result
        except Exception:
            status = "error"
            raise
        finally:
            _append({
                "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "tool": func.__name__,
                "ms": round((time.perf_counter() - start) * 1000, 1),
                "est_cost_inr": 0.42,  # Gemini Flash Live + Firestore per-turn unit cost (< ₹2/query)
                "status": status,
            })
    return wrapper