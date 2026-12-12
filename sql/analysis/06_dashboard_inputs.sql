-- FileName: 06_dashboard_inputs.sql — Inputs for the Streamlit dashboard. GMV = item price + freight.

-- 1. Orders, delivered GMV and on-time deliveries by purchase month
SELECT
    DATE_TRUNC('month', f.order_purchase_timestamp)::date AS purchase_month,
    COUNT(*) AS orders_placed,
    COUNT(*) FILTER (WHERE f.order_status = 'delivered') AS delivered_orders,
    COALESCE(SUM(f.total_order_value) FILTER (WHERE f.order_status = 'delivered'), 0) AS gmv,
    COUNT(s.is_delayed) FILTER (WHERE f.order_status = 'delivered') AS deliveries_with_dates,
    COUNT(*) FILTER (WHERE f.order_status = 'delivered' AND s.is_delayed = false) AS on_time_deliveries
FROM olist.vw_order_fact f
LEFT JOIN olist.vw_delivery_sla_metrics s ON s.order_id = f.order_id
GROUP BY 1
ORDER BY 1;

-- 2. Delivered GMV by product category
SELECT
    category_english,
    COUNT(DISTINCT order_id) AS orders,
    SUM(total_item_value) AS gmv
FROM olist.vw_item_fact
WHERE order_status = 'delivered'
  AND category_english IS NOT NULL
GROUP BY category_english
ORDER BY gmv DESC;

-- 3. Delivered GMV and late-delivery rate by customer state
SELECT
    f.customer_state,
    COUNT(*) AS delivered_orders,
    SUM(f.total_order_value) AS gmv,
    COUNT(s.is_delayed) AS deliveries_with_dates,
    COUNT(*) FILTER (WHERE s.is_delayed) AS late_deliveries
FROM olist.vw_order_fact f
LEFT JOIN olist.vw_delivery_sla_metrics s ON s.order_id = f.order_id
WHERE f.order_status = 'delivered'
GROUP BY f.customer_state
ORDER BY gmv DESC;
