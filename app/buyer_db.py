"""
  - Only Active listings with quantity > 0 can be bought.
  - Placing an order inserts the order + its payment and lowers the
    listing's quantity. When the quantity reaches 0 the listing becomes Sold.
  - A buyer can review an item only after one of their orders of that item
    is Delivered, and only once per item.
"""
import hashlib

import mysql.connector
from db import get_connection


# Login and name


def check_login(buyer_id, password):
    """Return True if the password is right for this buyer, otherwise False.

    The database stores only the SHA-256 hash of the password, so we hash
    what the user typed and compare the two hashes.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT password_hash FROM buyer WHERE buyer_ID = %s",
        (buyer_id,),
    )
    row = cursor.fetchone()
    conn.close()
    if row is None:
        return False
    typed_hash = hashlib.sha256(password.encode()).hexdigest()
    return typed_hash == row[0]


def login_buyer(login, password):
    """Check a sign-in where `login` is the buyer ID or the username.

    Returns the buyer_ID when the password is right, otherwise None.
    """
    login = login.strip()
    if login.isdigit():
        sql = "SELECT buyer_ID, password_hash FROM buyer WHERE buyer_ID = %s"
    else:
        sql = "SELECT buyer_ID, password_hash FROM buyer WHERE username = %s"
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(sql, (login,))
    row = cursor.fetchone()
    conn.close()
    if row is None:
        return None
    typed_hash = hashlib.sha256(password.encode()).hexdigest()
    return row[0] if typed_hash == row[1] else None


def create_buyer(first_name, last_name, date_of_birth, street_no, street_name,
                 city, state, zip_code, username, password, phone_number, email):
    """Insert a new buyer account (join_date = today, from the DEFAULT).

    bank_account_no stays NULL: buyers don't need one. The password is saved
    only as its SHA-256 hash.
    Returns (result, buyer_ID). result is "created", "duplicate_username" or
    "duplicate_email"; buyer_ID is None unless result is "created".
    """
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO buyer (first_name, last_name, date_of_birth, street_no, "
            "       street_name, city, state, zip_code, username, password_hash, "
            "       phone_number, email) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (first_name, last_name, date_of_birth, street_no, street_name,
             city, state, zip_code, username, password_hash, phone_number, email),
        )
        conn.commit()
        result, new_id = "created", cursor.lastrowid
    except mysql.connector.IntegrityError as error:
        # UNIQUE columns: MySQL names the one that repeated, e.g. "... for key 'buyer.email'"
        result = "duplicate_email" if "email" in str(error) else "duplicate_username"
        new_id = None
    conn.close()
    return result, new_id


def get_buyer_name(buyer_id):
    """Return "First Last" for the buyer, or None if the ID doesn't exist."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT first_name, last_name FROM buyer WHERE buyer_ID = %s",
        (buyer_id,),
    )
    row = cursor.fetchone()
    conn.close()
    if row is None:
        return None
    return f"{row[0]} {row[1]}"


