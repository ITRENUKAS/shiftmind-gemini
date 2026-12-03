from google.adk.tools import ToolContext
from .store import add_work_order, get_work_orders
from .metrics import logged

VALID_ASSETS = {
    "p-204": "P-204",
    "pump p-204": "P-204",
    "pump p204": "P-204",
    "p204": "P-204",
    "compressor 2": "Compressor 2",
    "compressor2": "Compressor 2",
    "conveyor b1": "Conveyor B1",
    "conveyorb1": "Conveyor B1",
    "cnc-04": "CNC-04",
    "cnc 04": "CNC-04",
    "cnc04": "CNC-04",
}

SPARES = {
    "bearing 6205": {"stock": 3, "location": "Store A, Rack 2", "assets": ["P-204", "Conveyor B1"]},
    "coupling": {"stock": 0, "location": "Store B", "assets": ["P-204", "Compressor 2"]},
    "inlet filter": {"stock": 5, "location": "Store A, Rack 1", "assets": ["Compressor 2"]},
}


def normalize_asset(raw_asset: str) -> str | None:
    cleaned = raw_asset.lower().strip()
    return VALID_ASSETS.get(cleaned)


@logged
def check_spares(part_name: str) -> dict:
    """Checks the spare parts store for a part such as bearing, coupling, or inlet filter."""
    query = part_name.lower().strip()
    for name, info in SPARES.items():
        part_tokens = [tok for tok in name.split() if len(tok) > 2]
        if query in name or name in query or any(tok in query for tok in part_tokens):
            return {
                "status": "found",
                "part": name,
                "stock": info["stock"],
                "location": info["location"],
                "compatible_assets": info["assets"],
            }
    return {"status": "not_found", "part": part_name}


@logged
def list_stock() -> dict:
    """Lists every spare part with its stock and location, and shows which parts are out of stock."""
    items = [{"part": name, "stock": info["stock"], "location": info["location"]} for name, info in SPARES.items()]
    out_of_stock = [item["part"] for item in items if item["stock"] == 0]
    return {"items": items, "out_of_stock": out_of_stock}


@logged
def prepare_work_order(asset_id: str, issue: str, priority: str, tool_context: ToolContext) -> dict:
    """Validates asset_id, checks for repeat faults, and prepares a spoken work order read-back."""
    canonical_asset = normalize_asset(asset_id)
    if not canonical_asset:
        return {
            "status": "invalid_asset",
            "message": f"Unknown asset '{asset_id}'. Valid plant assets are: P-204, Compressor 2, Conveyor B1, CNC-04.",
        }

    clean_priority = priority.lower().strip()
    if clean_priority not in {"low", "medium", "high", "critical"}:
        clean_priority = "medium"

    prior_orders = [
        w for w in get_work_orders()
        if normalize_asset(w.get("asset_id", "")) == canonical_asset
        and any(word in w.get("issue", "").lower() for word in issue.lower().split() if len(word) > 3)
    ]
    repeat_warning = ""
    if len(prior_orders) >= 2:
        clean_priority = "critical"
        repeat_warning = (
            f" Warning: {canonical_asset} already has {len(prior_orders)} prior orders for this issue, "
            f"so I escalated priority to CRITICAL."
        )

    draft = {
        "asset_id": canonical_asset,
        "issue": issue.strip(),
        "priority": clean_priority,
        "repeat_count": len(prior_orders) + 1,
    }
    tool_context.state["pending_work_order"] = draft
    readback = f"Work order for {canonical_asset}: {draft['issue']}, priority {clean_priority}.{repeat_warning}"
    return {"status": "awaiting_confirmation", "readback": readback, "repeat_count": draft["repeat_count"]}


@logged
def confirm_work_order(tool_context: ToolContext) -> dict:
    """Creates the work order from the saved draft. Only call after the operator says yes."""
    draft = tool_context.state.get("pending_work_order")
    if not draft:
        return {"status": "error", "message": "No work order draft to confirm."}
    work_order_id = add_work_order(draft)
    tool_context.state["pending_work_order"] = None
    return {"status": "created", "work_order_id": work_order_id, "asset_id": draft["asset_id"]}


@logged
def cancel_work_order(tool_context: ToolContext) -> dict:
    """Cancels and clears any pending work order draft when the operator says no."""
    tool_context.state["pending_work_order"] = None
    return {"status": "cancelled", "message": "Pending work order draft discarded."}