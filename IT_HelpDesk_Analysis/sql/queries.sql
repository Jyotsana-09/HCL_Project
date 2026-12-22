-- Q1: Overall KPI Summary (Total Tickets, Avg Net Resolution, SLA Breach %)
SELECT 
    COUNT(*) AS total_tickets,
    SUM(CASE WHEN status = 'Closed' THEN 1 ELSE 0 END) AS closed_tickets,
    ROUND(AVG(net_resolution_hrs), 2) AS avg_net_resolution_hrs,
    ROUND(100.0 * SUM(CASE WHEN sla_status = 'Breached' THEN 1 ELSE 0 END) / 
          NULLIF(SUM(CASE WHEN status = 'Closed' THEN 1 ELSE 0 END), 0), 2) AS sla_breach_pct
FROM fact_tickets;

-- Q2: SLA Breach Percentage & Ticket Volume by Priority
SELECT 
    priority,
    COUNT(*) AS total_tickets,
    ROUND(AVG(net_resolution_hrs), 2) AS avg_resolution_hrs,
    SUM(CASE WHEN sla_status = 'Breached' THEN 1 ELSE 0 END) AS breached_count,
    ROUND(100.0 * SUM(CASE WHEN sla_status = 'Breached' THEN 1 ELSE 0 END) / 
          NULLIF(SUM(CASE WHEN status = 'Closed' THEN 1 ELSE 0 END), 0), 2) AS breach_pct
FROM fact_tickets
GROUP BY priority
ORDER BY breach_pct DESC;

-- Q3: Tickets and SLA Performance by Category
SELECT 
    category,
    COUNT(*) AS total_tickets,
    ROUND(AVG(net_resolution_hrs), 2) AS avg_net_hrs,
    SUM(CASE WHEN sla_status = 'Breached' THEN 1 ELSE 0 END) AS breached_tickets
FROM fact_tickets
GROUP BY category
ORDER BY breached_tickets DESC;

-- Q4: Impact of Reopened Tickets vs Non-Reopened Tickets
SELECT 
    is_reopened,
    COUNT(*) AS ticket_count,
    ROUND(AVG(net_resolution_hrs), 2) AS avg_net_hrs,
    ROUND(100.0 * SUM(CASE WHEN sla_status = 'Breached' THEN 1 ELSE 0 END) / 
          NULLIF(SUM(CASE WHEN status = 'Closed' THEN 1 ELSE 0 END), 0), 2) AS breach_pct
FROM fact_tickets
WHERE status = 'Closed'
GROUP BY is_reopened;

-- Q5: Weekend vs Weekday Ticket Resolution Comparison
SELECT 
    is_weekend_created,
    COUNT(*) AS ticket_count,
    ROUND(AVG(gross_resolution_hrs), 2) AS avg_gross_hrs,
    ROUND(AVG(net_resolution_hrs), 2) AS avg_net_hrs
FROM fact_tickets
WHERE status = 'Closed'
GROUP BY is_weekend_created;

-- Q6: Agent Leaderboard (JOIN with dim_agents)
SELECT 
    a.agent_name,
    a.team,
    COUNT(f.ticket_id) AS tickets_handled,
    ROUND(AVG(f.net_resolution_hrs), 2) AS avg_resolution_hrs,
    SUM(CASE WHEN f.sla_status = 'Breached' THEN 1 ELSE 0 END) AS sla_breaches
FROM fact_tickets f
JOIN dim_agents a ON f.agent_id = a.agent_id
WHERE f.status = 'Closed'
GROUP BY a.agent_name, a.team
ORDER BY sla_breaches ASC, avg_resolution_hrs ASC;

-- Q7: Monthly Ticket Volume & Trend using Window Function (LAG)
WITH monthly_stats AS (
    SELECT 
        SUBSTR(created_date, 1, 7) AS ticket_month,
        COUNT(*) AS monthly_tickets,
        ROUND(AVG(net_resolution_hrs), 2) AS avg_hrs
    FROM fact_tickets
    GROUP BY SUBSTR(created_date, 1, 7)
)
SELECT 
    ticket_month,
    monthly_tickets,
    LAG(monthly_tickets) OVER (ORDER BY ticket_month) AS prev_month_tickets,
    monthly_tickets - LAG(monthly_tickets) OVER (ORDER BY ticket_month) AS mom_change,
    avg_hrs
FROM monthly_stats
ORDER BY ticket_month;

-- ORACLE VIEW CREATION (For Deliverables)
-- CREATE OR REPLACE VIEW vw_sla_summary AS
-- SELECT category, priority, COUNT(*) AS total_tickets, AVG(net_resolution_hrs) AS avg_hrs
-- FROM fact_tickets GROUP BY category, priority;