"""Data layer for sellers: only talks to MySQL.

No input() and no print() in this file. Every function receives what it
needs as parameters and gives the result back with return, so both the
CLI (seller_ui.py) and the web page (seller_gui.py) can use it.
"""
import mysql.connector
from db import get_connection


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


def get_price(seller_id, product_id):
    """Return the current price as a float, or None if not found / not theirs."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT price FROM listing WHERE product_ID = %s AND seller_ID = %s",
        (product_id, seller_id),
    )
    row = cursor.fetchone()
    conn.close()
    if row is None:
        return None
    return float(row[0])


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
