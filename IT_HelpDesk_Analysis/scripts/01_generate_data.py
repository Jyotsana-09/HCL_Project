import os
import random
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

# Fixed seed for reproducibility
np.random.seed(42)
random.seed(42)

os.makedirs("data/raw", exist_ok=True)

# 1. Generate SLA Rules Dimension
sla_data = [
    {"priority": "Critical", "sla_hours": 4, "escalation_level": "Tier 3"},
    {"priority": "High", "sla_hours": 8, "escalation_level": "Tier 2"},
    {"priority": "Medium", "sla_hours": 24, "escalation_level": "Tier 1"},
    {"priority": "Low", "sla_hours": 48, "escalation_level": "Tier 1"},
]
df_sla = pd.DataFrame(sla_data)
df_sla.to_csv("data/raw/sla_rules.csv", index=False)

# 2. Generate Agents Dimension
agents_data = [
    {
        "agent_id": "AG-101",
        "agent_name": "Aarav Sharma",
        "team": "Network & Infra",
        "shift": "Morning",
    },
    {
        "agent_id": "AG-102",
        "agent_name": "Priya Verma",
        "team": "Software Support",
        "shift": "Morning",
    },
    {
        "agent_id": "AG-103",
        "agent_name": "Rohan Nair",
        "team": "Hardware Desk",
        "shift": "Evening",
    },
    {
        "agent_id": "AG-104",
        "agent_name": "Sneha Iyer",
        "team": "Access & Security",
        "shift": "Morning",
    },
    {
        "agent_id": "AG-105",
        "agent_name": "Vikram Singh",
        "team": "Network & Infra",
        "shift": "Night",
    },
    {
        "agent_id": "AG-106",
        "agent_name": "Ananya Gupta",
        "team": "Software Support",
        "shift": "Evening",
    },
    {
        "agent_id": "AG-107",
        "agent_name": "Kabir Das",
        "team": "Hardware Desk",
        "shift": "Morning",
    },
    {
        "agent_id": "AG-108",
        "agent_name": "Meera Joshi",
        "team": "Access & Security",
        "shift": "Night",
    },
]
df_agents = pd.DataFrame(agents_data)
df_agents.to_csv("data/raw/agents.csv", index=False)

# 3. Generate 1,500 Raw Help-Desk Tickets
num_tickets = 1500
categories = ["Network", "Software", "Hardware", "Access & Security", "Database"]
priorities = ["Critical", "High", "Medium", "Low"]
priority_weights = [0.10, 0.25, 0.45, 0.20]
regions = ["North", "South", "East", "West"]

start_date = datetime(2026, 1, 1, 8, 0)
tickets = []

for i in range(1, num_tickets + 1):
    t_id = f"TKT-{10000 + i}"
    cat = random.choice(categories)
    prio = np.random.choice(priorities, p=priority_weights)
    agent = random.choice(agents_data)["agent_id"]
    region = random.choice(regions)

    # Random created timestamp across 6 months (including weekends)
    random_days = random.randint(0, 180)
    random_hours = random.randint(0, 23)
    random_mins = random.choice([0, 15, 30, 45])
    created_at = start_date + timedelta(
        days=random_days, hours=random_hours, minutes=random_mins
    )

    # Reopened flag (15% chance)
    is_reopened = np.random.choice(["Yes", "No"], p=[0.15, 0.85])

    # Realistic resolution duration based on priority + extra time if reopened
    base_hours = {"Critical": 3.5, "High": 7.5, "Medium": 20.0, "Low": 40.0}[
        prio
    ]
    noise = np.random.normal(0, base_hours * 0.45)
    reopen_delay = random.uniform(4, 14) if is_reopened == "Yes" else 0
    total_hours = max(0.5, base_hours + noise + reopen_delay)

    closed_at = created_at + timedelta(hours=round(total_hours, 2))
    status = "Closed"
    csat = random.choice([1, 2, 3, 4, 5]) if total_hours > 24 else random.choice([3, 4, 5, 5])

    tickets.append({
        "ticket_id": t_id,
        "created_at": created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "closed_at": closed_at.strftime("%Y-%m-%d %H:%M:%S"),
        "category": cat,
        "priority": prio,
        "agent_id": agent,
        "region": region,
        "is_reopened": is_reopened,
        "status": status,
        "csat_score": csat,
    })

df_tickets = pd.DataFrame(tickets)

# --- INJECT DATA QUALITY ISSUES ---
# 1. Missing closed_at (Open / In-Progress tickets - 60 rows)
null_indices = np.random.choice(df_tickets.index, size=60, replace=False)
df_tickets.loc[null_indices, "closed_at"] = np.nan
df_tickets.loc[null_indices, "status"] = "Open"
df_tickets.loc[null_indices, "csat_score"] = np.nan

# 2. Invalid timestamps (closed_at before created_at - 15 rows)
valid_idx = df_tickets.dropna(subset=["closed_at"]).index
inv_indices = np.random.choice(valid_idx, size=15, replace=False)
for idx in inv_indices:
    c_time = pd.to_datetime(df_tickets.loc[idx, "created_at"])
    df_tickets.loc[idx, "closed_at"] = (c_time - timedelta(hours=3)).strftime(
        "%Y-%m-%d %H:%M:%S"
    )

# 3. Inconsistent text formatting in category & priority (80 rows)
messy_indices = np.random.choice(df_tickets.index, size=80, replace=False)
df_tickets.loc[messy_indices[:40], "category"] = df_tickets.loc[
    messy_indices[:40], "category"
].str.lower()
df_tickets.loc[messy_indices[40:], "priority"] = (
    " " + df_tickets.loc[messy_indices[40:], "priority"].str.upper() + " "
)

# 4. Inject 25 exact duplicate rows
duplicates = df_tickets.sample(25, random_state=42)
df_tickets = pd.concat([df_tickets, duplicates], ignore_index=True)

df_tickets.to_csv("data/raw/tickets_raw.csv", index=False)
print("✅ Raw synthetic datasets generated in data/raw/ successfully!")
print(f"Total raw rows in tickets_raw.csv: {len(df_tickets)}")