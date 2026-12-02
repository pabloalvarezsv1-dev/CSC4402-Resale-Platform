-- =====================================================================
-- CSC 4402 Project — Resale Platform
-- schema.sql: creates the database and its 11 tables (MySQL 8.4)
--
-- Run:  mysql -u root -p < database/schema.sql
--
-- Tables are created in dependency order: a table that has a
-- FOREIGN KEY can only be created after the table it points to.
--   1. seller     (no FKs)
--   2. buyer      (no FKs)
--   3. category   (no FKs)
--   4. listing    -> seller, category
--   5. orders     -> buyer, listing
--   6. payment    -> orders
--   7. shipment   -> orders
--   8. review     -> buyer, listing
--   9. listing_photo -> listing   (item photos)
--  10. admin      (no FKs)
--  11. admin_action -> admin, orders, listing, category
-- =====================================================================

DROP DATABASE IF EXISTS resale_platform;
CREATE DATABASE resale_platform;
USE resale_platform;


-- ---------------------------------------------------------------------
-- 1. seller: people who sell items on the platform
-- ---------------------------------------------------------------------
CREATE TABLE seller (
    seller_ID        INT AUTO_INCREMENT PRIMARY KEY,
    first_name       VARCHAR(50)  NOT NULL,
    last_name        VARCHAR(50)  NOT NULL,
    SSN              CHAR(11)     NOT NULL UNIQUE,        -- format 123-45-6789
    date_of_birth    DATE         NOT NULL,
    bank_account_no  VARCHAR(20)  NOT NULL,
    street_no        VARCHAR(10)  NOT NULL,
    street_name      VARCHAR(100) NOT NULL,
    city             VARCHAR(50)  NOT NULL,
    state            CHAR(2)      NOT NULL,               -- e.g. LA
    zip_code         VARCHAR(10)  NOT NULL,
    username         VARCHAR(30)  NOT NULL UNIQUE,
    password_hash    VARCHAR(255) NOT NULL,
    phone_number     VARCHAR(20),
    email            VARCHAR(100) NOT NULL UNIQUE,
    join_date        DATE         NOT NULL DEFAULT (CURRENT_DATE),
    CONSTRAINT chk_seller_email CHECK (email LIKE '%_@_%._%')
) ENGINE=InnoDB;


-- ---------------------------------------------------------------------
-- 2. buyer: people who buy items on the platform
-- ---------------------------------------------------------------------
CREATE TABLE buyer (
    buyer_ID         INT AUTO_INCREMENT PRIMARY KEY,
    first_name       VARCHAR(50)  NOT NULL,
    last_name        VARCHAR(50)  NOT NULL,
    date_of_birth    DATE         NOT NULL,
    bank_account_no  VARCHAR(20),                         -- optional for buyers
    street_no        VARCHAR(10)  NOT NULL,
    street_name      VARCHAR(100) NOT NULL,
    city             VARCHAR(50)  NOT NULL,
    state            CHAR(2)      NOT NULL,
    zip_code         VARCHAR(10)  NOT NULL,
    username         VARCHAR(30)  NOT NULL UNIQUE,
    password_hash    VARCHAR(255) NOT NULL,
    phone_number     VARCHAR(20),
    email            VARCHAR(100) NOT NULL UNIQUE,
    join_date        DATE         NOT NULL DEFAULT (CURRENT_DATE),
    CONSTRAINT chk_buyer_email CHECK (email LIKE '%_@_%._%')
) ENGINE=InnoDB;


-- ---------------------------------------------------------------------
-- 3. category: product categories (Electronics, Clothing, ...)
-- ---------------------------------------------------------------------
CREATE TABLE category (
    category_ID      INT AUTO_INCREMENT PRIMARY KEY,
    name             VARCHAR(50)  NOT NULL UNIQUE
) ENGINE=InnoDB;


