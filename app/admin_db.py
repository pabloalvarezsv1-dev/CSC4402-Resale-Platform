"""Database operations for the administrator dashboard."""
from contextlib import contextmanager

from db import get_connection
from photo_db import get_filenames
from photos import remove_files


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


def log_action(cursor, admin_id, action, order_id=None, product_id=None, category_id=None):
    """Save one line in admin_action, inside the same transaction as the change
    it describes (so either both are saved or neither is)."""
    cursor.execute(
        "INSERT INTO admin_action (action, admin_ID, order_ID, product_ID, category_ID) "
        "VALUES (%s, %s, %s, %s, %s)",
        (action, admin_id, order_id, product_id, category_id))


def change_category(admin_id, action, category_id, name):
    with transaction() as cursor:
        if action in ("add", "rename") and not 1 <= len(name) <= 50:
            raise ValueError("Enter a category name between 1 and 50 characters.")
        if action == "add":
            cursor.execute("INSERT INTO category (name) VALUES (%s)", (name,))
            log_action(cursor, admin_id, f'Added category "{name}"', category_id=cursor.lastrowid)
            return
        cursor.execute("SELECT name FROM category WHERE category_ID=%s FOR UPDATE", (category_id,))
        old = cursor.fetchone()
        if old is None:
            raise ValueError("Category not found.")
        if action == "rename":
            cursor.execute("UPDATE category SET name=%s WHERE category_ID=%s", (name, category_id))
            log_action(cursor, admin_id, f'Renamed category "{old["name"]}" to "{name}"',
                       category_id=category_id)
        elif action == "delete":
            # log first: after the DELETE, ON DELETE SET NULL empties category_ID but the text stays
            log_action(cursor, admin_id, f'Deleted category "{old["name"]}"', category_id=category_id)
            cursor.execute("DELETE FROM category WHERE category_ID=%s", (category_id,))
        else:
            raise ValueError("Choose a category action.")


def remove_listing(admin_id, product_id):
    with transaction() as cursor:
        cursor.execute("UPDATE listing SET status='Removed' WHERE product_ID=%s AND status <> 'Removed'", (product_id,))
        if not cursor.rowcount:
            raise ValueError("Listing is missing or already removed.")
        log_action(cursor, admin_id, f"Removed listing #{product_id} from the shop", product_id=product_id)


def delete_account(admin_id, role, account_id):
    if role not in ("buyer", "seller"):
        raise ValueError("Choose a buyer or seller.")
    photo_files = get_filenames(seller_id=account_id) if role == "seller" else []
    with transaction() as cursor:
        cursor.execute(f"SELECT {role}_ID, first_name, last_name FROM {role} WHERE {role}_ID=%s FOR UPDATE",
                       (account_id,))
        person = cursor.fetchone()
        if not person:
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
        log_action(cursor, admin_id,
                   f"Deleted {role} account #{account_id} ({person['first_name']} {person['last_name']})")
    remove_files(photo_files)       # only reached when the delete was committed


# ---------- Small helpers ----------

def _rows(sql, params=()):
    """Run a SELECT and return every row as a dictionary."""
    with transaction() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()


def _one(sql, params=()):
    """Run a SELECT and return the first row (or None)."""
    rows = _rows(sql, params)
    return rows[0] if rows else None


# The latest payment of each order (an order can have a failed try before it).
LATEST_PAYMENT = "p.pay_ID = (SELECT MAX(pay_ID) FROM payment WHERE order_ID = o.order_ID)"

# One row per order with everything the admin pages show about it.
ORDER_ROW = f"""
    SELECT o.order_ID, o.order_date, o.status, o.quantity,
           DATEDIFF(CURRENT_DATE, o.order_date) AS days_old,
           l.product_ID, l.title, l.price,
           b.buyer_ID, CONCAT(b.first_name, ' ', b.last_name) AS buyer,
           s.seller_ID, CONCAT(s.first_name, ' ', s.last_name) AS seller,
           p.amount, p.method, p.status AS payment_status
    FROM orders o
    JOIN listing l ON l.product_ID = o.product_ID
    JOIN buyer b   ON b.buyer_ID = o.buyer_ID
    JOIN seller s  ON s.seller_ID = l.seller_ID
    LEFT JOIN payment p ON {LATEST_PAYMENT}
"""

# Money that really came in: completed payments of orders that weren't cancelled.
PAID = "p.status = 'Completed' AND o.status <> 'Cancelled'"


# ---------- Dashboard ----------

