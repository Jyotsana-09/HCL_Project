-- STAR SCHEMA DESIGN (SQLite & Oracle Compatible Notes)
-- Fact Table: fact_tickets (Center of Star)
-- Dimension Tables: dim_agents, dim_sla

CREATE TABLE dim_agents (
    agent_id VARCHAR(10) PRIMARY KEY,
    agent_name VARCHAR(50) NOT NULL,
    team VARCHAR(30) NOT NULL,
    shift VARCHAR(15) CHECK (shift IN ('Morning', 'Evening', 'Night'))
);

CREATE TABLE dim_sla (
    priority VARCHAR(15) PRIMARY KEY,
    sla_hours INT NOT NULL CHECK (sla_hours > 0),
    escalation_level VARCHAR(15) NOT NULL
);

CREATE TABLE fact_tickets (
    ticket_id VARCHAR(15) PRIMARY KEY,
    created_at TIMESTAMP NOT NULL,
    closed_at TIMESTAMP,
    created_date DATE NOT NULL,
    category VARCHAR(30) NOT NULL,
    priority VARCHAR(15) NOT NULL,
    agent_id VARCHAR(10) NOT NULL,
    region VARCHAR(15) NOT NULL,
    is_reopened VARCHAR(5) CHECK (is_reopened IN ('Yes', 'No')),
    is_weekend_created VARCHAR(5) CHECK (is_weekend_created IN ('Yes', 'No')),
    status VARCHAR(15) CHECK (status IN ('Open', 'Closed')),
    csat_score FLOAT,
    gross_resolution_hrs FLOAT,
    net_resolution_hrs FLOAT,
    sla_hours INT,
    sla_status VARCHAR(15) CHECK (sla_status IN ('Met', 'Breached', 'Pending')),
    FOREIGN KEY (agent_id) REFERENCES dim_agents(agent_id),
    FOREIGN KEY (priority) REFERENCES dim_sla(priority)
);

-- ORACLE SQL DIFFERENCES NOTE:
-- 1. Replace VARCHAR with VARCHAR2 (e.g., VARCHAR2(15)).
-- 2. Replace INT / FLOAT with NUMBER (e.g., NUMBER(10,2)).
-- 3. For Views, Oracle supports CREATE OR REPLACE VIEW directly.