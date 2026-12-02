"""Resale Platform — start here.

Run from the project folder:
    python3.15 app/main.py
The browser opens http://127.0.0.1:5001 by itself.
Press Ctrl+C in the Terminal to stop the server.

This file creates the website and plugs in one Blueprint (group of pages)
per type of user:
    seller_gui.py  -> /seller/...   (done)
    buyer_gui.py   -> /buyer/...    (Task 5)
    admin_gui.py   -> /admin/...    (Task 6)
"""
import os
import secrets
import threading
import webbrowser

from flask import Flask, render_template, session, flash, redirect, request, url_for

from admin_gui import admin_bp
from seller_gui import seller_bp
from seller_db import get_seller_name
from buyer_gui import buyer_bp
from buyer_db import get_buyer_name
from photo_db import ensure_table, sample_filenames, MAX_PHOTOS
from photos import MAX_FILE_BYTES, ensure_sample_photos

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)   # signs the session cookie and flash() messages

# Biggest upload Flask accepts: every photo a listing can have, plus the form fields
app.config["MAX_CONTENT_LENGTH"] = MAX_PHOTOS * MAX_FILE_BYTES + 1024 * 1024


@app.errorhandler(413)
def upload_too_big(error):
    flash(f"That upload is too big. Each photo can be up to {MAX_FILE_BYTES // (1024 * 1024)} MB.", "error")
    return redirect(request.referrer or url_for("home"))


# Databases created before photos were added don't have the listing_photo table yet.
# Then copy the sample product photos that data.sql refers to into static/uploads/.
try:
    ensure_table()
    ensure_sample_photos(sample_filenames())
except Exception as error:                      # e.g. MySQL not running: pages will show the real error
    print("Could not check the listing photos:", error)

# ---- Plug in each group of pages ----
app.register_blueprint(admin_bp)
app.register_blueprint(seller_bp)
app.register_blueprint(buyer_bp)

# When a teammate finishes their part, they add two lines like these:
#   from buyer_gui import buyer_bp
#   app.register_blueprint(buyer_bp)


# The cards on the home page. "endpoint" is the login page of each group.
ROLES = [
    {"title": "Buyer", "endpoint": "buyer.login",
     "session_key": "buyer_id", "logout": "buyer.logout",
     "heading": "Shop",
     "text": "Browse used items from sellers, order, pay and track the shipment. "
             "Review what you bought once it arrives."},
    {"title": "Seller", "endpoint": "seller.login",
     "session_key": "seller_id", "logout": "seller.logout",
     "heading": "Sell",
     "text": "List things you no longer use, set the price, ship paid orders "
             "and read what buyers say about them."},
    {"title": "Admin", "endpoint": "admin.login",
     "session_key": "admin_id", "logout": "admin.logout",
     "heading": "Admin",
     "text": "Manage categories, refunds, listings and accounts, and see "
             "sales by category."},
]


@app.route("/")
def home():
    # A card is clickable only if its Blueprint is plugged in above.
    roles = []
    for role in ROLES:
        blueprint_name = role["endpoint"].split(".")[0]      # "seller.login" -> "seller"
        roles.append({**role, "ready": blueprint_name in app.blueprints})

    # If someone is still signed in (the session "wristband" from last time),
    # show who it is so it doesn't look like the site picked an account by itself.
    signed_in = {"admin_id": "Administrator"} if session.get("admin_id") else {}
    if session.get("seller_id") is not None:
        signed_in["seller_id"] = f"{get_seller_name(session['seller_id'])} (seller #{session['seller_id']})"

    if session.get("buyer_id") is not None:
        signed_in["buyer_id"] = f"{get_buyer_name(session['buyer_id'])} (buyer #{session['buyer_id']})"

    return render_template("home.html", roles=roles, signed_in=signed_in)


URL = "http://127.0.0.1:5001"

if __name__ == "__main__":
    # Debug mode starts the program twice (the second copy reloads the page
    # when you save a file). Open the browser only from the first copy.
    if os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        print(f"Opening {URL} in your browser...")
        threading.Timer(1.5, lambda: webbrowser.open(URL)).start()
    app.run(debug=True, port=5001)