def overview():
    """Numbers, to-do items and charts for the dashboard page."""
    money = _one(f"""
        SELECT COALESCE(SUM(p.amount), 0) AS revenue,
               COALESCE(SUM(IF(p.pay_date >= CURRENT_DATE - INTERVAL 30 DAY, p.amount, 0)), 0) AS last_30,
               COALESCE(SUM(IF(p.pay_date <  CURRENT_DATE - INTERVAL 30 DAY
                           AND p.pay_date >= CURRENT_DATE - INTERVAL 60 DAY, p.amount, 0)), 0) AS prev_30,
               COUNT(*) AS payments
        FROM payment p JOIN orders o USING (order_ID) WHERE {PAID}""")
    refunded = _one("SELECT COUNT(*) AS n, COALESCE(SUM(amount), 0) AS total FROM payment WHERE status = 'Refunded'")
    by_status = {r["status"]: r["n"] for r in _rows("SELECT status, COUNT(*) AS n FROM orders GROUP BY status")}
    listings = {r["status"]: r["n"] for r in _rows("SELECT status, COUNT(*) AS n FROM listing GROUP BY status")}
    people = _one("""
        SELECT (SELECT COUNT(*) FROM buyer)  AS buyers,
               (SELECT COUNT(*) FROM seller) AS sellers,
               (SELECT COUNT(*) FROM buyer  WHERE join_date >= CURRENT_DATE - INTERVAL 30 DAY) AS new_buyers,
               (SELECT COUNT(*) FROM seller WHERE join_date >= CURRENT_DATE - INTERVAL 30 DAY) AS new_sellers""")

    # Things that need someone to look at them
    late_shipping = _rows(ORDER_ROW + """
        WHERE o.status = 'Paid' AND o.order_date <= CURRENT_DATE - INTERVAL 3 DAY
        ORDER BY o.order_date LIMIT 6""")
    late_count = _one("SELECT COUNT(*) AS n FROM orders WHERE status = 'Paid' "
                      "AND order_date <= CURRENT_DATE - INTERVAL 3 DAY")["n"]
    unpaid = _rows(ORDER_ROW + " WHERE o.status = 'Pending' ORDER BY o.order_date LIMIT 6")
    stuck = _one("""SELECT COUNT(*) AS n FROM orders o JOIN shipment s USING (order_ID)
                    WHERE o.status = 'Shipped' AND s.delivery_date IS NULL
                      AND s.ship_date <= CURRENT_DATE - INTERVAL 14 DAY""")["n"]
    empty_categories = _rows("""
        SELECT c.category_ID, c.name FROM category c
        WHERE NOT EXISTS (SELECT 1 FROM listing l WHERE l.category_ID = c.category_ID AND l.status = 'Active')
        ORDER BY c.name""")

    return {
        "money": money, "refunded": refunded, "by_status": by_status, "listing_status": listings,
        "people": people, "late_shipping": late_shipping, "late_count": late_count,
        "unpaid": unpaid, "stuck": stuck, "empty_categories": empty_categories,
        "recent": _rows(ORDER_ROW + " ORDER BY o.order_date DESC, o.order_ID DESC LIMIT 8"),
        "activity": list_actions(limit=6),
        "sales": sales_by_category(),
        "leaders": _rows(f"""
            SELECT s.seller_ID, CONCAT(s.first_name, ' ', s.last_name) AS name, s.username,
                   SUM(p.amount) AS revenue, COUNT(*) AS orders
            FROM seller s JOIN listing l USING (seller_ID) JOIN orders o USING (product_ID)
            JOIN payment p USING (order_ID) WHERE {PAID}
            GROUP BY s.seller_ID, s.first_name, s.last_name, s.username
            ORDER BY revenue DESC LIMIT 5"""),
    }


def sales_by_category():
    return _rows(f"""
        SELECT c.category_ID, c.name, SUM(p.amount) AS revenue, COUNT(*) AS orders
        FROM category c JOIN listing l USING (category_ID) JOIN orders o USING (product_ID)
        JOIN payment p USING (order_ID) WHERE {PAID}
        GROUP BY c.category_ID, c.name ORDER BY revenue DESC, c.name""")


def counts():
    """Small numbers for the side menu."""
    return _one("""
        SELECT (SELECT COUNT(*) FROM orders WHERE status IN ('Pending', 'Paid')) AS open_orders,
               (SELECT COUNT(*) FROM listing WHERE status = 'Active') AS active_listings,
               (SELECT COUNT(*) FROM category) AS categories,
               (SELECT COUNT(*) FROM buyer) + (SELECT COUNT(*) FROM seller) AS accounts,
               (SELECT COUNT(*) FROM admin_action) AS actions""")


