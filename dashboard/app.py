import json
from pathlib import Path

import streamlit as st

DATA_DIR = Path(__file__).resolve().parent.parent / "shiftmind_agent" / "data"


def load(name, default):
    file = DATA_DIR / name
    if file.exists():
        return json.loads(file.read_text(encoding="utf-8"))
    return default


data = load("store.json", {"notes": [], "work_orders": []})
metrics = load("metrics.json", [])

st.set_page_config(page_title="ShiftMind Dashboard", layout="wide")
st.title("ShiftMind Shift Dashboard")

errors = [m for m in metrics if m["status"] == "error"]
avg_ms = round(sum(m["ms"] for m in metrics) / len(metrics), 1) if metrics else 0

c1, c2, c3, c4 = st.columns(4)
c1.metric("Handover notes", len(data["notes"]))
c2.metric("Work orders", len(data["work_orders"]))
c3.metric("Tool calls", len(metrics))
c4.metric("Avg tool time (ms)", avg_ms)
st.caption("Tool errors: " + str(len(errors)))

st.subheader("Handover notes")
if data["notes"]:
    st.table(data["notes"])
else:
    st.info("No notes yet.")

st.subheader("Work orders")
if data["work_orders"]:
    st.table(data["work_orders"])
else:
    st.info("No work orders yet.")

st.subheader("Recent tool activity")
if metrics:
    st.table(metrics[-10:][::-1])
else:
    st.info("No tool calls yet.")

st.button("Refresh")