-- ---------------------------------------------------------------------
-- 4. listing: each item a seller posts
--    E-R: sells (many listings -> one seller, total on listing)
--         belongs_to (many listings -> one category, total on listing)
-- ---------------------------------------------------------------------
CREATE TABLE listing (
    product_ID       INT AUTO_INCREMENT PRIMARY KEY,
    title            VARCHAR(100)  NOT NULL,
    price            DECIMAL(10,2) NOT NULL,
    `condition`      VARCHAR(20)   NOT NULL,              -- reserved word in MySQL -> backticks
    quantity         INT           NOT NULL DEFAULT 1,
    status           VARCHAR(20)   NOT NULL DEFAULT 'Active',
    date_posted      DATE          NOT NULL DEFAULT (CURRENT_DATE),
    description      TEXT,
    seller_ID        INT           NOT NULL,
    category_ID      INT           NOT NULL,
    CONSTRAINT chk_listing_price     CHECK (price > 0),
    CONSTRAINT chk_listing_quantity  CHECK (quantity >= 0),
    CONSTRAINT chk_listing_condition CHECK (`condition` IN ('New', 'Like New', 'Good', 'Fair', 'Poor')),
    CONSTRAINT chk_listing_status    CHECK (status IN ('Active', 'Sold', 'Removed')),
    CONSTRAINT fk_listing_seller   FOREIGN KEY (seller_ID)   REFERENCES seller(seller_ID),
    CONSTRAINT fk_listing_category FOREIGN KEY (category_ID) REFERENCES category(category_ID)
) ENGINE=InnoDB;


-- ---------------------------------------------------------------------
-- 5. orders: each purchase (one listing per order)
--    Named "orders" because ORDER is a reserved SQL word.
--    E-R: places (many orders -> one buyer, total on orders)
--         purchases (many orders -> one listing, total on orders)
-- ---------------------------------------------------------------------
CREATE TABLE orders (
    order_ID         INT AUTO_INCREMENT PRIMARY KEY,
    order_date       DATE         NOT NULL DEFAULT (CURRENT_DATE),
    status           VARCHAR(20)  NOT NULL DEFAULT 'Pending',
    quantity         INT          NOT NULL DEFAULT 1,
    buyer_ID         INT          NOT NULL,
    product_ID       INT          NOT NULL,
    CONSTRAINT chk_orders_quantity CHECK (quantity > 0),
    CONSTRAINT chk_orders_status   CHECK (status IN ('Pending', 'Paid', 'Shipped', 'Delivered', 'Cancelled')),
    CONSTRAINT fk_orders_buyer   FOREIGN KEY (buyer_ID)   REFERENCES buyer(buyer_ID),
    CONSTRAINT fk_orders_listing FOREIGN KEY (product_ID) REFERENCES listing(product_ID)
) ENGINE=InnoDB;


-- ---------------------------------------------------------------------
-- 6. payment: payments for an order (an order can have retries)
--    E-R: paid_by (many payments -> one order, total on payment)
-- ---------------------------------------------------------------------
CREATE TABLE payment (
    pay_ID           INT AUTO_INCREMENT PRIMARY KEY,
    pay_date         DATE          NOT NULL DEFAULT (CURRENT_DATE),
    amount           DECIMAL(10,2) NOT NULL,
    method           VARCHAR(20)   NOT NULL,
    status           VARCHAR(20)   NOT NULL DEFAULT 'Pending',
    order_ID         INT           NOT NULL,
    CONSTRAINT chk_payment_amount CHECK (amount > 0),
    CONSTRAINT chk_payment_method CHECK (method IN ('Credit Card', 'Debit Card', 'PayPal', 'Apple Pay', 'Gift Card')),
    CONSTRAINT chk_payment_status CHECK (status IN ('Pending', 'Completed', 'Failed', 'Refunded')),
    CONSTRAINT fk_payment_orders FOREIGN KEY (order_ID) REFERENCES orders(order_ID)
) ENGINE=InnoDB;


-- ---------------------------------------------------------------------
-- 7. shipment: shipments of an order
--    E-R: ships (many shipments -> one order, total on shipment)
-- ---------------------------------------------------------------------
CREATE TABLE shipment (
    ship_ID          INT AUTO_INCREMENT PRIMARY KEY,
    ship_date        DATE         NOT NULL,
    carrier          VARCHAR(20)  NOT NULL,
    tracking_number  VARCHAR(40)  NOT NULL UNIQUE,
    delivery_date    DATE,                                -- NULL until delivered
    order_ID         INT          NOT NULL,
    CONSTRAINT chk_shipment_carrier CHECK (carrier IN ('USPS', 'UPS', 'FedEx', 'DHL')),
    CONSTRAINT chk_shipment_dates   CHECK (delivery_date IS NULL OR delivery_date >= ship_date),
    CONSTRAINT fk_shipment_orders FOREIGN KEY (order_ID) REFERENCES orders(order_ID)
) ENGINE=InnoDB;


