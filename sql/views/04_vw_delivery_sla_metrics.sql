-- FileName: 04_vw_delivery_sla_metrics.sql — SLA view calculating delivery times, delays, and estimates.

DROP VIEW IF EXISTS olist.vw_delivery_sla_metrics CASCADE;

CREATE VIEW olist.vw_delivery_sla_metrics AS
SELECT 
    order_id,
    customer_id,
    order_status,
    -- Elapsed days from purchase to customer receipt; NULL for undelivered orders.
    EXTRACT(EPOCH FROM (order_delivered_customer_date - order_purchase_timestamp))/86400.0 as actual_delivery_days,
    -- Days from purchase to the promised delivery date; used as the SLA baseline.
    EXTRACT(EPOCH FROM (order_estimated_delivery_date - order_purchase_timestamp))/86400.0 as estimated_delivery_days,
    -- Fractional days after (positive) or before (negative) midnight of the promised day; a same-day
    -- delivery is positive here but still on time in is_delayed, which compares calendar days.
    EXTRACT(EPOCH FROM (order_delivered_customer_date - order_estimated_delivery_date))/86400.0 as delay_vs_estimate_days,
    -- TRUE when the customer received the order on a later day than the promised date (the estimate
    -- is stored as midnight, so a timestamp comparison would mark same-day deliveries late).
    -- NULL when either date is missing, so orders with no recorded delivery never count as on time.
    CASE
        WHEN order_delivered_customer_date IS NULL OR order_estimated_delivery_date IS NULL THEN NULL
        WHEN order_delivered_customer_date::date > order_estimated_delivery_date::date THEN true
        ELSE false
    END as is_delayed
FROM olist.orders
-- Only consider orders that are meant to be delivered or are in process
WHERE order_status NOT IN ('canceled', 'unavailable');
