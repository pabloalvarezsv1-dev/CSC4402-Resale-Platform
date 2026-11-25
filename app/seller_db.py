"""Data layer for sellers: only talks to MySQL.

No input() and no print() in this file. Every function receives what it
needs as parameters and gives the result back with return, so both the
CLI (seller_ui.py) and the web page (seller_gui.py) can use it.
"""
import hashlib

import mysql.connector
from db import get_connection


def check_login(seller_id, password):
    """Return True if the password is right for this seller, otherwise False.

    The database never stores the real password, only its SHA-256 hash.
    So we hash what the user typed and compare the two hashes.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT password_hash FROM seller WHERE seller_ID = %s",
        (seller_id,),
    )
    row = cursor.fetchone()
    conn.close()
    if row is None:
        return False
    typed_hash = hashlib.sha256(password.encode()).hexdigest()
    return typed_hash == row[0]


def login_seller(login, password):
    """Check a sign-in where `login` is the seller ID or the username.

    Returns the seller_ID when the password is right, otherwise None.
    """
    login = login.strip()
    if login.isdigit():
        sql = "SELECT seller_ID, password_hash FROM seller WHERE seller_ID = %s"
    else:
        sql = "SELECT seller_ID, password_hash FROM seller WHERE username = %s"
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(sql, (login,))
    row = cursor.fetchone()
    conn.close()
    if row is None:
        return None
    typed_hash = hashlib.sha256(password.encode()).hexdigest()
    return row[0] if typed_hash == row[1] else None


def create_seller(first_name, last_name, ssn, date_of_birth, bank_account_no,
                  street_no, street_name, city, state, zip_code,
                  username, password, phone_number, email):
    """Insert a new seller account (join_date = today, from the DEFAULT).

    The password is saved only as its SHA-256 hash.
    Returns (result, seller_ID). result is one of:
      "created", "duplicate_username", "duplicate_email", "duplicate_ssn"
    seller_ID is None unless result is "created".
    """
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO seller (first_name, last_name, SSN, date_of_birth, "
            "       bank_account_no, street_no, street_name, city, state, zip_code, "
            "       username, password_hash, phone_number, email) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (first_name, last_name, ssn, date_of_birth, bank_account_no,
             street_no, street_name, city, state, zip_code,
             username, password_hash, phone_number, email),
        )
        conn.commit()
        result, new_id = "created", cursor.lastrowid
    except mysql.connector.IntegrityError as error:
        # UNIQUE columns: MySQL names the one that repeated, e.g. "... for key 'seller.email'"
        message = str(error)
        if "email" in message:
            result = "duplicate_email"
        elif "SSN" in message:
            result = "duplicate_ssn"
        else:
            result = "duplicate_username"
        new_id = None
    conn.close()
    return result, new_id


def get_seller_name(seller_id):
    """Return "First Last" for the seller, or None if the ID doesn't exist."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT first_name, last_name FROM seller WHERE seller_ID = %s",
        (seller_id,),
    )
    row = cursor.fetchone()
    conn.close()
    if row is None:
        return None
    return f"{row[0]} {row[1]}"


def get_categories():
    """Return a list of (category_ID, name) for the dropdown."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT category_ID, name FROM category ORDER BY name")
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_listings(seller_id):
    """Return the seller's listings as (product_ID, title, price, quantity, status)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT product_ID, title, price, quantity, status "
        "FROM listing WHERE seller_ID = %s ORDER BY product_ID",
        (seller_id,),
    )
    rows = cursor.fetchall()
    conn.close()
    return rows


def create_listing(seller_id, title, price, condition, quantity, description, category_id):
    """Insert a new listing and return its new product_ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO listing (title, price, `condition`, quantity, description, "
        "seller_ID, category_ID) VALUES (%s, %s, %s, %s, %s, %s, %s)",
        (title, price, condition, quantity, description, seller_id, category_id),
    )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id


def get_price_and_status(seller_id, product_id):
    """Return (price, status), e.g. (28.36, "Active"), or None if not found / not theirs."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT price, status FROM listing WHERE product_ID = %s AND seller_ID = %s",
        (product_id, seller_id),
    )
    row = cursor.fetchone()
    conn.close()
    if row is None:
        return None
    return float(row[0]), row[1]


