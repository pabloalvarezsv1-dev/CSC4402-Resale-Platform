import hmac
import secrets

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
    if request.method == "POST":
        password = getattr(config, "ADMIN_PASSWORD", "")
        if password and hmac.compare_digest(password.encode(), request.form.get("password", "").encode()):
            session["admin_id"] = 1
            return redirect(url_for("admin.dashboard"))
        flash("Incorrect password." if password else "Set ADMIN_PASSWORD in app/config.py first.", "error")
    return render_template("admin/login.html")


@admin_bp.get("/logout")
def logout():
    session.pop("admin_id", None)
    session.pop("admin_token", None)
    return redirect(url_for("home"))


@admin_bp.route("/", methods=["GET", "POST"])
def dashboard():
    if request.method == "POST":
        action = request.form.get("action")
        record = request.form.get("id", type=int)
        try:
            name = request.form.get("name", "").strip()
            if action in ("add", "rename", "delete"):
                admin_db.change_category(action, record, name)
                message = {
                    "add": f"Category \"{name}\" added.",
                    "rename": f"Category #{record} renamed to \"{name}\".",
                    "delete": f"Category #{record} deleted.",
                }[action]
            elif action == "refund":
                order_id = admin_db.refund(record)
                message = f"Payment #{record} refunded and order #{order_id} cancelled; the items are back in stock."
            elif action == "remove":
                admin_db.remove_listing(record)
                message = f"Listing #{record} removed from the shop."
            elif action in ("buyer", "seller"):
                admin_db.delete_account(action, record)
                message = f"{action.capitalize()} account #{record} deleted."
            else:
                raise ValueError("Choose an available action.")
            flash(message, "success")
        except ValueError as error:
            flash(str(error), "error")
        except Error as error:
            messages = {1062: "That category name already exists.", 1451: "This record is still in use and cannot be deleted."}
            flash(messages.get(error.errno, "Database change failed. Please try again."), "error")
        return redirect(url_for("admin.dashboard"))
    order = None
    if "order_id" in request.args:
        order_id = request.args.get("order_id", type=int)
        if order_id is None or not 1 <= order_id <= 2147483647:
            flash("Enter a valid positive order ID.", "error")
        else:
            order = admin_db.order_details(order_id)
            if order is None:
                flash(f"Order #{order_id} was not found.", "error")
    return render_template("admin/dashboard.html", order=order, **admin_db.dashboard())
