-- FileName: 03_validation_metric_sanity.sql — Value ranges behind the revenue, delivery and review metrics.
-- Every query returns the rows that break the rule; an empty result means the check passed.

-- 1. Negative price or freight on an order item
SELECT order_id, order_item_id, price, freight_value
FROM olist.order_items
WHERE price < 0 OR freight_value < 0;

-- 2. Negative payment value
SELECT order_id, payment_sequential, payment_value
FROM olist.order_payments
WHERE payment_value < 0;

-- 3. Delivered to the customer before it was purchased
SELECT order_id, order_purchase_timestamp, order_delivered_customer_date
FROM olist.orders
WHERE order_delivered_customer_date < order_purchase_timestamp;

-- 4. Review score outside 1-5
SELECT review_id, review_score
FROM olist.order_reviews
WHERE review_score NOT IN (1, 2, 3, 4, 5);
