import re
from pathlib import Path
from .metrics import logged
from .sop_builder import get_all_learned_sops

DATA_DIR = Path(__file__).parent / "data"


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
    """Searches plant SOP manuals and voice-learned SOPs, separating APPROVED procedures from unapproved DRAFT tips."""
    query_tokens = {w for w in re.findall(r"[a-z0-9-]+", topic.lower()) if len(w) > 2}
    chunks = _parse_sop_chunks()
    scored = []
    for chunk in chunks:
        haystack = chunk["content"].lower()
        score = sum(1 for tok in query_tokens if tok in haystack)
        if score > 0:
            scored.append((score, chunk))

    scored.sort(key=lambda item: item[0], reverse=True)
    top_chunks = [item[1] for item in scored[:3]] if scored else chunks[:2]

    approved = [c for c in top_chunks if c["status"] == "APPROVED"]
    drafts = [c for c in top_chunks if c["status"] == "DRAFT"]
    return {
        "status": "success",
        "query": topic,
        "approved_sops": approved,
        "draft_sops": drafts,
    }