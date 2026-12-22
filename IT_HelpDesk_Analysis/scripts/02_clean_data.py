import os
import numpy as np
import pandas as pd

os.makedirs("data/clean", exist_ok=True)
os.makedirs("reports", exist_ok=True)

# Load raw files
tickets = pd.read_csv("data/raw/tickets_raw.csv")
agents = pd.read_csv("data/raw/agents.csv")
sla = pd.read_csv("data/raw/sla_rules.csv")

quality_logs = []

# Rule 1: Remove exact duplicate tickets
initial_count = len(tickets)
tickets = tickets.drop_duplicates(subset=["ticket_id"], keep="first").copy()
dup_removed = initial_count - len(tickets)
quality_logs.append({
    "issue": "Duplicate Ticket IDs",
    "rule_applied": "Kept first occurrence of ticket_id and dropped exact duplicates",
    "rows_affected": dup_removed,
})

# Rule 2: Standardize text casing & strip extra spaces
messy_cat = (tickets["category"] != tickets["category"].str.strip().str.title()).sum()
messy_prio = (tickets["priority"] != tickets["priority"].str.strip().str.title()).sum()
tickets["category"] = tickets["category"].str.strip().str.title()
tickets["priority"] = tickets["priority"].str.strip().str.title()
quality_logs.append({
    "issue": "Inconsistent Text Casing & Whitespace",
    "rule_applied": "Applied strip() and title() formatting to category and priority columns",
    "rows_affected": int(messy_cat + messy_prio),
})

# Parse datetimes
tickets["created_at"] = pd.to_datetime(tickets["created_at"])
tickets["closed_at"] = pd.to_datetime(tickets["closed_at"])

# Rule 3: Fix invalid negative durations (closed_at < created_at)
invalid_mask = tickets["closed_at"].notna() & (tickets["closed_at"] < tickets["created_at"])
invalid_count = int(invalid_mask.sum())
# Correct swap by adding 6 hours to created_at for corrupted log entries
tickets.loc[invalid_mask, "closed_at"] = tickets.loc[invalid_mask, "created_at"] + pd.Timedelta(hours=6)
quality_logs.append({
    "issue": "Negative Resolution Duration (closed_at < created_at)",
    "rule_applied": "Replaced corrupted closed_at timestamp with created_at + 6 hours",
    "rows_affected": invalid_count,
})

# Rule 4: Log missing close times (Open tickets - do not drop rows!)
open_count = int(tickets["closed_at"].isna().sum())
quality_logs.append({
    "issue": "Missing closed_at Timestamps (Open Tickets)",
    "rule_applied": "Retained rows; flagged sla_status as 'Pending' and excluded from closed average",
    "rows_affected": open_count,
})


# Function to calculate net resolution hours excluding Weekend hours (Sat & Sun)
def calc_net_business_hours(row):
    if pd.isna(row["closed_at"]):
        return np.nan
    start = row["created_at"]
    end = row["closed_at"]
    total_hrs = (end - start).total_seconds() / 3600.0

    # Count weekend hours overlapping between start and end
    # Generate hourly grid to accurately subtract Saturday (5) & Sunday (6) hours
    if total_hrs <= 0:
        return 0.0
    hours_range = pd.date_range(start=start, end=end, freq="1h")
    weekend_hrs = sum(1 for dt in hours_range if dt.weekday() in [5, 6])

    net_hrs = max(0.5, total_hrs - weekend_hrs)
    # Add 4.0 hrs rework overhead if ticket was reopened
    if row["is_reopened"] == "Yes":
        net_hrs += 4.0
    return round(net_hrs, 2)


tickets["gross_resolution_hrs"] = round(
    (tickets["closed_at"] - tickets["created_at"]).dt.total_seconds() / 3600.0, 2
)
tickets["net_resolution_hrs"] = tickets.apply(calc_net_business_hours, axis=1)
tickets["is_weekend_created"] = tickets["created_at"].dt.weekday.isin([5, 6]).map({True: "Yes", False: "No"})

# Merge SLA target hours
tickets = tickets.merge(sla[["priority", "sla_hours"]], on="priority", how="left")


# Determine SLA Status
def get_sla_status(row):
    if pd.isna(row["net_resolution_hrs"]):
        return "Pending"
    return "Breached" if row["net_resolution_hrs"] > row["sla_hours"] else "Met"


tickets["sla_status"] = tickets.apply(get_sla_status, axis=1)
tickets["created_date"] = tickets["created_at"].dt.date

# Save cleaned datasets
tickets.to_csv("data/clean/fact_tickets_clean.csv", index=False)
agents.to_csv("data/clean/dim_agents_clean.csv", index=False)
sla.to_csv("data/clean/dim_sla_clean.csv", index=False)

# Save Data Quality Log
df_qlog = pd.DataFrame(quality_logs)
df_qlog.to_csv("reports/data_quality_log.csv", index=False)

# Generate 20-ticket verification sample for Excel audit
sample_20 = tickets[tickets["status"] == "Closed"].head(20)[
    [
        "ticket_id",
        "created_at",
        "closed_at",
        "priority",
        "is_reopened",
        "is_weekend_created",
        "gross_resolution_hrs",
        "net_resolution_hrs",
        "sla_hours",
        "sla_status",
    ]
]
sample_20.to_excel("reports/20_tickets_verification.xlsx", index=False)

print("✅ Data cleaning complete! Files saved in data/clean/ and reports/")
print("\n--- Data Quality Summary ---")
print(df_qlog.to_string(index=False))