def get_categories():
    """Return a list of (category_ID, name) for the filter dropdown."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT category_ID, name FROM category ORDER BY name")
    rows = cursor.fetchall()
    conn.close()
    return rows

# Browse / search

# The file name of a listing's first photo (NULL when it has none), for the item cards
COVER_PHOTO = ("(SELECT ph.filename FROM listing_photo ph WHERE ph.product_ID = l.product_ID "
               " ORDER BY ph.photo_ID LIMIT 1) AS photo")


def search_listings(keyword=None, category_id=None, sort="newest", min_price=None, max_price=None):
    """Return the items a buyer can buy (Active, quantity > 0) as dictionaries.

    min_price / max_price : only items in that price range (both optional)

    keyword     : matched against the title and the description (optional)
    category_id : only that category (optional)
    sort        : "newest", "price_low" or "price_high"

    Each row also has the average rating and the number of reviews.
    """
    sql = (
        "SELECT l.product_ID, l.title, l.price, l.`condition`, l.quantity, "
        "       l.date_posted, c.name AS category, "
        "       s.first_name AS seller_first, s.last_name AS seller_last, "
        "       AVG(r.rating) AS avg_rating, COUNT(r.review_ID) AS review_count, "
        f"      {COVER_PHOTO} "
        "FROM listing l "
        "JOIN category c ON c.category_ID = l.category_ID "
        "JOIN seller s   ON s.seller_ID = l.seller_ID "
        "LEFT JOIN review r ON r.product_ID = l.product_ID "
        "WHERE l.status = 'Active' AND l.quantity > 0 "
    )
    params = []

    if keyword:
        # %s placeholders keep it safe: the keyword is never glued into the SQL text
        sql += "AND (l.title LIKE %s OR l.description LIKE %s) "
        params += [f"%{keyword}%", f"%{keyword}%"]
    if category_id:
        sql += "AND l.category_ID = %s "
        params.append(category_id)

    if min_price is not None:
        sql += "AND l.price >= %s "
        params.append(min_price)
    if max_price is not None:
        sql += "AND l.price <= %s "
        params.append(max_price)

    sql += "GROUP BY l.product_ID "

    order_by = {
        "newest": "l.date_posted DESC, l.product_ID DESC",
        "price_low": "l.price ASC, l.product_ID",
        "price_high": "l.price DESC, l.product_ID",
    }
    sql += "ORDER BY " + order_by.get(sort, order_by["newest"])

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_item(product_id):
    """Return one listing (any status) with its category and seller, or None."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT l.product_ID, l.title, l.price, l.`condition`, l.quantity, "
        "       l.status, l.date_posted, l.description, "
        "       c.name AS category, "
        "       s.seller_ID, s.first_name AS seller_first, s.last_name AS seller_last, "
        "       s.city AS seller_city, s.state AS seller_state "
        "FROM listing l "
        "JOIN category c ON c.category_ID = l.category_ID "
        "JOIN seller s   ON s.seller_ID = l.seller_ID "
        "WHERE l.product_ID = %s",
        (product_id,),
    )
    row = cursor.fetchone()
    conn.close()
    return row


