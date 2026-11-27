"""Database operations for the administrator dashboard."""
from contextlib import contextmanager

from db import get_connection


@contextmanager
def transaction():
    with get_connection() as connection:
        try:
            with connection.cursor(dictionary=True) as cursor:
                yield cursor
            connection.commit()
        except Exception:
            connection.rollback()
            raise


def dashboard():
    queries = {
        "categories": "SELECT category_ID, name FROM category ORDER BY name",
        "payments": """SELECT p.pay_ID, p.order_ID, p.amount FROM payment p JOIN orders o USING (order_ID)
                       WHERE p.status='Completed' AND o.status='Paid' ORDER BY p.pay_ID DESC""",
        "listings": """SELECT product_ID, title, l.status, s.username AS seller, c.name AS category
                       FROM listing l JOIN seller s USING (seller_ID) JOIN category c USING (category_ID)
                       WHERE l.status <> 'Removed' ORDER BY product_ID DESC""",
        "buyers": "SELECT buyer_ID, username FROM buyer ORDER BY username",
        "sellers": "SELECT seller_ID, username FROM seller ORDER BY username",
        "sales": """SELECT c.name, SUM(p.amount) AS revenue FROM category c
                    JOIN listing l USING (category_ID) JOIN orders o USING (product_ID)
                    JOIN payment p USING (order_ID) WHERE p.status='Completed' AND o.status <> 'Cancelled'
                    GROUP BY c.category_ID, c.name ORDER BY revenue DESC, c.name""",
        "leaders": """SELECT s.username, SUM(p.amount) AS revenue FROM seller s
                      JOIN listing l USING (seller_ID) JOIN orders o USING (product_ID)
                      JOIN payment p USING (order_ID) WHERE p.status='Completed' AND o.status <> 'Cancelled'
                      GROUP BY s.seller_ID, s.username ORDER BY revenue DESC, s.username LIMIT 5""",
    }
    with transaction() as cursor:
        result = {}
        for key, query in queries.items():
            cursor.execute(query)
            result[key] = cursor.fetchall()
        return result


def order_details(order_id):
    with transaction() as cursor:
        cursor.execute("""SELECT o.order_ID, o.status, o.quantity, l.title, b.username AS buyer,
                                 s.username AS seller, c.name AS category
                          FROM orders o JOIN listing l USING (product_ID) JOIN buyer b USING (buyer_ID)
                          JOIN seller s USING (seller_ID) JOIN category c USING (category_ID)
                          WHERE o.order_ID=%s""", (order_id,))
        order = cursor.fetchone()
        if order:
            cursor.execute("SELECT pay_ID, amount, status FROM payment WHERE order_ID=%s ORDER BY pay_ID", (order_id,))
            order["payments"] = cursor.fetchall()
            cursor.execute("""SELECT carrier, tracking_number, delivery_date FROM shipment
                              WHERE order_ID=%s ORDER BY ship_ID""", (order_id,))
            order["shipments"] = cursor.fetchall()
        return order


def change_category(action, category_id, name):
    with transaction() as cursor:
        if action in ("add", "rename") and not 1 <= len(name) <= 50:
            raise ValueError("Enter a category name between 1 and 50 characters.")
        if action == "add":
            cursor.execute("INSERT INTO category (name) VALUES (%s)", (name,))
        elif action == "rename":
            cursor.execute("UPDATE category SET name=%s WHERE category_ID=%s", (name, category_id))
        elif action == "delete":
            cursor.execute("DELETE FROM category WHERE category_ID=%s", (category_id,))
        else:
            raise ValueError("Choose a category action.")
        if not cursor.rowcount:
            raise ValueError("Category not found.")


def refund(payment_id):
    """Refund a completed payment of an order that hasn't shipped yet.

    Same result as when a buyer cancels: the payment becomes Refunded, the order
    Cancelled, and the items go back to the listing's stock (a Sold listing is
    reopened; a Removed one stays removed). Returns the order_ID.
    """
    with transaction() as cursor:
        cursor.execute(
            """SELECT p.order_ID, p.status, o.status AS order_status, o.quantity, o.product_ID
               FROM payment p JOIN orders o USING (order_ID)
               WHERE p.pay_ID=%s FOR UPDATE""",
            (payment_id,),
        )
        payment = cursor.fetchone()
        if not payment or payment["status"] != "Completed":
            raise ValueError("Choose a completed payment to refund.")
        if payment["order_status"] != "Paid":
            raise ValueError(f"Order #{payment['order_ID']} is {payment['order_status']}: "
                             "only paid orders that haven't shipped can be refunded.")
        cursor.execute("UPDATE payment SET status='Refunded' WHERE pay_ID=%s", (payment_id,))
        cursor.execute("UPDATE orders SET status='Cancelled' WHERE order_ID=%s", (payment["order_ID"],))
        cursor.execute(
            """UPDATE listing SET quantity = quantity + %s,
                      status = IF(status = 'Sold', 'Active', status)
               WHERE product_ID=%s""",
            (payment["quantity"], payment["product_ID"]),
        )
        return payment["order_ID"]


def remove_listing(product_id):
    with transaction() as cursor:
        cursor.execute("UPDATE listing SET status='Removed' WHERE product_ID=%s AND status <> 'Removed'", (product_id,))
        if not cursor.rowcount:
            raise ValueError("Listing is missing or already removed.")


def delete_account(role, account_id):
    if role not in ("buyer", "seller"):
        raise ValueError("Choose a buyer or seller.")
    with transaction() as cursor:
        cursor.execute(f"SELECT {role}_ID FROM {role} WHERE {role}_ID=%s FOR UPDATE", (account_id,))
        if not cursor.fetchone():
            raise ValueError("Account not found.")
        if role == "buyer":
            cursor.execute("SELECT order_ID FROM orders WHERE buyer_ID=%s LIMIT 1", (account_id,))
        else:
            cursor.execute("""SELECT order_ID FROM orders JOIN listing USING (product_ID)
                              WHERE seller_ID=%s LIMIT 1""", (account_id,))
        if cursor.fetchone():
            raise ValueError("This account has orders and cannot be deleted.")
        if role == "buyer":
            cursor.execute("DELETE FROM review WHERE buyer_ID=%s", (account_id,))
        else:
            cursor.execute("""DELETE r FROM review r JOIN listing l USING (product_ID)
                              WHERE l.seller_ID=%s""", (account_id,))
            cursor.execute("DELETE FROM listing WHERE seller_ID=%s", (account_id,))
        cursor.execute(f"DELETE FROM {role} WHERE {role}_ID=%s", (account_id,))
