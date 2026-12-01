import json
from datetime import datetime
from pathlib import Path

STORE_FILE = Path(__file__).parent / "data" / "store.json"


def _load():
    if STORE_FILE.exists():
        return json.loads(STORE_FILE.read_text(encoding="utf-8"))
    return {"notes": [], "work_orders": []}


def _save(data):
    STORE_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def add_note(text):
    data = _load()
    data["notes"].append({"time": _now(), "note": text})
    _save(data)
    return len(data["notes"])


def get_notes():
    return _load()["notes"]


def add_work_order(draft):
    data = _load()
    work_order_id = f"WO-{1001 + len(data['work_orders'])}"
    data["work_orders"].append({"id": work_order_id, "time": _now(), **draft})
    _save(data)
    return work_order_id


def get_work_orders():
    return _load()["work_orders"]