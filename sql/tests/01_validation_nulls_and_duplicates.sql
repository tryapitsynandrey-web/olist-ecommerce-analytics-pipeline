-- FileName: 01_validation_nulls_and_duplicates.sql — Duplicate keys and missing critical fields.
-- Every query returns the rows that break the rule; an empty result means the check passed.

-- 1. Duplicate orders
SELECT
    order_id,
    COUNT(*) AS duplicate_count
FROM olist.orders
GROUP BY order_id
HAVING COUNT(*) > 1;

-- 2. Duplicate order items
SELECT
    order_id,
    order_item_id,
    COUNT(*) AS duplicate_count
FROM olist.order_items
GROUP BY order_id, order_item_id
HAVING COUNT(*) > 1;

-- 3. Customers without an id or a unique customer id
SELECT customer_id, customer_unique_id
FROM olist.customers
WHERE customer_id IS NULL
   OR customer_unique_id IS NULL;

-- 4. Orders without a purchase timestamp or a customer
SELECT order_id, customer_id, order_purchase_timestamp
FROM olist.orders
WHERE order_purchase_timestamp IS NULL
   OR customer_id IS NULL;