def change_price(seller_id, product_id, new_price):
    """Update the price of one of the seller's listings."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE listing SET price = %s WHERE product_ID = %s AND seller_ID = %s",
        (new_price, product_id, seller_id),
    )
    conn.commit()
    conn.close()


def remove_listing(seller_id, product_id):
    """Delete a listing. Returns "deleted", "not_found" or "has_orders"."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "DELETE FROM listing WHERE product_ID = %s AND seller_ID = %s",
            (product_id, seller_id),
        )
        conn.commit()
        if cursor.rowcount == 0:
            result = "not_found"
        else:
            result = "deleted"
    except mysql.connector.IntegrityError:
        result = "has_orders"
    conn.close()
    return result


# ---------------------------------------------------------------------------
# Orders: sales of this seller's products
# ---------------------------------------------------------------------------
# Orders don't have a seller_ID column. We reach the seller through the
# product:  orders.product_ID -> listing.product_ID -> listing.seller_ID

def get_orders(seller_id):
    """Return every order of the seller's products, newest first.

    Each order is a dictionary, e.g. order["title"], order["payment_status"].
    payment_* is the LATEST payment of the order (a failed try can come before it).
    shipment fields are None when the order hasn't been shipped.
    """
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)        # rows as {"column": value}
    cursor.execute(
        "SELECT o.order_ID, o.order_date, o.status, o.quantity, "
        "       l.product_ID, l.title, "
        "       b.first_name AS buyer_first, b.last_name AS buyer_last, "
        "       p.amount, p.method, p.status AS payment_status, "
        "       s.carrier, s.tracking_number, s.ship_date, s.delivery_date "
        "FROM orders o "
        "JOIN listing l ON l.product_ID = o.product_ID "
        "JOIN buyer b   ON b.buyer_ID = o.buyer_ID "
        "LEFT JOIN payment p ON p.pay_ID = "
        "     (SELECT MAX(pay_ID) FROM payment WHERE order_ID = o.order_ID) "
        "LEFT JOIN shipment s ON s.order_ID = o.order_ID "
        "WHERE l.seller_ID = %s "
        "ORDER BY o.order_date DESC, o.order_ID DESC",
        (seller_id,),
    )
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_order_status(cursor, seller_id, order_id):
    """Status of an order that belongs to this seller, or None if not theirs."""
    cursor.execute(
        "SELECT o.status FROM orders o "
        "JOIN listing l ON l.product_ID = o.product_ID "
        "WHERE o.order_ID = %s AND l.seller_ID = %s",
        (order_id, seller_id),
    )
    row = cursor.fetchone()
    return None if row is None else row[0]


def ship_order(seller_id, order_id, carrier, tracking_number):
    """Create the shipment and mark the order Shipped.

    Returns "shipped", "not_found", "not_paid" or "duplicate_tracking".
    Only orders with status "Paid" can be shipped.
    """
    conn = get_connection()
    cursor = conn.cursor()
    status = get_order_status(cursor, seller_id, order_id)

    if status is None:
        result = "not_found"
    elif status != "Paid":
        result = "not_paid"
    else:
        try:
            # Two changes that must happen together: both or neither.
            cursor.execute(
                "INSERT INTO shipment (ship_date, carrier, tracking_number, order_ID) "
                "VALUES (CURDATE(), %s, %s, %s)",
                (carrier, tracking_number, order_id),
            )
            cursor.execute(
                "UPDATE orders SET status = 'Shipped' WHERE order_ID = %s",
                (order_id,),
            )
            conn.commit()
            result = "shipped"
        except mysql.connector.IntegrityError:
            conn.rollback()                      # undo the half-done change
            result = "duplicate_tracking"

    conn.close()
    return result


def mark_delivered(seller_id, order_id):
    """Set today's delivery date and mark the order Delivered.

    Returns "delivered", "not_found" or "not_shipped".
    """
    conn = get_connection()
    cursor = conn.cursor()
    status = get_order_status(cursor, seller_id, order_id)

    if status is None:
        result = "not_found"
    elif status != "Shipped":
        result = "not_shipped"
    else:
        cursor.execute(
            "UPDATE shipment SET delivery_date = CURDATE() WHERE order_ID = %s",
            (order_id,),
        )
        cursor.execute(
            "UPDATE orders SET status = 'Delivered' WHERE order_ID = %s",
            (order_id,),
        )
        conn.commit()
        result = "delivered"

    conn.close()
    return result


