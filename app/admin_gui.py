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
            if action in ("add", "rename", "delete"):
                admin_db.change_category(action, record, request.form.get("name", "").strip())
            elif action == "refund":
                admin_db.refund(record)
            elif action == "remove":
                admin_db.remove_listing(record)
            elif action in ("buyer", "seller"):
                admin_db.delete_account(action, record)
            else:
                raise ValueError("Choose an available action.")
            flash("Change saved.", "success")
        except ValueError as error:
            flash(str(error), "error")
        except Error as error:
            messages = {1062: "That category name already exists.", 1451: "This record is still in use and cannot be deleted."}
            flash(messages.get(error.errno, "Database change failed. Please try again."), "error")
        return redirect(url_for("admin.dashboard"))
    return render_template("admin/dashboard.html", **admin_db.dashboard())
