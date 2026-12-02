"""Administrator pages: dashboard, orders, listings, categories and accounts.

Every page needs the admin to be signed in (see protect() below), and every
form sends a hidden token so another website can't submit it for the admin.
"""
import hmac
import secrets
from datetime import date

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from mysql.connector import Error

import admin_db
import config

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.before_request
def protect():
    session.setdefault("admin_token", secrets.token_urlsafe(32))
    if request.endpoint != "admin.login" and not session.get("admin_id"):
        return redirect(url_for("admin.login"))
    if request.method == "POST" and request.form.get("token") != session["admin_token"]:
        abort(400)


@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("admin_id"):
        return redirect(url_for("admin.dashboard"))
    admins = admin_db.list_admins()
    if request.method == "POST":
        password = getattr(config, "ADMIN_PASSWORD", "")
        chosen = admin_db.get_admin(request.form.get("admin_id", type=int) or 0)
        if not password:
            flash("Set ADMIN_PASSWORD in app/config.py first.", "error")
        elif chosen is None:
            flash("Choose who you are.", "error")
        elif hmac.compare_digest(password.encode(), request.form.get("password", "").encode()):
            session["admin_id"] = chosen["admin_ID"]      # every change is logged under this admin
            return redirect(url_for("admin.dashboard"))
        else:
            flash("Incorrect password.", "error")
    return render_template("admin/login.html", admins=admins)


@admin_bp.get("/logout")
def logout():
    session.pop("admin_id", None)
    session.pop("admin_token", None)
    return redirect(url_for("home"))


ORDER_STATUSES = ["Pending", "Paid", "Shipped", "Delivered", "Cancelled"]
LISTING_STATUSES = ["Active", "Sold", "Removed"]
DB_ERRORS = {1062: "That name already exists.",
             1451: "This record is still used by other records, so it can't be deleted."}


@admin_bp.context_processor
def side_counts():
    """Numbers next to the links in the admin side menu."""
    if not session.get("admin_id") or request.endpoint == "admin.login":
        return {}
    return {"side": admin_db.counts(), "me": admin_db.get_admin(session["admin_id"])}


def me():
    """The admin_ID of the admin who is signed in (saved at login)."""
    return session["admin_id"]


def run(action, success_message):
    """Run a database change and show a green or red message."""
    try:
        result = action()
        flash(success_message(result) if callable(success_message) else success_message, "success")
        return True
    except ValueError as error:
        flash(str(error), "error")
    except Error as error:
        flash(DB_ERRORS.get(error.errno, "The database change failed. Try again."), "error")
    return False


# ---------- Dashboard ----------

@admin_bp.get("/")
def dashboard():
    return render_template("admin/dashboard.html", page="dashboard", now=date.today(), **admin_db.overview())


# ---------- Orders ----------

@admin_bp.get("/orders")
def orders():
    status = request.args.get("status") if request.args.get("status") in ORDER_STATUSES else None
    search = request.args.get("q", "").strip()
    return render_template("admin/orders.html", page="orders", statuses=ORDER_STATUSES,
                           status=status, search=search,
                           orders=admin_db.list_orders(status, search or None))


@admin_bp.get("/orders/<int:order_id>")
def order(order_id):
    found = admin_db.order_full(order_id)
    if found is None:
        flash(f"Order #{order_id} was not found.", "error")
        return redirect(url_for("admin.orders"))
    return render_template("admin/order.html", page="orders", o=found,
                           history=admin_db.actions_for("order_ID", order_id))


@admin_bp.post("/orders/<int:order_id>/cancel")
def cancel_order(order_id):
    def message(refunded):
        if refunded:
            return f"Order #{order_id} cancelled and ${refunded:,.2f} refunded. The items are back in stock."
        return f"Order #{order_id} cancelled. Nothing had been paid, and the items are back in stock."
    run(lambda: admin_db.cancel_order(me(), order_id), message)
    return redirect(url_for("admin.order", order_id=order_id))


# ---------- Listings ----------

@admin_bp.get("/listings")
def listings():
    status = request.args.get("status") if request.args.get("status") in LISTING_STATUSES else None
    category_id = request.args.get("category", type=int)
    search = request.args.get("q", "").strip()
    return render_template("admin/listings.html", page="listings", statuses=LISTING_STATUSES,
                           status=status, category_id=category_id, search=search,
                           categories=admin_db.list_categories(),
                           listings=admin_db.list_listings(status, category_id, search or None))


@admin_bp.get("/listings/<int:product_id>")
def listing(product_id):
    found = admin_db.listing_full(product_id)
    if found is None:
        flash(f"Listing #{product_id} was not found.", "error")
        return redirect(url_for("admin.listings"))
    return render_template("admin/listing.html", page="listings", l=found,
                           history=admin_db.actions_for("product_ID", product_id))


@admin_bp.post("/listings/<int:product_id>/remove")
def remove_listing(product_id):
    run(lambda: admin_db.remove_listing(me(), product_id),
        f"Listing #{product_id} removed. Buyers can't see or buy it anymore.")
    return redirect(url_for("admin.listing", product_id=product_id))


@admin_bp.post("/listings/<int:product_id>/restore")
def restore_listing(product_id):
    run(lambda: admin_db.restore_listing(me(), product_id), f"Listing #{product_id} is back in the shop.")
    return redirect(url_for("admin.listing", product_id=product_id))


# ---------- Categories ----------

@admin_bp.get("/categories")
def categories():
    return render_template("admin/categories.html", page="categories",
                           categories=admin_db.list_categories(), sales=admin_db.sales_by_category(),
                           history=admin_db.list_actions(kind="categories", limit=10))


@admin_bp.post("/categories")
def change_category():
    action = request.form.get("action")
    category_id = request.form.get("id", type=int)
    name = request.form.get("name", "").strip()
    messages = {"add": f'Category "{name}" added.',
                "rename": f'Category renamed to "{name}".',
                "delete": "Category deleted."}
    run(lambda: admin_db.change_category(me(), action, category_id, name),
        messages.get(action, "Done."))
    return redirect(url_for("admin.categories"))


# ---------- Accounts ----------

@admin_bp.get("/accounts")
def accounts():
    role = "seller" if request.args.get("role") == "seller" else "buyer"
    search = request.args.get("q", "").strip()
    return render_template("admin/accounts.html", page="accounts", role=role, search=search,
                           people=admin_db.list_accounts(role, search or None))


@admin_bp.get("/<any(buyer, seller):role>s/<int:account_id>")
def account(role, account_id):
    person = admin_db.account_full(role, account_id)
    if person is None:
        flash(f"{role.capitalize()} #{account_id} was not found.", "error")
        return redirect(url_for("admin.accounts", role=role))
    return render_template("admin/account.html", page="accounts", role=role, p=person)


@admin_bp.post("/<any(buyer, seller):role>s/<int:account_id>/delete")
def delete_account(role, account_id):
    if run(lambda: admin_db.delete_account(me(), role, account_id),
           f"{role.capitalize()} account #{account_id} deleted."):
        return redirect(url_for("admin.accounts", role=role))
    return redirect(url_for("admin.account", role=role, account_id=account_id))


# ---------- Activity (admin_action log) ----------

@admin_bp.get("/activity")
def activity():
    admin_id = request.args.get("admin", type=int)
    kind = request.args.get("kind") if request.args.get("kind") in ("orders", "listings", "categories") else None
    return render_template("admin/activity.html", page="activity", admin_filter=admin_id, kind=kind,
                           admins=admin_db.admin_summary(),
                           actions=admin_db.list_actions(admin_id, kind))
