-- Monetary facts are integer cents. Only unapproved shortfalls count as leakage.
CREATE VIEW ledger AS
WITH sequenced AS (
  SELECT i.*,
    ROW_NUMBER() OVER (PARTITION BY account_id ORDER BY period) AS sequence_no,
    LAG(period) OVER (PARTITION BY account_id ORDER BY period) AS prior_period,
    list_cents - credit_cents AS contracted_cents
  FROM invoices i
)
SELECT *, contracted_cents - billed_cents AS leakage_cents,
       billed_cents - cost_cents AS gross_profit_cents,
       CASE WHEN sequence_no=1 THEN 1 ELSE 0 END AS acquired,
       CASE WHEN prior_period=period-1 THEN 1 ELSE 0 END AS retained,
       CASE WHEN prior_period<period-1 THEN 1 ELSE 0 END AS reactivated
FROM sequenced;

CREATE VIEW performance AS
WITH monthly AS (
 SELECT period, region, plan, COUNT(*) AS active, SUM(acquired) AS acquired,
        SUM(retained) AS retained, SUM(reactivated) AS reactivated,
        SUM(list_cents) AS list_cents, SUM(credit_cents) AS credits,
        SUM(billed_cents) AS revenue, SUM(cost_cents) AS costs,
        SUM(gross_profit_cents) AS profit, SUM(leakage_cents) AS leakage
 FROM ledger GROUP BY period,region,plan
), calendar AS (
 SELECT d.period, s.region, s.plan FROM months d
 CROSS JOIN (SELECT DISTINCT region, plan FROM invoices) s
), filled AS (
 SELECT c.period,c.region,c.plan,COALESCE(m.active,0) AS active,
 COALESCE(m.acquired,0) AS acquired,COALESCE(m.retained,0) AS retained,
 COALESCE(m.reactivated,0) AS reactivated,COALESCE(m.list_cents,0) AS list_cents,
 COALESCE(m.credits,0) AS credits,COALESCE(m.revenue,0) AS revenue,
 COALESCE(m.costs,0) AS costs,COALESCE(m.profit,0) AS profit,COALESCE(m.leakage,0) AS leakage
 FROM calendar c LEFT JOIN monthly m USING(period,region,plan)
)
SELECT *, LAG(active) OVER (PARTITION BY region,plan ORDER BY period) AS prior_active,
  LAG(revenue) OVER (PARTITION BY region,plan ORDER BY period) AS prior_revenue
FROM filled;

CREATE VIEW exceptions AS
SELECT account_id, period, region, plan, contracted_cents, billed_cents, leakage_cents,
       DENSE_RANK() OVER (PARTITION BY period ORDER BY leakage_cents DESC) AS monthly_rank
FROM ledger WHERE leakage_cents>0;
