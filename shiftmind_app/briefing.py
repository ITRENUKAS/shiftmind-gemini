from .store import get_notes, get_work_orders
from .cmms import SPARES
from .metrics import logged


@logged
def get_shift_briefing() -> dict:
    """Builds a short briefing for the incoming shift: latest notes, recent work orders and out of stock parts."""
    notes = [item["note"] for item in get_notes()[-3:]]
    orders = [f'{w["id"]} {w["asset_id"]} {w["issue"]} priority {w["priority"]}' for w in get_work_orders()[-3:]]
    out_of_stock = [name for name, info in SPARES.items() if info["stock"] == 0]
    return {"latest_notes": notes, "recent_work_orders": orders, "out_of_stock": out_of_stock}
