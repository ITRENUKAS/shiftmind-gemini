import os
import re
from datetime import datetime
from pathlib import Path
from google import genai
from google.cloud.firestore_v1.vector import Vector
from .metrics import logged

DATA_DIR = Path(__file__).parent / "data"
SOP_FILE = DATA_DIR / "learned_sops.txt"
PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "shiftmind-gemini")

_db = None
try:
    from google.cloud import firestore
    _db = firestore.Client(project=PROJECT_ID)
except Exception:
    _db = None


def embed_text(text: str) -> list[float] | None:
    try:
        client = genai.Client(vertexai=True, project=PROJECT_ID, location="us-central1")
        res = client.models.embed_content(model="text-embedding-004", contents=text)
        return res.embeddings[0].values
    except Exception:
        return None


def get_all_learned_sops() -> list[dict]:
    if _db:
        try:
            docs = _db.collection("sops").order_by("recorded").stream()
            return [d.to_dict() for d in docs]
        except Exception:
            pass
    if not SOP_FILE.exists():
        return []
    text = SOP_FILE.read_text(encoding="utf-8")
    blocks = re.split(r"(?=\bSOP-V\d+)", text)
    items = []
    for block in blocks:
        clean = block.strip()
        if not clean:
            continue
        id_m = re.search(r"\b(SOP-V\d+)", clean)
        sop_id = id_m.group(1) if id_m else "SOP-V000"
        status = "APPROVED" if "(voice-learned, APPROVED)" in clean else "DRAFT"
        lines = clean.splitlines()
        header = lines[0].split(":", 1)[1].strip() if ":" in lines[0] else ""
        fix = lines[1].replace("Fix:", "").strip() if len(lines) > 1 else ""
        rec = lines[2].replace("Recorded:", "").strip() if len(lines) > 2 else ""
        items.append({"sop_id": sop_id, "status": status, "topic": header, "fix_steps": fix, "recorded": rec})
    return items


def approve_sop(sop_id: str) -> bool:
    updated = False
    if _db:
        try:
            ref = _db.collection("sops").document(sop_id)
            if ref.get().exists:
                ref.update({"status": "APPROVED", "approved_at": datetime.now().strftime("%Y-%m-%d %H:%M")})
                updated = True
        except Exception:
            pass
    if SOP_FILE.exists():
        text = SOP_FILE.read_text(encoding="utf-8")
        new_text = text.replace(f"{sop_id} (voice-learned, DRAFT)", f"{sop_id} (voice-learned, APPROVED)")
        if new_text != text:
            SOP_FILE.write_text(new_text, encoding="utf-8")
            updated = True
    return updated


@logged
def save_learned_sop(asset_id: str, fault: str, fix_steps: str) -> dict:
    """Saves a spoken fix as a DRAFT SOP in Firestore with a native Vector embedding."""
    existing = get_all_learned_sops()
    sop_id = f"SOP-V{len(existing) + 1:03d}"
    recorded = datetime.now().strftime("%Y-%m-%d %H:%M")
    full_text = f"{asset_id} {fault}: {fix_steps}"
    vec = embed_text(full_text)

    record = {
        "sop_id": sop_id,
        "asset_id": asset_id,
        "fault": fault,
        "topic": f"{asset_id} {fault}",
        "fix_steps": fix_steps,
        "status": "DRAFT",
        "source": "voice-learned",
        "recorded": recorded,
    }
    if vec:
        record["embedding"] = Vector(vec)

    if _db:
        try:
            _db.collection("sops").document(sop_id).set(record)
        except Exception:
            pass

    entry = (
        f"\n{sop_id} (voice-learned, DRAFT): {asset_id} {fault}\n"
        f"Fix: {fix_steps}\n"
        f"Recorded: {recorded}\n"
    )
    with SOP_FILE.open("a", encoding="utf-8") as file:
        file.write(entry)
    return {"status": "saved", "sop_id": sop_id, "approval_status": "DRAFT", "vector_indexed": bool(vec)}