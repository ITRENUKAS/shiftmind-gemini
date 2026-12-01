import json
import time
from datetime import datetime
from functools import wraps
from pathlib import Path

METRICS_FILE = Path(__file__).parent / "data" / "metrics.json"


def _append(entry):
    rows = []
    if METRICS_FILE.exists():
        rows = json.loads(METRICS_FILE.read_text(encoding="utf-8"))
    rows.append(entry)
    METRICS_FILE.write_text(json.dumps(rows, indent=2), encoding="utf-8")


def logged(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        status = "ok"
        try:
            result = func(*args, **kwargs)
            if isinstance(result, dict) and result.get("status") == "error":
                status = "error"
            return result
        except Exception:
            status = "error"
            raise
        finally:
            _append({
                "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "tool": func.__name__,
                "ms": round((time.perf_counter() - start) * 1000, 1),
                "status": status,
            })
    return wrapper