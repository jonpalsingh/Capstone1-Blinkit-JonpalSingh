-- B2: Dark-store cluster late rate and SLA compliance ranked within each city (worst to best)
WITH cluster_stats AS (
    SELECT
        city,
        cluster,
        COUNT(*) AS orders,
        SUM(CASE WHEN delivery_minutes > 10 THEN 1 ELSE 0 END) AS late_orders,
        ROUND(100.0 * SUM(CASE WHEN delivery_minutes <= 10 THEN 1 ELSE 0 END) / COUNT(*), 2) AS compliance_pct,
        1.0 * SUM(CASE WHEN delivery_minutes > 10 THEN 1 ELSE 0 END) / COUNT(*) AS late_rate
    FROM orders_clean
    WHERE status = 'delivered'
    GROUP BY city, cluster
)
SELECT
    city,
    cluster,
    orders,
    late_orders,
    compliance_pct,
    DENSE_RANK() OVER (PARTITION BY city ORDER BY late_rate DESC) AS city_rank_worst_first
FROM cluster_stats
ORDER BY city, city_rank_worst_first, cluster;
