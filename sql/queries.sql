-- SQLite. Cleaning: timestamps to IST, city spellings, duplicates, test rows.
CREATE TABLE o AS SELECT order_id, REPLACE(order_id,'-R','') k, customer_id, store_id, status,
 CASE LOWER(TRIM(city)) WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
  WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
  WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram' ELSE 'Hyderabad' END city,
 CASE WHEN created_at LIKE '%Z' THEN datetime(REPLACE(REPLACE(created_at,'T',' '),'Z',''),'+330 minutes')
  ELSE created_at END ist,
 gmv+0.0 gmv, discount+0.0 discount, delivery_fee+0.0 fee, promised_minutes+0 promised, delivered_minutes+0.0 mins
FROM raw_orders WHERE LOWER(is_test)='false' GROUP BY order_id, status;
CREATE TABLE d AS SELECT o.*, CAST(strftime('%H',ist) AS INT) hr, ist>='2026-09-28' post,
 CASE WHEN CAST(strftime('%H',ist) AS INT)<4 THEN 'night' ELSE 'day' END seg, COALESCE(r.amt,0) refund
FROM o LEFT JOIN (SELECT k, -SUM(gmv) amt FROM o WHERE status='REFUNDED' GROUP BY k) r USING(k) WHERE status='DELIVERED';
CREATE TABLE sn AS WITH RECURSIVE n(day) AS (SELECT '2026-09-28' UNION ALL
 SELECT date(day,'+1 day') FROM n WHERE day<(SELECT MAX(date(ist)) FROM d))
 SELECT store_id, city, day, 2300.0 cost FROM stores, n WHERE night_enabled='True';
-- Q1
SELECT COUNT(*) FROM d;
-- Q2
SELECT city, ROUND(SUM(gmv-refund),2) net_gmv FROM d WHERE post GROUP BY city ORDER BY net_gmv DESC;
-- Q3
SELECT ROUND(100.0*AVG(seg='night'),4) FROM d WHERE post;
-- Q4, Q5, Q9
SELECT seg, ROUND(AVG(gmv),3) aov, ROUND(100.0*AVG(mins<=promised),4) on_time,
 ROUND(100*SUM(refund)/SUM(gmv),4) refund_rate FROM d WHERE post GROUP BY seg;
-- Q6
SELECT seg, ROUND((SUM(0.22*(gmv-discount)+fee-c.rider_cost_per_order-7)
 - CASE seg WHEN 'night' THEN (SELECT SUM(cost) FROM sn) ELSE 0 END)/COUNT(*),4) cm_per_order
FROM d JOIN rider c ON c.hour+0=d.hr WHERE post GROUP BY seg;
-- Q7
SELECT a.city, ROUND((a.m-b.cost)/a.n,4) cm_per_night_order FROM
 (SELECT city, COUNT(*) n, SUM(0.22*(gmv-discount)+fee-c.rider_cost_per_order-7) m
  FROM d JOIN rider c ON c.hour+0=d.hr WHERE post AND seg='night' GROUP BY city) a
 JOIN (SELECT city, SUM(cost) cost FROM sn GROUP BY city) b USING(city) ORDER BY 2;
-- Q8
SELECT ROUND(100.0*AVG(n>=2),4) FROM (SELECT COUNT(*) n FROM d WHERE post AND seg='night' GROUP BY customer_id);
-- Q10
SELECT (SELECT COUNT(*) FROM raw_orders)-(SELECT COUNT(*) FROM (SELECT 1 FROM raw_orders GROUP BY order_id,status));
-- Q11
SELECT COUNT(*) FROM raw_orders WHERE created_at LIKE '%Z';
-- Q12 (denominator: every assigned user)
SELECT e.experiment_group, COUNT(DISTINCT e.customer_id) users, COUNT(d.order_id) night_orders,
 ROUND(1.0*COUNT(d.order_id)/COUNT(DISTINCT e.customer_id),6) per_user
FROM experiment e LEFT JOIN d ON d.customer_id=e.customer_id AND d.post AND d.seg='night' GROUP BY 1;