# ---------- Orders ----------

def list_orders(status=None, search=None):
    sql, params = ORDER_ROW + " WHERE 1 = 1", []
    if status:
        sql += " AND o.status = %s"
        params.append(status)
    if search:
        like = f"%{search}%"
        sql += (" AND (o.order_ID = %s OR l.title LIKE %s"
                "      OR CONCAT(b.first_name, ' ', b.last_name) LIKE %s"
                "      OR CONCAT(s.first_name, ' ', s.last_name) LIKE %s)")
        params += [search if search.isdigit() else -1, like, like, like]
    sql += " ORDER BY o.order_date DESC, o.order_ID DESC"
    return _rows(sql, params)


def order_full(order_id):
    """One order with its listing, buyer, seller, every payment, shipment and review."""
    order = _one(ORDER_ROW + " WHERE o.order_ID = %s", (order_id,))
    if order is None:
        return None
    order["listing"] = _one("""
        SELECT l.*, c.name AS category FROM listing l JOIN category c USING (category_ID)
        WHERE l.product_ID = %s""", (order["product_ID"],))
    order["buyer_info"] = _one("""
        SELECT buyer_ID, first_name, last_name, username, email, phone_number,
               street_no, street_name, city, state, zip_code, join_date,
               (SELECT COUNT(*) FROM orders WHERE buyer_ID = b.buyer_ID) AS orders
        FROM buyer b WHERE buyer_ID = %s""", (order["buyer_ID"],))
    order["seller_info"] = _one("""
        SELECT seller_ID, first_name, last_name, username, email, phone_number,
               city, state, join_date,
               (SELECT COUNT(*) FROM listing WHERE seller_ID = s.seller_ID) AS listings,
               (SELECT AVG(r.rating) FROM review r JOIN listing l USING (product_ID)
                 WHERE l.seller_ID = s.seller_ID) AS rating
        FROM seller s WHERE seller_ID = %s""", (order["seller_ID"],))
    order["payments"] = _rows("SELECT * FROM payment WHERE order_ID = %s ORDER BY pay_ID", (order_id,))
    order["shipments"] = _rows("SELECT * FROM shipment WHERE order_ID = %s ORDER BY ship_ID", (order_id,))
    order["review"] = _one("SELECT * FROM review WHERE buyer_ID = %s AND product_ID = %s",
                           (order["buyer_ID"], order["product_ID"]))
    return order


def cancel_order(admin_id, order_id):
    """Cancel an order that hasn't shipped (Pending or Paid), same rules as a buyer cancel:
    a Completed payment becomes Refunded, a Pending one Failed, and the items go back
    in stock (a Sold listing becomes Active; a Removed one stays removed).
    Returns the amount refunded."""
    with transaction() as cursor:
        cursor.execute("SELECT status, quantity, product_ID FROM orders WHERE order_ID = %s FOR UPDATE",
                       (order_id,))
        order = cursor.fetchone()
        if order is None:
            raise ValueError(f"Order #{order_id} was not found.")
        if order["status"] not in ("Pending", "Paid"):
            raise ValueError(f"Order #{order_id} is {order['status'].lower()}: "
                             "only orders that haven't shipped can be cancelled.")
        cursor.execute("SELECT COALESCE(SUM(amount), 0) AS total FROM payment "
                       "WHERE order_ID = %s AND status = 'Completed'", (order_id,))
        refunded = cursor.fetchone()["total"]
        cursor.execute("UPDATE orders SET status = 'Cancelled' WHERE order_ID = %s", (order_id,))
        cursor.execute("""UPDATE payment SET status = CASE status
                              WHEN 'Completed' THEN 'Refunded' WHEN 'Pending' THEN 'Failed'
                              ELSE status END
                          WHERE order_ID = %s""", (order_id,))
        cursor.execute("""UPDATE listing SET quantity = quantity + %s,
                                 status = IF(status = 'Sold', 'Active', status)
                          WHERE product_ID = %s""", (order["quantity"], order["product_ID"]))
        text = (f"Cancelled order #{order_id} and refunded ${refunded:.2f}" if refunded
                else f"Cancelled unpaid order #{order_id}")
        log_action(cursor, admin_id, text, order_id=order_id, product_id=order["product_ID"])
        return refunded


# ---------- Listings ----------

