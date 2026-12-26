# Answer table

## Q1: Delivered orders, all 16 weeks
**Answer:** orders=316981

```sql
SELECT count(*) AS orders FROM m;
```

## Q2: Net GMV by city since launch
**Answer:** city=Bengaluru, net_gmv=32123771.74; city=Mumbai, net_gmv=29164027.49; city=Gurugram, net_gmv=17017372.66; city=Hyderabad, net_gmv=16815852.52

```sql
SELECT city, round(sum(gmv-refunded_gmv),2) AS net_gmv FROM m WHERE since_launch GROUP BY 1 ORDER BY 2 DESC;
```

## Q3: Night share of orders (%)
**Answer:** pct=16.89

```sql
SELECT round(100*avg(is_night::INT),2) AS pct FROM m WHERE since_launch;
```

## Q4: AOV night and day
**Answer:** is_night=False, aov=575.3; is_night=True, aov=475.08

```sql
SELECT is_night, round(avg(gmv),2) AS aov FROM m WHERE since_launch GROUP BY 1;
```

## Q5: On-time % night and day
**Answer:** is_night=False, on_time=66.58; is_night=True, on_time=80.31

```sql
SELECT is_night, round(100*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time FROM m WHERE since_launch GROUP BY 1;
```

## Q6: Contribution margin per order
**Answer:** is_night=False, cm=97.17; is_night=True, cm=-21.52

```sql
SELECT is_night, round(avg(cm),2) AS cm FROM m WHERE since_launch GROUP BY 1;
```

## Q7: City with most negative night margin
**Answer:** city=Hyderabad, cm=-52.14; city=Gurugram, cm=-50.65; city=Mumbai, cm=-9.41; city=Bengaluru, cm=-1.77

```sql
SELECT city, round(avg(cm),2) AS cm FROM m WHERE since_launch AND is_night GROUP BY 1 ORDER BY 2;
```

## Q8: Night repeat rate (%)
**Answer:** pct=85.72

```sql
SELECT round(100*avg((n>=2)::INT),2) AS pct FROM (SELECT customer_id, count(*) n FROM m WHERE since_launch AND is_night GROUP BY 1);
```

## Q9: Refund rate (%)
**Answer:** is_night=False, pct=1.81; is_night=True, pct=2.72

```sql
SELECT is_night, round(100*sum(refunded_gmv)/sum(gmv),2) AS pct FROM m WHERE since_launch GROUP BY 1;
```

## Q10: Duplicate rows removed
**Answer:** n=3702

```sql
SELECT (SELECT count(*) FROM raw)-(SELECT count(*) FROM dedup) AS n;
```

## Q11: Raw rows stamped UTC
**Answer:** n=102224

```sql
SELECT count(*) AS n FROM raw WHERE ends_with(created_at,'Z');
```

## Q12: Night orders per assigned user and lift
**Answer:** g=control, n=13589, users=20902, per_user=0.6501, lift_vs_lower=0.0; g=free_delivery, n=15754, users=21098, per_user=0.7467, lift_vs_lower=14.85

```sql
WITH a AS (SELECT experiment_group g, count(*) users FROM e GROUP BY 1),
o AS (SELECT grp g, count(*) n FROM m WHERE since_launch AND is_night GROUP BY 1)
SELECT g, n, users, round(n/users,4) AS per_user, round(100*(n/users/min(n/users) OVER ()-1),2) AS lift_vs_lower FROM a JOIN o USING(g);
```

