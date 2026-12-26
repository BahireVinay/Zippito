CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('data/raw/orders.csv', header=true, types={'created_at':'VARCHAR'});
CREATE OR REPLACE TABLE std AS
SELECT * EXCLUDE (city, created_at),
  CASE lower(trim(city)) WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
    WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
    WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
  CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP)
    + CASE WHEN ends_with(created_at,'Z') THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END AS ist
FROM raw;
CREATE OR REPLACE TABLE dedup AS SELECT DISTINCT * EXCLUDE (source_system) FROM std;
CREATE OR REPLACE VIEW orders_clean AS
SELECT o.*, hour(o.ist) < 4 AS is_night, o.ist >= TIMESTAMP '2026-09-28' AS since_launch,
       coalesce(-r.gmv, 0) AS refunded_gmv
FROM dedup o
LEFT JOIN dedup r ON r.status='REFUNDED' AND r.order_id = o.order_id || '-R'
WHERE o.status='DELIVERED' AND NOT o.is_test;
