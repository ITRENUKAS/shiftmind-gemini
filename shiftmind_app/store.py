import json
import os
from datetime import datetime
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
STORE_FILE = DATA_DIR / "store.json"
PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "shiftmind-gemini")

_db = None
try:
    from google.cloud import firestore
    _db = firestore.Client(project=PROJECT_ID)
except Exception:
    _db = None


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def _load_local() -> dict:
    if STORE_FILE.exists():
        return json.loads(STORE_FILE.read_text(encoding="utf-8"))
    return {"notes": [], "work_orders": []}


def _save_local(data: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    STORE_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def add_note(text: str) -> int:
    entry = {"time": _now(), "note": text}
    if _db:
        try:
            _db.collection("handover_notes").add(entry)
            return len(get_notes())
        except Exception:
            pass
    data = _load_local()
    data["notes"].append(entry)
    _save_local(data)
    return len(data["notes"])


def get_notes() -> list[dict]:
    if _db:
        try:
            docs = _db.collection("handover_notes").order_by("time").stream()
            return [d.to_dict() for d in docs]
        except Exception:
            pass
    return _load_local()["notes"]


def add_work_order(draft: dict) -> str:
    existing = get_work_orders()
    work_order_id = f"WO-{1001 + len(existing)}"
    record = {"id": work_order_id, "time": _now(), "status": "OPEN", **draft}
    if _db:
        try:
            _db.collection("work_orders").document(work_order_id).set(record)
            return work_order_id
        except Exception:
            pass
    data = _load_local()
    data["work_orders"].append(record)
    _save_local(data)
    return work_order_id


def get_work_orders() -> list[dict]:
    if _db:
        try:
            docs = _db.collection("work_orders").order_by("time").stream()
            return [d.to_dict() for d in docs]
        except Exception:
            pass
    return _load_local()["work_orders"]