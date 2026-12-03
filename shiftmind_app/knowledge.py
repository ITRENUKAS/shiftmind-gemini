import os
import re
from pathlib import Path
from google.cloud.firestore_v1.base_vector_query import DistanceMeasure
from google.cloud.firestore_v1.vector import Vector
from .metrics import logged
from .sop_builder import get_all_learned_sops, embed_text

DATA_DIR = Path(__file__).parent / "data"
PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "shiftmind-gemini")

_db = None
try:
    from google.cloud import firestore
    _db = firestore.Client(project=PROJECT_ID)
except Exception:
    _db = None


def _firestore_vector_search(topic: str) -> list[dict]:
    if not _db:
        return []
    q_vec = embed_text(topic)
    if not q_vec:
        return []
    try:
        docs = _db.collection("sops").find_nearest(
            vector_field="embedding",
            query_vector=Vector(q_vec),
            distance_measure=DistanceMeasure.COSINE,
            limit=3,
        ).stream()
        results = []
        for d in docs:
            item = d.to_dict()
            results.append({
                "sop_id": item.get("sop_id", "SOP-V000"),
                "source": "firestore-vector-search",
                "status": item.get("status", "DRAFT"),
                "content": f"{item.get('sop_id')} ({item.get('status')}): {item.get('topic')} — Fix: {item.get('fix_steps')}",
            })
        return results
    except Exception:
        return []


def _parse_sop_chunks() -> list[dict]:
    chunks = []
    pump_file = DATA_DIR / "pump_sop.txt"
    if pump_file.exists():
        text = pump_file.read_text(encoding="utf-8")
        for block in re.split(r"(?=\bSOP-\d+)", text):
            clean = block.strip()
            if not clean:
                continue
            id_match = re.search(r"\b(SOP-\d+)", clean)
            sop_id = id_match.group(1) if id_match else "SOP-000"
            chunks.append({
                "sop_id": sop_id,
                "source": "pump_sop.txt",
                "status": "APPROVED",
                "content": clean,
            })

    for item in get_all_learned_sops():
        chunks.append({
            "sop_id": item["sop_id"],
            "source": "voice-captured (Firestore)",
            "status": item["status"],
            "content": f"{item['sop_id']} ({item['status']}): {item['topic']} — Fix: {item['fix_steps']}",
        })
    return chunks


@logged
def search_manual(topic: str) -> dict:
    """Searches official manuals and Firestore Vector Search embeddings, separating APPROVED vs DRAFT SOPs."""
    vector_hits = _firestore_vector_search(topic)
    query_tokens = {w for w in re.findall(r"[a-z0-9-]+", topic.lower()) if len(w) > 2}
    chunks = _parse_sop_chunks()
    scored = []
    for chunk in chunks:
        haystack = chunk["content"].lower()
        score = sum(1 for tok in query_tokens if tok in haystack)
        if score > 0:
            scored.append((score, chunk))

    scored.sort(key=lambda item: item[0], reverse=True)
    keyword_hits = [item[1] for item in scored[:3]] if scored else chunks[:2]

    seen = set()
    merged = []
    for c in vector_hits + keyword_hits:
        if c["sop_id"] not in seen:
            seen.add(c["sop_id"])
            merged.append(c)

    approved = [c for c in merged if c["status"] == "APPROVED"]
    drafts = [c for c in merged if c["status"] == "DRAFT"]
    return {
        "status": "success",
        "retrieval_mode": "firestore_vector + grounded_chunk",
        "query": topic,
        "approved_sops": approved,
        "draft_sops": drafts,
    }