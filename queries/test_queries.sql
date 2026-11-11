-- =====================================================================
-- CSC 4402 Project — Resale Platform
-- test_queries.sql: 5 test queries that show the database works.
--
-- Run (tables printed as boxes, output saved for the report):
--   mysql -u root -p -t resale_platform < queries/test_queries.sql
--   mysql -u root -p -t resale_platform < queries/test_queries.sql > queries/sample_output.txt
-- =====================================================================

USE resale_platform;


-- ---------------------------------------------------------------------
-- Query 1: Inventory by category
-- How many items are for sale right now in each category, and at what
-- average price?  (JOIN + WHERE + GROUP BY + aggregate functions)
-- ---------------------------------------------------------------------
SELECT 'Query 1: Active listings and average price per category' AS test;

SELECT c.name                 AS category,
       COUNT(l.product_ID)    AS active_listings,
       SUM(l.quantity)        AS units_in_stock,
       ROUND(AVG(l.price), 2) AS avg_price
FROM category c
JOIN listing l ON l.category_ID = c.category_ID
WHERE l.status = 'Active'
GROUP BY c.category_ID, c.name
ORDER BY active_listings DESC, category;


-- ---------------------------------------------------------------------
-- Query 2: Top 5 sellers by sales revenue
-- Revenue = price x quantity of every order that was not cancelled.
-- (3-table JOIN + GROUP BY + ORDER BY + LIMIT)
-- ---------------------------------------------------------------------
SELECT 'Query 2: Top 5 sellers by sales revenue' AS test;

SELECT s.seller_ID,
       CONCAT(s.first_name, ' ', s.last_name) AS seller,
       s.city,
       COUNT(o.order_ID)                      AS orders_sold,
       ROUND(SUM(l.price * o.quantity), 2)    AS total_revenue
FROM seller s
JOIN listing l ON l.seller_ID  = s.seller_ID
JOIN orders  o ON o.product_ID = l.product_ID
WHERE o.status <> 'Cancelled'
GROUP BY s.seller_ID, seller, s.city
ORDER BY total_revenue DESC
LIMIT 5;


-- ---------------------------------------------------------------------
-- Query 3: Buyers who have bought items but never written a review
-- Useful to send them a "rate your purchase" reminder.
-- (subquery with NOT EXISTS + EXISTS)
-- ---------------------------------------------------------------------
SELECT 'Query 3: Buyers with delivered orders who never wrote a review' AS test;

SELECT b.buyer_ID,
       CONCAT(b.first_name, ' ', b.last_name) AS buyer,
       b.email
FROM buyer b
WHERE EXISTS (SELECT 1
              FROM orders o
              WHERE o.buyer_ID = b.buyer_ID
                AND o.status = 'Delivered')
  AND NOT EXISTS (SELECT 1
                  FROM review r
                  WHERE r.buyer_ID = b.buyer_ID)
ORDER BY b.buyer_ID;


-- ---------------------------------------------------------------------
-- Query 4: Paid orders still waiting to be shipped
-- Orders with a completed payment but no shipment yet: the seller's
-- to-do list.  (LEFT JOIN ... IS NULL + DATEDIFF)
-- ---------------------------------------------------------------------
SELECT 'Query 4: Paid orders that have not been shipped yet' AS test;

SELECT o.order_ID,
       o.order_date,
       l.title,
       CONCAT(s.first_name, ' ', s.last_name)      AS seller,
       p.amount                                    AS paid,
       DATEDIFF('2026-11-10', o.order_date)        AS days_waiting
FROM orders o
JOIN payment  p  ON p.order_ID   = o.order_ID AND p.status = 'Completed'
JOIN listing  l  ON l.product_ID = o.product_ID
JOIN seller   s  ON s.seller_ID  = l.seller_ID
LEFT JOIN shipment sh ON sh.order_ID = o.order_ID
WHERE sh.ship_ID IS NULL
ORDER BY days_waiting DESC;


-- ---------------------------------------------------------------------
-- Query 5: Best-rated sellers
-- Average rating of each seller across the reviews of all their items,
-- only for sellers with at least 3 reviews.  (GROUP BY + HAVING)
-- ---------------------------------------------------------------------
SELECT 'Query 5: Sellers with an average rating of 4 or more (min. 3 reviews)' AS test;

SELECT s.seller_ID,
       CONCAT(s.first_name, ' ', s.last_name) AS seller,
       COUNT(r.review_ID)                     AS reviews,
       ROUND(AVG(r.rating), 2)                AS avg_rating
FROM seller s
JOIN listing l ON l.seller_ID  = s.seller_ID
JOIN review  r ON r.product_ID = l.product_ID
GROUP BY s.seller_ID, seller
HAVING COUNT(r.review_ID) >= 3
   AND AVG(r.rating) >= 4
ORDER BY avg_rating DESC, reviews DESC;
