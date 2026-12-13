import pandas as pd
import streamlit as st

import api_client

ISSUE_TYPES = ["electrical", "plumbing", "hvac", "cleaning", "it_network",
               "security", "structural", "furniture", "pest_control", "other"]
PRIORITIES = ["low", "medium", "high", "critical"]
STATUSES = ["open", "in_progress", "resolved", "closed"]

st.set_page_config(page_title="Incident Dashboard", page_icon="📋", layout="wide")
st.title("📋 Incident Dashboard")

# ---- filters ----
with st.sidebar:
    st.subheader("Search & filter")
    q = st.text_input("Search (text, location, INC-0001)")
    status = st.selectbox("Status", [""] + STATUSES, format_func=lambda x: x or "All")
    priority = st.selectbox("Priority", [""] + PRIORITIES, format_func=lambda x: x or "All")
    issue_type = st.selectbox("Issue type", [""] + ISSUE_TYPES, format_func=lambda x: x or "All")
    if st.button("Refresh"):
        st.rerun()

try:
    incidents = api_client.list_incidents(q=q, status=status, priority=priority, issue_type=issue_type)
    summary = api_client.stats()
except Exception as exc:
    st.error(f"Could not reach the backend: {exc}")
    st.stop()

# ---- summary ----
by_status, by_priority = summary["by_status"], summary["by_priority"]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total", summary["total"])
c2.metric("Open", by_status.get("open", 0))
c3.metric("In progress", by_status.get("in_progress", 0))
c4.metric("Critical", by_priority.get("critical", 0))

if summary["total"]:
    left, right = st.columns(2)
    left.caption("By status")
    left.bar_chart(pd.Series(by_status))
    right.caption("By priority")
    right.bar_chart(pd.Series(by_priority))

# ---- table ----
st.subheader(f"Incidents ({len(incidents)})")
if incidents:
    df = pd.DataFrame(incidents)[
        ["ticket_id", "issue_type", "location", "priority", "status", "assigned_team", "description", "created_at"]
    ]
    st.dataframe(df, width="stretch", hide_index=True)

    # ---- update ----
    st.subheader("Update an incident")
    by_ticket = {i["ticket_id"]: i for i in incidents}
    ticket = st.selectbox("Incident", list(by_ticket))
    current = by_ticket[ticket]
    col1, col2 = st.columns(2)
    new_status = col1.selectbox("Status ", STATUSES, index=STATUSES.index(current["status"]), key=f"s_{ticket}")
    new_priority = col2.selectbox("Priority ", PRIORITIES, index=PRIORITIES.index(current["priority"]), key=f"p_{ticket}")
    if st.button("Save changes"):
        try:
            api_client.update_incident(current["id"], status=new_status, priority=new_priority)
            st.success(f"{ticket} updated.")
            st.rerun()
        except Exception as exc:
            st.error(str(exc))
else:
    st.info("No incidents found. Report one from the chatbot page.")
