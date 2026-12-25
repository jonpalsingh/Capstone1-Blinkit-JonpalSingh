-- E3 (X1): SLA compliance by distance bucket, overall and excluding Whitefield
WITH bucketed AS (
    SELECT
        'All clusters' AS scope,
        CASE
            WHEN distance_km < 1.0 THEN 'Under 1.0 km'
            WHEN distance_km <= 1.5 THEN '1.0 to 1.5 km'
            ELSE 'Over 1.5 km'
        END AS distance_bucket,
        delivery_minutes
    FROM orders_clean
    WHERE status = 'delivered'

    UNION ALL

    SELECT
        'Excluding Whitefield' AS scope,
        CASE
            WHEN distance_km < 1.0 THEN 'Under 1.0 km'
            WHEN distance_km <= 1.5 THEN '1.0 to 1.5 km'
            ELSE 'Over 1.5 km'
        END AS distance_bucket,
        delivery_minutes
    FROM orders_clean
    WHERE status = 'delivered' AND cluster <> 'Whitefield'
)
SELECT
    scope,
    distance_bucket,
    COUNT(*) AS orders,
    SUM(CASE WHEN delivery_minutes > 10 THEN 1 ELSE 0 END) AS late_orders,
    ROUND(100.0 * SUM(CASE WHEN delivery_minutes <= 10 THEN 1 ELSE 0 END) / COUNT(*), 2) AS compliance_pct
FROM bucketed
GROUP BY scope, distance_bucket
ORDER BY scope, CASE distance_bucket
    WHEN 'Under 1.0 km' THEN 1
    WHEN '1.0 to 1.5 km' THEN 2
    ELSE 3
END;
