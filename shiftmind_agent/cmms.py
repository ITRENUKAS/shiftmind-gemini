from google.adk.tools import ToolContext
from .store import add_work_order
from .metrics import logged

SPARES = {
    "bearing 6205": {"stock": 3, "location": "Store A, Rack 2"},
    "coupling": {"stock": 0, "location": "Store B"},
    "inlet filter": {"stock": 5, "location": "Store A, Rack 1"},
}

@logged
def check_spares(part_name: str) -> dict:
    """Checks the spare parts store for a part such as bearing, coupling or inlet filter."""
    key = part_name.lower().strip()
    for name, info in SPARES.items():
        if key in name or name in key:
            return {"status": "found", "part": name, "stock": info["stock"], "location": info["location"]}
    return {"status": "not_found", "part": part_name}

@logged
def list_stock() -> dict:
    """Lists every spare part with its stock and location, and shows which parts are out of stock."""
    items = [{"part": name, "stock": info["stock"], "location": info["location"]} for name, info in SPARES.items()]
    out_of_stock = [item["part"] for item in items if item["stock"] == 0]
    return {"items": items, "out_of_stock": out_of_stock}

@logged
def prepare_work_order(asset_id: str, issue: str, priority: str, tool_context: ToolContext) -> dict:
    """Prepares a work order draft and returns a read-back. Does NOT create the work order."""
    draft = {"asset_id": asset_id, "issue": issue, "priority": priority}
    tool_context.state["pending_work_order"] = draft
    readback = f"Work order for {asset_id}: {issue}, priority {priority}."
    return {"status": "awaiting_confirmation", "readback": readback}

@logged
def confirm_work_order(tool_context: ToolContext) -> dict:
    """Creates the work order from the saved draft. Only call after the operator says yes."""
    draft = tool_context.state.get("pending_work_order")
    if not draft:
        return {"status": "error", "message": "No work order draft to confirm."}
    work_order_id = add_work_order(draft)
    tool_context.state["pending_work_order"] = None
    return {"status": "created", "work_order_id": work_order_id}