LISTING_ROW = """
    SELECT l.product_ID, l.title, l.price, l.`condition`, l.quantity, l.status, l.date_posted,
           c.category_ID, c.name AS category,
           s.seller_ID, CONCAT(s.first_name, ' ', s.last_name) AS seller,
           (SELECT COUNT(*) FROM orders o WHERE o.product_ID = l.product_ID) AS orders,
           (SELECT AVG(rating) FROM review r WHERE r.product_ID = l.product_ID) AS rating,
           (SELECT COUNT(*) FROM review r WHERE r.product_ID = l.product_ID) AS reviews
    FROM listing l JOIN category c USING (category_ID) JOIN seller s USING (seller_ID)
"""


def list_listings(status=None, category_id=None, search=None):
    sql, params = LISTING_ROW + " WHERE 1 = 1", []
    if status:
        sql += " AND l.status = %s"
        params.append(status)
    if category_id:
        sql += " AND l.category_ID = %s"
        params.append(category_id)
    if search:
        like = f"%{search}%"
        sql += " AND (l.product_ID = %s OR l.title LIKE %s OR CONCAT(s.first_name, ' ', s.last_name) LIKE %s)"
        params += [search if search.isdigit() else -1, like, like]
    return _rows(sql + " ORDER BY l.date_posted DESC, l.product_ID DESC", params)


def listing_full(product_id):
    listing = _one(LISTING_ROW.replace("SELECT l.product_ID,", "SELECT l.description, l.product_ID,")
                   + " WHERE l.product_ID = %s", (product_id,))
    if listing is None:
        return None
    listing["reviews"] = _rows("""
        SELECT r.*, CONCAT(b.first_name, ' ', b.last_name) AS buyer
        FROM review r JOIN buyer b USING (buyer_ID) WHERE r.product_ID = %s
        ORDER BY r.review_date DESC""", (product_id,))
    listing["order_rows"] = _rows(ORDER_ROW + " WHERE o.product_ID = %s ORDER BY o.order_date DESC", (product_id,))
    listing["photos"] = _rows("SELECT photo_ID, filename FROM listing_photo WHERE product_ID = %s "
                              "ORDER BY photo_ID", (product_id,))
    return listing


def restore_listing(admin_id, product_id):
    """Put a removed listing back in the shop (Sold if nothing is left in stock)."""
    with transaction() as cursor:
        cursor.execute("""UPDATE listing SET status = IF(quantity > 0, 'Active', 'Sold')
                          WHERE product_ID = %s AND status = 'Removed'""", (product_id,))
        if not cursor.rowcount:
            raise ValueError("Only removed listings can be restored.")
        log_action(cursor, admin_id, f"Put listing #{product_id} back in the shop", product_id=product_id)


# ---------- Categories ----------

def list_categories():
    return _rows(f"""
        SELECT c.category_ID, c.name,
               (SELECT COUNT(*) FROM listing l WHERE l.category_ID = c.category_ID) AS listings,
               (SELECT COUNT(*) FROM listing l WHERE l.category_ID = c.category_ID AND l.status = 'Active') AS active,
               (SELECT COALESCE(SUM(p.amount), 0) FROM listing l JOIN orders o USING (product_ID)
                  JOIN payment p USING (order_ID) WHERE l.category_ID = c.category_ID AND {PAID}) AS revenue
        FROM category c ORDER BY c.name""")


# ---------- Accounts ----------

def list_accounts(role, search=None):
    if role == "buyer":
        sql = f"""
            SELECT b.buyer_ID AS id, b.first_name, b.last_name, b.username, b.email,
                   b.city, b.state, b.join_date,
                   (SELECT COUNT(*) FROM orders o WHERE o.buyer_ID = b.buyer_ID) AS orders,
                   (SELECT COALESCE(SUM(p.amount), 0) FROM orders o JOIN payment p USING (order_ID)
                     WHERE o.buyer_ID = b.buyer_ID AND {PAID}) AS money
            FROM buyer b WHERE 1 = 1"""
        alias = "b"
    else:
        sql = f"""
            SELECT s.seller_ID AS id, s.first_name, s.last_name, s.username, s.email,
                   s.city, s.state, s.join_date,
                   (SELECT COUNT(*) FROM listing l WHERE l.seller_ID = s.seller_ID) AS listings,
                   (SELECT COUNT(*) FROM orders o JOIN listing l USING (product_ID)
                     WHERE l.seller_ID = s.seller_ID) AS orders,
                   (SELECT COALESCE(SUM(p.amount), 0) FROM listing l JOIN orders o USING (product_ID)
                     JOIN payment p USING (order_ID) WHERE l.seller_ID = s.seller_ID AND {PAID}) AS money,
                   (SELECT AVG(r.rating) FROM review r JOIN listing l USING (product_ID)
                     WHERE l.seller_ID = s.seller_ID) AS rating
            FROM seller s WHERE 1 = 1"""
        alias = "s"
    params = []
    if search:
        like = f"%{search}%"
        sql += (f" AND ({alias}.{role}_ID = %s OR {alias}.username LIKE %s OR {alias}.email LIKE %s"
                f"      OR CONCAT({alias}.first_name, ' ', {alias}.last_name) LIKE %s)")
        params = [search if search.isdigit() else -1, like, like, like]
    return _rows(sql + f" ORDER BY {alias}.last_name, {alias}.first_name", params)