def get_item_reviews(product_id):
    """Return the reviews of one product, newest first (as dictionaries)."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT r.review_ID, r.rating, r.review_date, r.comment, r.buyer_ID, "
        "       b.first_name AS buyer_first, b.last_name AS buyer_last "
        "FROM review r "
        "JOIN buyer b ON b.buyer_ID = r.buyer_ID "
        "WHERE r.product_ID = %s "
        "ORDER BY r.review_date DESC, r.review_ID DESC",
        (product_id,),
    )
    rows = cursor.fetchall()
    conn.close()
    return rows


# A seller's public page (what any buyer may see about a seller)


def get_seller_public(seller_id):
    """Public information about a seller, or None if the ID doesn't exist.

    Only safe columns: no SSN, bank account, email, phone or street address.
    items_sold = units in orders that weren't cancelled.
    """
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT s.seller_ID, s.first_name, s.last_name, s.city, s.state, s.join_date, "
        "       (SELECT COALESCE(SUM(o.quantity), 0) FROM orders o "
        "          JOIN listing l ON l.product_ID = o.product_ID "
        "         WHERE l.seller_ID = s.seller_ID AND o.status <> 'Cancelled') AS items_sold "
        "FROM seller s WHERE s.seller_ID = %s",
        (seller_id,),
    )
    row = cursor.fetchone()
    conn.close()
    return row


def get_seller_items(seller_id):
    """The seller's items that can be bought now (Active, quantity > 0),
    newest first, with each item's own rating."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT l.product_ID, l.title, l.price, l.`condition`, l.quantity, "
        "       l.date_posted, c.name AS category, "
        "       AVG(r.rating) AS avg_rating, COUNT(r.review_ID) AS review_count, "
        f"      {COVER_PHOTO} "
        "FROM listing l "
        "JOIN category c ON c.category_ID = l.category_ID "
        "LEFT JOIN review r ON r.product_ID = l.product_ID "
        "WHERE l.seller_ID = %s AND l.status = 'Active' AND l.quantity > 0 "
        "GROUP BY l.product_ID "
        "ORDER BY l.date_posted DESC, l.product_ID DESC",
        (seller_id,),
    )
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_seller_reviews(seller_id, limit=10):
    """The newest reviews of ANY of the seller's items (sold ones too)."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT r.rating, r.review_date, r.comment, "
        "       l.product_ID, l.title, "
        "       b.first_name AS buyer_first, b.last_name AS buyer_last "
        "FROM review r "
        "JOIN listing l ON l.product_ID = r.product_ID "
        "JOIN buyer b   ON b.buyer_ID = r.buyer_ID "
        "WHERE l.seller_ID = %s "
        "ORDER BY r.review_date DESC, r.review_ID DESC "
        "LIMIT %s",
        (seller_id, limit),
    )
    rows = cursor.fetchall()
    conn.close()
    return rows


# Orders: place, pay, cancel, list


def place_order(buyer_id, product_id, quantity, method):
    """Buy an item: insert the order and its payment, and lower the stock.

    The payment is simulated as successful, so the order starts as "Paid"
    and the seller can ship it right away.

    Returns (result, order_ID). result is one of:
      "ordered", "not_found", "not_available", "not_enough"
    order_ID is None unless result is "ordered".
    """
    conn = get_connection()
    cursor = conn.cursor()
    try:
        # FOR UPDATE locks this listing row until commit, so two buyers can't
        # both buy the last item at the same time.
        cursor.execute(
            "SELECT price, quantity, status FROM listing "
            "WHERE product_ID = %s FOR UPDATE",
            (product_id,),
        )
        row = cursor.fetchone()

        if row is None:
            conn.rollback()
            return "not_found", None
        price, stock, status = row
        if status != "Active" or stock <= 0:
            conn.rollback()
            return "not_available", None
        if quantity > stock:
            conn.rollback()
            return "not_enough", None

        amount = round(float(price) * quantity, 2)
        new_stock = stock - quantity
        new_status = "Sold" if new_stock == 0 else "Active"

        # Three changes that must happen together: all or nothing.
        cursor.execute(
            "INSERT INTO orders (order_date, status, quantity, buyer_ID, product_ID) "
            "VALUES (CURDATE(), 'Paid', %s, %s, %s)",
            (quantity, buyer_id, product_id),
        )
        order_id = cursor.lastrowid
        cursor.execute(
            "INSERT INTO payment (pay_date, amount, method, status, order_ID) "
            "VALUES (CURDATE(), %s, %s, 'Completed', %s)",
            (amount, method, order_id),
        )
        cursor.execute(
            "UPDATE listing SET quantity = %s, status = %s WHERE product_ID = %s",
            (new_stock, new_status, product_id),
        )
        conn.commit()
        return "ordered", order_id
    except mysql.connector.Error:
        conn.rollback()                          
        raise
    finally:
        conn.close()


def get_my_orders(buyer_id):
    """Return every order of this buyer, newest first, as dictionaries.

    payment_* is the LATEST payment of the order (a failed try can come before it).
    Shipment fields are None when the order hasn't been shipped.
    my_review_ID is the buyer's review of that product, or None.
    """
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT o.order_ID, o.order_date, o.status, o.quantity, "
        "       l.product_ID, l.title, "
        "       s.first_name AS seller_first, s.last_name AS seller_last, "
        "       p.amount, p.method, p.status AS payment_status, "
        "       sh.carrier, sh.tracking_number, sh.ship_date, sh.delivery_date, "
        "       (SELECT MAX(r.review_ID) FROM review r "
        "         WHERE r.buyer_ID = o.buyer_ID AND r.product_ID = o.product_ID) AS my_review_ID "
        "FROM orders o "
        "JOIN listing l ON l.product_ID = o.product_ID "
        "JOIN seller s  ON s.seller_ID = l.seller_ID "
        "LEFT JOIN payment p ON p.pay_ID = "
        "     (SELECT MAX(pay_ID) FROM payment WHERE order_ID = o.order_ID) "
        "LEFT JOIN shipment sh ON sh.order_ID = o.order_ID "
        "WHERE o.buyer_ID = %s "
        "ORDER BY o.order_date DESC, o.order_ID DESC",
        (buyer_id,),
    )
    rows = cursor.fetchall()
    conn.close()
    return rows


def _lock_my_order(cursor, buyer_id, order_id):
    """(status, quantity, product_ID, latest payment amount) of the buyer's order,
    locked for update, or None if the order isn't theirs."""
    cursor.execute(
        "SELECT o.status, o.quantity, o.product_ID, "
        "       (SELECT amount FROM payment WHERE pay_ID = "
        "          (SELECT MAX(pay_ID) FROM payment WHERE order_ID = o.order_ID)) "
        "FROM orders o WHERE o.order_ID = %s AND o.buyer_ID = %s FOR UPDATE",
        (order_id, buyer_id),
    )
    return cursor.fetchone()


