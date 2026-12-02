# Relational schemas — Resale Platform

Converted from the [E-R diagram](ER_Diagram.png) with the textbook rules:

1. Each entity set becomes a table. Composite attributes are flattened (`name` → `first_name`, `last_name`; `address` → `street_no`, `street_name`, `city`, `state`, `zip_code`).
2. A many-to-one relationship does not become a table: the primary key of the "one" side is added as a foreign key on the "many" side.
3. A many-to-many relationship becomes its own table (none in this design: each order is for one listing).
4. Derived attributes are not stored (`total_amount` = `price × quantity`, computed in a query).

**PK** = primary key · **FK** = foreign key

| # | Schema | Keys | Purpose |
|---|---|---|---|
| 1 | **seller**(<u>seller_ID</u>, first_name, last_name, SSN, date_of_birth, bank_account_no, street_no, street_name, city, state, zip_code, username, password_hash, phone_number, email, join_date) | PK: seller_ID | People who sell items |
| 2 | **buyer**(<u>buyer_ID</u>, first_name, last_name, date_of_birth, bank_account_no, street_no, street_name, city, state, zip_code, username, password_hash, phone_number, email, join_date) | PK: buyer_ID | People who buy items |
| 3 | **category**(<u>category_ID</u>, name) | PK: category_ID | Product categories (Electronics, Clothing, …) |
| 4 | **listing**(<u>product_ID</u>, title, price, condition, quantity, status, date_posted, description, seller_ID, category_ID) | PK: product_ID · FK: seller_ID → seller · FK: category_ID → category | Each posted item, who sells it and its category |
| 5 | **orders**(<u>order_ID</u>, order_date, status, quantity, buyer_ID, product_ID) | PK: order_ID · FK: buyer_ID → buyer · FK: product_ID → listing | Each purchase: who bought, which item, how many. Named `orders` because `ORDER` is reserved in SQL |
| 6 | **payment**(<u>pay_ID</u>, pay_date, amount, method, status, order_ID) | PK: pay_ID · FK: order_ID → orders | Payments for an order (an order can have retries) |
| 7 | **shipment**(<u>ship_ID</u>, ship_date, carrier, tracking_number, delivery_date, order_ID) | PK: ship_ID · FK: order_ID → orders | Shipments of an order |
| 8 | **review**(<u>review_ID</u>, rating, review_date, comment, buyer_ID, product_ID) | PK: review_ID · FK: buyer_ID → buyer · FK: product_ID → listing | A buyer's review of an item |
| 9 | **listing_photo**(<u>photo_ID</u>, product_ID, filename, uploaded_at) | PK: photo_ID · FK: product_ID → listing (ON DELETE CASCADE) · UNIQUE: filename | Photos of a listing: the sample data gives each listing one (from `data/sample_photos/`) and sellers can upload more. The image file is stored in `app/static/uploads/`; the table keeps its name. The first photo (lowest photo_ID) is the cover shown in the shop |
| 10 | **admin**(<u>admin_ID</u>, name, role) | PK: admin_ID | The people who run the platform (role: Super Admin, Moderator or Support) |
| 11 | **admin_action**(<u>action_ID</u>, action, action_date, admin_ID, order_ID, product_ID, category_ID) | PK: action_ID · FK: admin_ID → admin · FK: order_ID → orders · FK: product_ID → listing · FK: category_ID → category | Log of every change an admin made. order_ID, product_ID and category_ID are NULL when the action isn't about that kind of record |

## Relationships → foreign keys

| E-R relationship | Cardinality | Becomes |
|---|---|---|
| sells | many listings → one seller (total on listing) | `listing.seller_ID` |
| belongs_to | many listings → one category (total on listing) | `listing.category_ID` |
| places | many orders → one buyer (total on orders) | `orders.buyer_ID` |
| purchases | many orders → one listing (total on orders) | `orders.product_ID` |
| paid_by | many payments → one order (total on payment) | `payment.order_ID` |
| ships | many shipments → one order (total on shipment) | `shipment.order_ID` |
| writes | many reviews → one buyer (total on review) | `review.buyer_ID` |
| about | many reviews → one listing (total on review) | `review.product_ID` |
| performs | many admin actions → one admin (total on admin_action) | `admin_action.admin_ID` (NOT NULL) |
| manage | many admin actions → one order (partial) | `admin_action.order_ID` (NULL allowed, ON DELETE SET NULL) |
| supervise | many admin actions → one listing (partial) | `admin_action.product_ID` (NULL allowed, ON DELETE SET NULL) |
| edits | many admin actions → one category (partial) | `admin_action.category_ID` (NULL allowed, ON DELETE SET NULL) |
| has_photo | many photos → one listing (total on listing_photo) | `listing_photo.product_ID` |

## Normalization

In every table all non-key columns depend only on the primary key, so all 11 tables are in **BCNF**.

![Relational schema diagram](Relational_Schema.png)

PDF versions: [E-R diagram](ER_Diagram.pdf) · [Relational schema](Relational_Schema.pdf)