def account_full(role, account_id):
    """Profile (without SSN or bank numbers) plus the account's orders, listings and reviews."""
    if role == "buyer":
        person = _one("""SELECT buyer_ID AS id, first_name, last_name, username, email, phone_number,
                                street_no, street_name, city, state, zip_code, join_date, date_of_birth
                         FROM buyer WHERE buyer_ID = %s""", (account_id,))
        if person is None:
            return None
        person["order_rows"] = _rows(ORDER_ROW + " WHERE o.buyer_ID = %s ORDER BY o.order_date DESC", (account_id,))
        person["reviews"] = _rows("""
            SELECT r.*, l.title FROM review r JOIN listing l USING (product_ID)
            WHERE r.buyer_ID = %s ORDER BY r.review_date DESC""", (account_id,))
        person["listing_rows"] = []
    else:
        person = _one("""SELECT seller_ID AS id, first_name, last_name, username, email, phone_number,
                                street_no, street_name, city, state, zip_code, join_date, date_of_birth,
                                RIGHT(SSN, 4) AS ssn_last4, RIGHT(bank_account_no, 4) AS bank_last4
                         FROM seller WHERE seller_ID = %s""", (account_id,))
        if person is None:
            return None
        person["order_rows"] = _rows(ORDER_ROW + " WHERE s.seller_ID = %s ORDER BY o.order_date DESC", (account_id,))
        person["listing_rows"] = _rows(LISTING_ROW + " WHERE l.seller_ID = %s ORDER BY l.date_posted DESC",
                                       (account_id,))
        person["reviews"] = _rows("""
            SELECT r.*, l.title FROM review r JOIN listing l USING (product_ID)
            WHERE l.seller_ID = %s ORDER BY r.review_date DESC""", (account_id,))
    person["paid_total"] = sum(o["amount"] or 0 for o in person["order_rows"]
                               if o["payment_status"] == "Completed" and o["status"] != "Cancelled")
    return person


# ---------- Admins and their activity (admin, admin_action) ----------

def list_admins():
    return _rows("SELECT admin_ID, name, role FROM admin ORDER BY admin_ID")


def get_admin(admin_id):
    return _one("SELECT admin_ID, name, role FROM admin WHERE admin_ID = %s", (admin_id,))


ACTION_ROW = """
    SELECT a.action_ID, a.action, a.action_date, a.order_ID, a.product_ID, a.category_ID,
           ad.admin_ID, ad.name AS admin_name, ad.role
    FROM admin_action a JOIN admin ad USING (admin_ID)
"""


def list_actions(admin_id=None, kind=None, limit=None):
    """The activity log, newest first. kind: "orders", "listings" or "categories"."""
    sql, params = ACTION_ROW + " WHERE 1 = 1", []
    if admin_id:
        sql += " AND a.admin_ID = %s"
        params.append(admin_id)
    column = {"orders": "order_ID", "listings": "product_ID", "categories": "category_ID"}.get(kind)
    if column:
        sql += f" AND a.{column} IS NOT NULL"
        if kind == "listings":
            sql += " AND a.order_ID IS NULL"        # order cancellations also name the listing
    sql += " ORDER BY a.action_date DESC, a.action_ID DESC"
    if limit:
        sql += f" LIMIT {int(limit)}"
    return _rows(sql, params)


def actions_for(column, record_id):
    """History of one order (order_ID), listing (product_ID) or category (category_ID)."""
    assert column in ("order_ID", "product_ID", "category_ID")
    return _rows(ACTION_ROW + f" WHERE a.{column} = %s ORDER BY a.action_date DESC, a.action_ID DESC",
                 (record_id,))


def admin_summary():
    """Each admin with how many actions they made and when the last one was."""
    return _rows("""
        SELECT ad.admin_ID, ad.name, ad.role, COUNT(a.action_ID) AS actions,
               MAX(a.action_date) AS last_action
        FROM admin ad LEFT JOIN admin_action a USING (admin_ID)
        GROUP BY ad.admin_ID, ad.name, ad.role ORDER BY ad.admin_ID""")
