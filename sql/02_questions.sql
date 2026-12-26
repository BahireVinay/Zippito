-- Q1: Delivered orders, all 16 weeks
SELECT count(*) AS orders FROM m;

-- Q2: Net GMV by city since launch
SELECT city, round(sum(gmv-refunded_gmv),2) AS net_gmv FROM m WHERE since_launch GROUP BY 1 ORDER BY 2 DESC;

-- Q3: Night share of orders (%)
SELECT round(100*avg(is_night::INT),2) AS pct FROM m WHERE since_launch;

-- Q4: AOV night and day
SELECT is_night, round(avg(gmv),2) AS aov FROM m WHERE since_launch GROUP BY 1;

-- Q5: On-time % night and day
SELECT is_night, round(100*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time FROM m WHERE since_launch GROUP BY 1;

-- Q6: Contribution margin per order
SELECT is_night, round(avg(cm),2) AS cm FROM m WHERE since_launch GROUP BY 1;

-- Q7: City with most negative night margin
SELECT city, round(avg(cm),2) AS cm FROM m WHERE since_launch AND is_night GROUP BY 1 ORDER BY 2;

-- Q8: Night repeat rate (%)
SELECT round(100*avg((n>=2)::INT),2) AS pct FROM (SELECT customer_id, count(*) n FROM m WHERE since_launch AND is_night GROUP BY 1);

-- Q9: Refund rate (%)
SELECT is_night, round(100*sum(refunded_gmv)/sum(gmv),2) AS pct FROM m WHERE since_launch GROUP BY 1;

-- Q10: Duplicate rows removed
SELECT (SELECT count(*) FROM raw)-(SELECT count(*) FROM dedup) AS n;

-- Q11: Raw rows stamped UTC
SELECT count(*) AS n FROM raw WHERE ends_with(created_at,'Z');

-- Q12: Night orders per assigned user and lift
WITH a AS (SELECT experiment_group g, count(*) users FROM e GROUP BY 1),
o AS (SELECT grp g, count(*) n FROM m WHERE since_launch AND is_night GROUP BY 1)
SELECT g, n, users, round(n/users,4) AS per_user, round(100*(n/users/min(n/users) OVER ()-1),2) AS lift_vs_lower FROM a JOIN o USING(g);
