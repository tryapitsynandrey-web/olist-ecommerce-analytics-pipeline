-- FileName: 02_validation_referential_integrity.sql — Orphaned foreign keys.
-- Every query returns the rows that break the rule; an empty result means the check passed.

-- 1. Orders without a valid customer
SELECT o.order_id, o.customer_id
FROM olist.orders o
LEFT JOIN olist.customers c ON o.customer_id = c.customer_id
WHERE c.customer_id IS NULL;

-- 2. Order items without a valid order
SELECT oi.order_id, oi.order_item_id
FROM olist.order_items oi
LEFT JOIN olist.orders o ON oi.order_id = o.order_id
WHERE o.order_id IS NULL;

-- 3. Order items without a valid product
SELECT oi.product_id, oi.order_id
FROM olist.order_items oi
LEFT JOIN olist.products p ON oi.product_id = p.product_id
WHERE p.product_id IS NULL;

-- 4. Payments without a valid order
SELECT op.order_id, op.payment_sequential
FROM olist.order_payments op
LEFT JOIN olist.orders o ON op.order_id = o.order_id
WHERE o.order_id IS NULL;

-- 5. Reviews without a valid order
SELECT r.review_id, r.order_id
FROM olist.order_reviews r
LEFT JOIN olist.orders o ON r.order_id = o.order_id
WHERE o.order_id IS NULL;