# ---------------------------------------------------------------------------
# Seller rating (all reviews of all their products)
# ---------------------------------------------------------------------------

def get_rating_summary(seller_id):
    """Return (average rating, number of reviews). Average is None with 0 reviews."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT AVG(r.rating), COUNT(*) FROM review r "
        "JOIN listing l ON l.product_ID = r.product_ID "
        "WHERE l.seller_ID = %s",
        (seller_id,),
    )
    avg, count = cursor.fetchone()
    conn.close()
    return (None if avg is None else round(float(avg), 1)), count


# ---------------------------------------------------------------------------
# One listing: the product page
# ---------------------------------------------------------------------------

def get_listing(seller_id, product_id):
    """Return every column of one of the seller's listings (plus the category
    name) as a dictionary, or None if not found / not theirs."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT l.product_ID, l.title, l.price, l.`condition`, l.quantity, "
        "       l.status, l.date_posted, l.description, "
        "       l.category_ID, c.name AS category "
        "FROM listing l "
        "JOIN category c ON c.category_ID = l.category_ID "
        "WHERE l.product_ID = %s AND l.seller_ID = %s",
        (product_id, seller_id),
    )
    row = cursor.fetchone()
    conn.close()
    return row


def update_listing(seller_id, product_id, title, price, condition,
                   quantity, category_id, description):
    """Update the details of one of the seller's ACTIVE listings.

    Returns "updated" or "not_active" (sold, removed, or not theirs).
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE listing SET title = %s, price = %s, `condition` = %s, "
        "       quantity = %s, category_ID = %s, description = %s "
        "WHERE product_ID = %s AND seller_ID = %s AND status = 'Active'",
        (title, price, condition, quantity, category_id, description,
         product_id, seller_id),
    )
    conn.commit()
    result = "updated" if cursor.rowcount > 0 else "not_active"
    conn.close()
    return result


def get_listing_reviews(product_id):
    """Return the reviews of one product, newest first (as dictionaries)."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT r.rating, r.review_date, r.comment, "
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


# ---------------------------------------------------------------------------
# The seller's own account information
# ---------------------------------------------------------------------------

def get_profile(seller_id):
    """Return the seller's row as a dictionary (without the password hash)."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT seller_ID, first_name, last_name, SSN, date_of_birth, "
        "       bank_account_no, street_no, street_name, city, state, zip_code, "
        "       username, phone_number, email, join_date "
        "FROM seller WHERE seller_ID = %s",
        (seller_id,),
    )
    row = cursor.fetchone()
    conn.close()
    return row


def update_profile(seller_id, first_name, last_name, username, email, phone_number,
                   street_no, street_name, city, state, zip_code, bank_account_no):
    """Update the seller's editable information.

    bank_account_no=None means "keep the current one".
    Returns "updated", "duplicate_username" or "duplicate_email".
    """
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE seller SET first_name = %s, last_name = %s, username = %s, "
            "       email = %s, phone_number = %s, street_no = %s, street_name = %s, "
            "       city = %s, state = %s, zip_code = %s, "
            "       bank_account_no = COALESCE(%s, bank_account_no) "
            "WHERE seller_ID = %s",
            (first_name, last_name, username, email, phone_number, street_no,
             street_name, city, state, zip_code, bank_account_no, seller_id),
        )
        conn.commit()
        result = "updated"
    except mysql.connector.IntegrityError as error:
        # UNIQUE columns: MySQL says which one, e.g. "... for key 'seller.email'"
        result = "duplicate_email" if "email" in str(error) else "duplicate_username"
    conn.close()
    return result


def change_password(seller_id, current_password, new_password):
    """Change the password if the current one is right. Returns True or False."""
    if not check_login(seller_id, current_password):
        return False
    new_hash = hashlib.sha256(new_password.encode()).hexdigest()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE seller SET password_hash = %s WHERE seller_ID = %s",
        (new_hash, seller_id),
    )
    conn.commit()
    conn.close()
    return True
