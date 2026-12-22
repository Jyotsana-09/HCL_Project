import pandas as pd
import streamlit as st

st.set_page_config(page_title="IT Help-Desk SLA Dashboard", layout="wide")

df = pd.read_csv("data/clean/fact_tickets_clean.csv")
agents = pd.read_csv("data/clean/dim_agents_clean.csv")
df = df.merge(agents[["agent_id", "agent_name", "team"]], on="agent_id", how="left")

st.title("IT Help-Desk Ticket & SLA Performance Dashboard")
st.caption("Data Source: Synthetic IT Help-Desk Dataset (1,500 Tickets | Weekends Excluded & Reopens Adjusted)")

st.sidebar.header("Filter Tickets")
sel_priority = st.sidebar.multiselect("Priority", options=df["priority"].unique(), default=df["priority"].unique())
sel_category = st.sidebar.multiselect("Category", options=df["category"].unique(), default=df["category"].unique())
sel_region = st.sidebar.multiselect("Region", options=df["region"].unique(), default=df["region"].unique())

filtered = df[
    (df["priority"].isin(sel_priority)) &
    (df["category"].isin(sel_category)) &
    (df["region"].isin(sel_region))
]

closed = filtered[filtered["status"] == "Closed"]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Tickets", f"{len(filtered):,}")
c2.metric("Avg Net Resolution (Hrs)", f"{closed['net_resolution_hrs'].mean():.2f}")
breach_pct = (closed["sla_status"] == "Breached").mean() * 100 if len(closed) > 0 else 0
c3.metric("SLA Breach %", f"{breach_pct:.1f}%")
reopen_closed = closed[closed["is_reopened"] == "Yes"]
reopen_breach = (reopen_closed["sla_status"] == "Breached").mean() * 100 if len(reopen_closed) > 0 else 0
c4.metric("Reopened Breach %", f"{reopen_breach:.1f}%")

st.divider()

col1, col2 = st.columns(2)
with col1:
    st.subheader("Tickets by Category & SLA Status")
    st.bar_chart(pd.crosstab(closed["category"], closed["sla_status"]))

with col2:
    st.subheader("Avg Net Resolution Hours by Priority")
    st.bar_chart(closed.groupby("priority")["net_resolution_hrs"].mean())

st.subheader("SLA Breach %: Normal vs Reopened Tickets")
st.bar_chart(closed.groupby("is_reopened")["sla_status"].apply(lambda x: (x == "Breached").mean() * 100))
