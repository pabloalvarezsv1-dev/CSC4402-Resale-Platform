"""Web interface for sellers (Flask + HTML + CSS).

Run it from the project folder (or from app/):
    python3.15 app/seller_gui.py
The browser opens http://127.0.0.1:5001 by itself.
Press Ctrl+C in the Terminal to stop the server.
"""
import os
import threading
import webbrowser

from flask import Flask, render_template, request, redirect, url_for, flash

from seller_db import (
    get_seller_name,
    get_categories,
    get_listings,
    create_listing,
    get_price,
    change_price,
    remove_listing,
)

app = Flask(__name__)
app.secret_key = "csc4402-resale-platform"   # needed by flash() messages

CONDITIONS = ["New", "Like New", "Good", "Fair", "Poor"]


def to_int(text):
    """int() that returns None instead of crashing on bad input."""
    try:
        return int(text)
    except (ValueError, TypeError):
        return None


def to_price(text):
    """float() rounded to 2 decimals, or None on bad input."""
    try:
        return round(float(text), 2)
    except (ValueError, TypeError):
        return None


# ---------- Page 1: enter seller ID ----------

@app.route("/")
def login():
    return render_template("login.html")


@app.route("/enter", methods=["POST"])
def enter():
    seller_id = to_int(request.form.get("seller_id"))
    if seller_id is None or get_seller_name(seller_id) is None:
        flash("Seller ID not found.", "error")
        return redirect(url_for("login"))
    return redirect(url_for("seller_page", seller_id=seller_id))


# ---------- Page 2: the seller's dashboard ----------

@app.route("/seller/<int:seller_id>")
def seller_page(seller_id):
    name = get_seller_name(seller_id)
    if name is None:
        flash("Seller ID not found.", "error")
        return redirect(url_for("login"))
    return render_template(
        "seller.html",
        seller_id=seller_id,
        name=name,
        rows=get_listings(seller_id),
        categories=get_categories(),
        conditions=CONDITIONS,
    )


@app.route("/seller/<int:seller_id>/add", methods=["POST"])
def add(seller_id):
    title = request.form.get("title", "").strip()
    price = to_price(request.form.get("price"))
    condition = request.form.get("condition")
    quantity = to_int(request.form.get("quantity"))
    category_id = to_int(request.form.get("category_id"))
    description = request.form.get("description", "").strip()

    valid_categories = [c[0] for c in get_categories()]

    if not title:
        flash("Title is required.", "error")
    elif price is None or price <= 0:
        flash("Price must be a number greater than 0.", "error")
    elif condition not in CONDITIONS:
        flash("Choose a valid condition.", "error")
    elif quantity is None or quantity <= 0:
        flash("Quantity must be a whole number greater than 0.", "error")
    elif category_id not in valid_categories:
        flash("Choose a valid category.", "error")
    else:
        new_id = create_listing(seller_id, title, price, condition,
                                quantity, description, category_id)
        flash(f"Listing created with ID #{new_id}.", "success")

    return redirect(url_for("seller_page", seller_id=seller_id))


@app.route("/seller/<int:seller_id>/price/<int:product_id>", methods=["POST"])
def update_price(seller_id, product_id):
    new_price = to_price(request.form.get("new_price"))
    current_price = get_price(seller_id, product_id)

    if current_price is None:
        flash("Product not found or it's not yours.", "error")
    elif new_price is None or new_price <= 0:
        flash("Price must be a number greater than 0.", "error")
    elif new_price == current_price:
        flash(f"#{product_id} already costs ${current_price:.2f}.", "warning")
    else:
        change_price(seller_id, product_id, new_price)
        flash(f"Price of #{product_id} updated to ${new_price:.2f}.", "success")

    return redirect(url_for("seller_page", seller_id=seller_id))


@app.route("/seller/<int:seller_id>/delete/<int:product_id>", methods=["POST"])
def delete(seller_id, product_id):
    result = remove_listing(seller_id, product_id)

    if result == "deleted":
        flash(f"Listing #{product_id} deleted.", "success")
    elif result == "not_found":
        flash("Product not found or it's not yours.", "error")
    else:
        flash(f"#{product_id} has orders or reviews, so it can't be deleted.", "error")

    return redirect(url_for("seller_page", seller_id=seller_id))


URL = "http://127.0.0.1:5001"

if __name__ == "__main__":
    # Debug mode starts the program twice (the second copy reloads the page
    # when you save a file). Open the browser only from the first copy.
    if os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        print(f"Opening {URL} in your browser...")
        threading.Timer(1.5, lambda: webbrowser.open(URL)).start()
    app.run(debug=True, port=5001)
