from datetime import datetime
from pathlib import Path
from .metrics import logged

SOP_FILE = Path(__file__).parent / "data" / "learned_sops.txt"


@logged
def save_learned_sop(asset_id: str, fault: str, fix_steps: str) -> dict:
    """Saves a technician's spoken fix as a new draft SOP so it can be reused for future questions."""
    count = 0
    if SOP_FILE.exists():
        count = SOP_FILE.read_text(encoding="utf-8").count("SOP-V")
    sop_id = f"SOP-V{count + 1:03d}"
    entry = (
        f"\n{sop_id} (voice-learned, DRAFT): {asset_id} {fault}\n"
        f"Fix: {fix_steps}\n"
        f"Recorded: {datetime.now():%Y-%m-%d %H:%M}\n"
    )
    with SOP_FILE.open("a", encoding="utf-8") as file:
        file.write(entry)
    return {"status": "saved", "sop_id": sop_id}