def pay_order(buyer_id, order_id, method):
    """Pay a Pending order: insert a new Completed payment and mark it Paid.

    Returns "paid", "not_found" or "not_pending".
    """
    conn = get_connection()
    cursor = conn.cursor()
    row = _lock_my_order(cursor, buyer_id, order_id)

    if row is None:
        result = "not_found"
    elif row[0] != "Pending":
        result = "not_pending"
    else:
        status, quantity, product_id, amount = row
        if amount is None:                      # no payment yet: price x quantity
            cursor.execute("SELECT price FROM listing WHERE product_ID = %s", (product_id,))
            amount = round(float(cursor.fetchone()[0]) * quantity, 2)
        # The old try stays in the table as Failed, the new one is Completed.
        cursor.execute(
            "UPDATE payment SET status = 'Failed' "
            "WHERE order_ID = %s AND status = 'Pending'",
            (order_id,),
        )
        cursor.execute(
            "INSERT INTO payment (pay_date, amount, method, status, order_ID) "
            "VALUES (CURDATE(), %s, %s, 'Completed', %s)",
            (amount, method, order_id),
        )
        cursor.execute(
            "UPDATE orders SET status = 'Paid' WHERE order_ID = %s",
            (order_id,),
        )
        conn.commit()
        result = "paid"

    if result != "paid":
        conn.rollback()
    conn.close()
    return result


def cancel_order(buyer_id, order_id):
    """Cancel an order that hasn't shipped yet (Pending or Paid).

    The items go back to the listing's stock (a Sold listing becomes Active
    again), a Completed payment becomes Refunded and a Pending one Failed.
    Returns "cancelled", "not_found" or "too_late".
    """
    conn = get_connection()
    cursor = conn.cursor()
    row = _lock_my_order(cursor, buyer_id, order_id)

    if row is None:
        result = "not_found"
    elif row[0] not in ("Pending", "Paid"):
        result = "too_late"
    else:
        status, quantity, product_id, amount = row
        cursor.execute(
            "UPDATE orders SET status = 'Cancelled' WHERE order_ID = %s",
            (order_id,),
        )
        cursor.execute(
            "UPDATE payment SET status = CASE status "
            "    WHEN 'Completed' THEN 'Refunded' "
            "    WHEN 'Pending'   THEN 'Failed' "
            "    ELSE status END "
            "WHERE order_ID = %s",
            (order_id,),
        )
        # Put the items back. Only a Sold listing is reopened, a Removed one stays removed.
        cursor.execute(
            "UPDATE listing SET quantity = quantity + %s, "
            "       status = IF(status = 'Sold', 'Active', status) "
            "WHERE product_ID = %s",
            (quantity, product_id),
        )
        conn.commit()
        result = "cancelled"

    if result != "cancelled":
        conn.rollback()
    conn.close()
    return result


# Reviews: insert / update / delete the buyer's own reviews


def can_review(buyer_id, product_id):
    """True if the buyer has a Delivered order of this product."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM orders "
        "WHERE buyer_ID = %s AND product_ID = %s AND status = 'Delivered'",
        (buyer_id, product_id),
    )
    count = cursor.fetchone()[0]
    conn.close()
    return count > 0


def get_my_review(buyer_id, product_id):
    """The buyer's review of this product as a dictionary, or None."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT review_ID, rating, review_date, comment FROM review "
        "WHERE buyer_ID = %s AND product_ID = %s "
        "ORDER BY review_ID DESC LIMIT 1",
        (buyer_id, product_id),
    )
    row = cursor.fetchone()
    conn.close()
    return row


