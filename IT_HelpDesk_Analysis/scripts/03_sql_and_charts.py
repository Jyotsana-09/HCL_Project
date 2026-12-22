import json
import os
import sqlite3
import matplotlib.pyplot as plt
import pandas as pd

os.makedirs("reports/sql_outputs", exist_ok=True)
os.makedirs("reports/charts", exist_ok=True)

# 1. Load cleaned CSVs into SQLite Database
conn = sqlite3.connect("data/helpdesk.db")
cursor = conn.cursor()

# Execute schema.sql
with open("sql/schema.sql", "r") as f:
    schema_sql = f.read()
cursor.executescript(schema_sql)

# Load tables
df_agents = pd.read_csv("data/clean/dim_agents_clean.csv")
df_sla = pd.read_csv("data/clean/dim_sla_clean.csv")
df_tickets = pd.read_csv("data/clean/fact_tickets_clean.csv")

df_agents.to_sql("dim_agents", conn, if_exists="append", index=False)
df_sla.to_sql("dim_sla", conn, if_exists="append", index=False)
df_tickets.to_sql("fact_tickets", conn, if_exists="append", index=False)

# 2. Execute each query from queries.sql and save results to CSV
with open("sql/queries.sql", "r") as f:
    raw_queries = f.read().split(";")

q_num = 1
for q in raw_queries:
    q_clean = "\n".join(
        [line for line in q.strip().splitlines() if not line.strip().startswith("--")]
    ).strip()
    if q_clean.upper().startswith("SELECT") or q_clean.upper().startswith("WITH"):
        res_df = pd.read_sql_query(q_clean, conn)
        res_df.to_csv(f"reports/sql_outputs/query_{q_num}_result.csv", index=False)
        q_num += 1

conn.close()
print("SQL database built and 7 query results saved in reports/sql_outputs/")

# 3. Compute KPIs and save to reports/kpis.json
closed_df = df_tickets[df_tickets["status"] == "Closed"]
breached_count = int((closed_df["sla_status"] == "Breached").sum())
total_closed = int(len(closed_df))

kpis = {
    "total_tickets": int(len(df_tickets)),
    "closed_tickets": total_closed,
    "open_pending_tickets": int((df_tickets["status"] == "Open").sum()),
    "avg_net_resolution_hrs": round(float(closed_df["net_resolution_hrs"].mean()), 2),
    "sla_breach_percentage": round((breached_count / total_closed) * 100, 2),
    "reopened_ticket_rate_pct": round((df_tickets["is_reopened"] == "Yes").mean() * 100, 2),
}

with open("reports/kpis.json", "w") as f:
    json.dump(kpis, f, indent=4)

print("KPIs saved to reports/kpis.json:", kpis)

# 4. Generate 4 Clean, Presentation-Ready PNG Charts
plt.style.use("seaborn-v0_8-whitegrid")

# Chart 1: Monthly Ticket Volume Trend
df_tickets["month"] = pd.to_datetime(df_tickets["created_date"]).dt.to_period("M").astype(str)
monthly = df_tickets.groupby("month")["ticket_id"].count()
plt.figure(figsize=(8, 4.5))
monthly.plot(kind="line", marker="o", color="#1f77b4", linewidth=2.5)
plt.title("Monthly IT Help-Desk Ticket Volume Trend", fontsize=13, fontweight="bold")
plt.xlabel("Month")
plt.ylabel("Number of Tickets")
plt.tight_layout()
plt.savefig("reports/charts/1_monthly_trend.png", dpi=150)
plt.close()

# Chart 2: Tickets by Region & SLA Status
region_sla = pd.crosstab(closed_df["region"], closed_df["sla_status"])
region_sla.plot(kind="bar", stacked=True, color=["#d9534f", "#5cb85c"], figsize=(8, 4.5))
plt.title("SLA Compliance by Region (Closed Tickets)", fontsize=13, fontweight="bold")
plt.xlabel("Region")
plt.ylabel("Ticket Count")
plt.xticks(rotation=0)
plt.legend(title="SLA Status")
plt.tight_layout()
plt.savefig("reports/charts/2_by_region.png", dpi=150)
plt.close()

# Chart 3: Average Resolution Time by Category
cat_avg = closed_df.groupby("category")["net_resolution_hrs"].mean().sort_values()
plt.figure(figsize=(8, 4.5))
cat_avg.plot(kind="barh", color="#2b5c8f")
plt.title("Average Net Resolution Time (Hours) by Category", fontsize=13, fontweight="bold")
plt.xlabel("Avg Net Resolution Hours (Weekends Excluded)")
plt.ylabel("Category")
plt.tight_layout()
plt.savefig("reports/charts/3_by_category.png", dpi=150)
plt.close()

# Chart 4: Problem Area - Reopened vs Normal Tickets SLA Breach %
reopen_breach = (
    closed_df.groupby("is_reopened")["sla_status"]
    .apply(lambda x: (x == "Breached").mean() * 100)
)
plt.figure(figsize=(7, 4.5))
bars = plt.bar(reopen_breach.index, reopen_breach.values, color=["#4a90e2", "#e74c3c"], width=0.5)
plt.title("Problem Area: SLA Breach % (Normal vs Reopened Tickets)", fontsize=12, fontweight="bold")
plt.xlabel("Was Ticket Reopened?")
plt.ylabel("SLA Breach Percentage (%)")
for bar in bars:
    yval = bar.get_height()
    plt.text(bar.get_x() + bar.get_width() / 2, yval + 1, f"{yval:.1f}%", ha="center", fontweight="bold")
plt.ylim(0, max(reopen_breach.values) + 12)
plt.tight_layout()
plt.savefig("reports/charts/4_problem_reopened_impact.png", dpi=150)
plt.close()

print("All 4 PNG charts generated in reports/charts/ successfully!")