-- A3: SLA compliance by week (STRFTIME('%W', ...) gives weeks 44 to 47 -> mapped to weeks 1 to 4)
SELECT
    CAST(STRFTIME('%W', order_ts) AS INTEGER) - 43 AS week_num,
    STRFTIME('%W', order_ts) AS week_of_year,
    COUNT(*) AS delivered_orders,
    SUM(CASE WHEN delivery_minutes <= 10 THEN 1 ELSE 0 END) AS on_time_orders,
    SUM(CASE WHEN delivery_minutes > 10 THEN 1 ELSE 0 END) AS late_orders,
    ROUND(100.0 * SUM(CASE WHEN delivery_minutes <= 10 THEN 1 ELSE 0 END) / COUNT(*), 2) AS compliance_pct
FROM orders_clean
WHERE status = 'delivered'
GROUP BY week_of_year
ORDER BY week_of_year;
