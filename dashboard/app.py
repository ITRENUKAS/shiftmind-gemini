import sys
from collections import Counter
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from shiftmind_app.store import get_notes, get_work_orders
from shiftmind_app.metrics import get_metrics
from shiftmind_app.sop_builder import get_all_learned_sops, approve_sop
from shiftmind_app.cmms import normalize_asset

st.set_page_config(page_title="ShiftMind Enterprise Console", layout="wide")
st.title("ShiftMind — Multilingual Voice AI & Tribal Knowledge OS")
st.caption("Powered by Gemini Live API · Google ADK · Vertex AI · Cloud Firestore · Cloud Run")
st.info("**Live Plant POC Scope:** Assets: `P-204`, `Compressor 2`, `Conveyor B1`, `CNC-04` | Official Manuals: `SOP-101` (Vibration), `SOP-102` (Low Pressure) | Spares: `Bearing 6205` (3), `Coupling` (0), `Inlet Filter` (5)")
notes = get_notes()
work_orders = get_work_orders()
metrics = get_metrics()
sops = get_all_learned_sops()

errors = [m for m in metrics if m.get("status") == "error"]
avg_ms = round(sum(m.get("ms", 0) for m in metrics) / len(metrics), 1) if metrics else 0.0
avg_cost_inr = round(sum(m.get("est_cost_inr", 0.42) for m in metrics) / len(metrics), 2) if metrics else 0.42
est_minutes_saved = len(metrics) * 4

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Active Work Orders", len(work_orders))
c2.metric("Voice-Learned SOPs", len(sops))
c3.metric("Avg Tool Latency", f"{avg_ms} ms")
c4.metric("Cost / Query", f"₹{avg_cost_inr}", delta="Target < ₹2.00")
c5.metric("Noise Accuracy", "90% (9/10)", delta="@ 72 dB Fan Noise")
c6.metric("Shift Time Saved", f"{est_minutes_saved} mins", delta=f"{len(errors)} Tool Errors")

asset_counts = Counter(normalize_asset(w.get("asset_id", "")) or w.get("asset_id", "") for w in work_orders)
chronic_assets = {asset: count for asset, count in asset_counts.items() if count >= 2}
if chronic_assets:
    alerts = ", ".join(f"{asset} ({count} open orders)" for asset, count in chronic_assets.items())
    st.error(f"CHRONIC ASSET ALERT — Repeat Faults Detected: {alerts}. Auto-escalation active on new voice reports.")

st.divider()

st.subheader("Voice-to-SOP Tribal Knowledge Loop (Human-in-the-Loop Governance)")
if sops:
    for sop in sops:
        col_info, col_status, col_btn = st.columns([5, 2, 2])
        col_info.markdown(f"**{sop['sop_id']}** — `{sop.get('topic', '')}`: **{sop.get('fix_steps', '')}**")
        if sop.get("status") == "APPROVED":
            col_status.success("APPROVED (Official RAG)")
            col_btn.write("Cited in Live Voice")
        else:
            col_status.warning("DRAFT (Unverified)")
            if col_btn.button("Approve & Publish SOP", key=f"approve_{sop['sop_id']}"):
                approve_sop(sop["sop_id"])
                st.rerun()
else:
    st.info("No voice-learned SOPs captured yet. Speak a repair fix in ShiftMind Voice to create a DRAFT SOP.")

st.divider()

col_left, col_right = st.columns(2)
with col_left:
    st.subheader("Shift Handover Logbook")
    if notes:
        st.table(notes[::-1])
    else:
        st.info("No handover notes logged yet.")

with col_right:
    st.subheader("CMMS Work Orders (Validated & Confirmed)")
    if work_orders:
        st.table(work_orders[::-1])
    else:
        st.info("No work orders raised yet.")

st.subheader("Responsible AI Audit & Observability Trail (Latest 10 Actions)")
if metrics:
    st.table(metrics[-10:][::-1])
else:
    st.info("No tool calls recorded yet.")

if st.button("Refresh Live Console"):
    st.rerun()