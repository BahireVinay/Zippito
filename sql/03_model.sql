CREATE OR REPLACE TABLE e AS SELECT * FROM 'data/raw/experiment_assignment.csv';
CREATE OR REPLACE TABLE rc AS SELECT * FROM 'data/raw/cost_rider_by_hour.csv';
CREATE OR REPLACE TABLE st AS SELECT * FROM 'data/raw/stores.csv';
-- store-night grid: every night-enabled store x every night since launch
CREATE OR REPLACE TABLE grid AS SELECT store_id, d::DATE AS d FROM st,
 range(TIMESTAMP '2026-09-28', TIMESTAMP '2026-11-23', INTERVAL 1 DAY) t(d) WHERE night_enabled;
CREATE OR REPLACE TABLE m AS
WITH n AS (SELECT store_id, ist::DATE AS d, count(*) k FROM orders_clean WHERE is_night AND since_launch GROUP BY 1,2)
SELECT o.*, e.experiment_group AS grp,
 CASE WHEN o.is_night AND o.since_launch THEN 2300.0/n.k ELSE 0 END AS store_cost,
 0.22*(o.gmv-o.discount)+o.delivery_fee-rc.rider_cost_per_order-7
  - CASE WHEN o.is_night AND o.since_launch THEN 2300.0/n.k ELSE 0 END AS cm
FROM orders_clean o JOIN rc ON rc.hour=hour(o.ist) JOIN e USING(customer_id)
LEFT JOIN n ON n.store_id=o.store_id AND n.d=o.ist::DATE;