def get_my_reviews(buyer_id):
    """Every review this buyer wrote, newest first, with the product title."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT r.review_ID, r.rating, r.review_date, r.comment, "
        "       l.product_ID, l.title "
        "FROM review r "
        "JOIN listing l ON l.product_ID = r.product_ID "
        "WHERE r.buyer_ID = %s "
        "ORDER BY r.review_date DESC, r.review_ID DESC",
        (buyer_id,),
    )
    rows = cursor.fetchall()
    conn.close()
    return rows


def add_review(buyer_id, product_id, rating, comment):
    """Insert a review. Returns "added", "not_delivered" or "already_reviewed"."""
    if not can_review(buyer_id, product_id):
        return "not_delivered"
    if get_my_review(buyer_id, product_id) is not None:
        return "already_reviewed"

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO review (rating, review_date, comment, buyer_ID, product_ID) "
        "VALUES (%s, CURDATE(), %s, %s, %s)",
        (rating, comment, buyer_id, product_id),
    )
    conn.commit()
    conn.close()
    return "added"


def update_review(buyer_id, review_id, rating, comment):
    """Change the rating/comment of one of the buyer's reviews (date becomes today).

    Returns "updated" or "not_found".
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE review SET rating = %s, comment = %s, review_date = CURDATE() "
        "WHERE review_ID = %s AND buyer_ID = %s",
        (rating, comment, review_id, buyer_id),
    )
    conn.commit()
    result = "updated" if cursor.rowcount > 0 else "not_found"
    conn.close()
    return result


def delete_review(buyer_id, review_id):
    """Delete one of the buyer's reviews. Returns "deleted" or "not_found"."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM review WHERE review_ID = %s AND buyer_ID = %s",
        (review_id, buyer_id),
    )
    conn.commit()
    result = "deleted" if cursor.rowcount > 0 else "not_found"
    conn.close()
    return result


def get_review_product(buyer_id, review_id):
    """product_ID of one of the buyer's reviews, or None."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT product_ID FROM review WHERE review_ID = %s AND buyer_ID = %s",
        (review_id, buyer_id),
    )
    row = cursor.fetchone()
    conn.close()
    return None if row is None else row[0]


# The buyer's own account information


def get_profile(buyer_id):
    """Return the buyer's row as a dictionary (without the password hash)."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT buyer_ID, first_name, last_name, date_of_birth, "
        "       street_no, street_name, city, state, zip_code, "
        "       username, phone_number, email, join_date "
        "FROM buyer WHERE buyer_ID = %s",
        (buyer_id,),
    )
    row = cursor.fetchone()
    conn.close()
    return row


def get_order_summary(buyer_id):
    """Return (number of orders that weren't cancelled, total money spent)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT COUNT(DISTINCT o.order_ID), COALESCE(SUM(p.amount), 0) "
        "FROM orders o "
        "LEFT JOIN payment p ON p.order_ID = o.order_ID AND p.status = 'Completed' "
        "WHERE o.buyer_ID = %s AND o.status <> 'Cancelled'",
        (buyer_id,),
    )
    count, total = cursor.fetchone()
    conn.close()
    return count, float(total)


def update_profile(buyer_id, first_name, last_name, username, email, phone_number,
                   street_no, street_name, city, state, zip_code):
    """Update the buyer's editable information.

    Returns "updated", "duplicate_username" or "duplicate_email".
    """
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE buyer SET first_name = %s, last_name = %s, username = %s, "
            "       email = %s, phone_number = %s, street_no = %s, street_name = %s, "
            "       city = %s, state = %s, zip_code = %s "
            "WHERE buyer_ID = %s",
            (first_name, last_name, username, email, phone_number, street_no,
             street_name, city, state, zip_code, buyer_id),
        )
        conn.commit()
        result = "updated"
    except mysql.connector.IntegrityError as error:
        # UNIQUE columns: MySQL says which one, e.g. "... for key 'buyer.email'"
        result = "duplicate_email" if "email" in str(error) else "duplicate_username"
    conn.close()
    return result


def change_password(buyer_id, current_password, new_password):
    """Change the password if the current one is right. Returns True or False."""
    if not check_login(buyer_id, current_password):
        return False
    new_hash = hashlib.sha256(new_password.encode()).hexdigest()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE buyer SET password_hash = %s WHERE buyer_ID = %s",
        (new_hash, buyer_id),
    )
    conn.commit()
    conn.close()
    return True