-- ---------------------------------------------------------------------
-- 8. review: a buyer's review of an item
--    E-R: writes (many reviews -> one buyer, total on review)
--         about (many reviews -> one listing, total on review)
-- ---------------------------------------------------------------------
CREATE TABLE review (
    review_ID        INT AUTO_INCREMENT PRIMARY KEY,
    rating           TINYINT      NOT NULL,
    review_date      DATE         NOT NULL DEFAULT (CURRENT_DATE),
    comment          TEXT,
    buyer_ID         INT          NOT NULL,
    product_ID       INT          NOT NULL,
    CONSTRAINT chk_review_rating CHECK (rating BETWEEN 1 AND 5),
    CONSTRAINT fk_review_buyer   FOREIGN KEY (buyer_ID)   REFERENCES buyer(buyer_ID),
    CONSTRAINT fk_review_listing FOREIGN KEY (product_ID) REFERENCES listing(product_ID)
) ENGINE=InnoDB;


-- ---------------------------------------------------------------------
-- 9. listing_photo: photos a seller uploads for a listing
--    The image files are in app/static/uploads/; only the name is stored.
--    The sample data gives every listing one photo (data/sample_photos/).
--    ON DELETE CASCADE: deleting a listing deletes its photo rows too.
--    (The app also creates this table on startup if it's missing.)
-- ---------------------------------------------------------------------
CREATE TABLE listing_photo (
    photo_ID         INT AUTO_INCREMENT PRIMARY KEY,
    product_ID       INT          NOT NULL,
    filename         VARCHAR(100) NOT NULL UNIQUE,
    uploaded_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_photo_listing FOREIGN KEY (product_ID)
        REFERENCES listing(product_ID) ON DELETE CASCADE
) ENGINE=InnoDB;


-- ---------------------------------------------------------------------
-- 10. admin: the people who run the platform
--    They sign in to the admin pages (shared password in app/config.py)
--    and choose who they are; every change they make is saved in
--    admin_action.
-- ---------------------------------------------------------------------
CREATE TABLE admin (
    admin_ID         INT AUTO_INCREMENT PRIMARY KEY,
    name             VARCHAR(100) NOT NULL,
    role             VARCHAR(20)  NOT NULL,
    CONSTRAINT chk_admin_role CHECK (role IN ('Super Admin', 'Moderator', 'Support'))
) ENGINE=InnoDB;


-- ---------------------------------------------------------------------
-- 11. admin_action: log of every change an admin made
--    E-R: performs  (many actions -> one admin, total on admin_action)
--         manage    (many actions -> one order,    optional)
--         supervise (many actions -> one listing,  optional)
--         edits     (many actions -> one category, optional)
--    The three optional FKs are NULL when the action is not about that
--    kind of record, and become NULL (ON DELETE SET NULL) if the record
--    is deleted later, so the log entry stays.
-- ---------------------------------------------------------------------
CREATE TABLE admin_action (
    action_ID        INT AUTO_INCREMENT PRIMARY KEY,
    action           VARCHAR(255) NOT NULL,
    action_date      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    admin_ID         INT          NOT NULL,
    order_ID         INT,
    product_ID       INT,
    category_ID      INT,
    CONSTRAINT chk_admin_action_text CHECK (CHAR_LENGTH(TRIM(action)) > 0),
    CONSTRAINT fk_admin_action_admin    FOREIGN KEY (admin_ID)    REFERENCES admin(admin_ID),
    CONSTRAINT fk_admin_action_orders   FOREIGN KEY (order_ID)    REFERENCES orders(order_ID)
        ON DELETE SET NULL,
    CONSTRAINT fk_admin_action_listing  FOREIGN KEY (product_ID)  REFERENCES listing(product_ID)
        ON DELETE SET NULL,
    CONSTRAINT fk_admin_action_category FOREIGN KEY (category_ID) REFERENCES category(category_ID)
        ON DELETE SET NULL
) ENGINE=InnoDB;
