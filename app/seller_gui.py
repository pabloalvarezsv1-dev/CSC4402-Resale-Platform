"""Seller pages of the website (a Flask Blueprint).

A Blueprint is a group of pages. main.py creates the website and plugs this
group in, so every page here lives under /seller/... and every link to it is
written as url_for("seller.<function name>").

Test login: seller ID 8, password "password-8" (every seller is "password-<ID>").
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, session

from seller_db import (
    check_login,
    get_seller_name,
    get_categories,
    get_listings,
    create_listing,
    get_price_and_status,
    change_price,
    remove_listing,
    get_orders,
    ship_order,
    mark_delivered,
    get_rating_summary,
    get_listing,
    update_listing,
    get_listing_reviews,
    get_profile,
    update_profile,
    change_password,
)

seller_bp = Blueprint("seller", __name__)

CONDITIONS = ["New", "Like New", "Good", "Fair", "Poor"]
CARRIERS = ["USPS", "UPS", "FedEx", "DHL"]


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


def read_listing_form(form):
    """Read and check the listing fields of a form (used by Add and Edit).

    Returns (values, None) when everything is valid,
    or (None, "error message") when something is wrong.
    """
    title = form.get("title", "").strip()
    price = to_price(form.get("price"))
    condition = form.get("condition")
    quantity = to_int(form.get("quantity"))
    category_id = to_int(form.get("category_id"))
    description = form.get("description", "").strip()

    valid_categories = [c[0] for c in get_categories()]

    if not title or len(title) > 100:
        return None, "Title is required (up to 100 characters)."
    if price is None or price <= 0:
        return None, "Price must be a number greater than 0."
    if condition not in CONDITIONS:
        return None, "Choose a valid condition."
    if quantity is None or quantity <= 0:
        return None, "Quantity must be a whole number greater than 0."
    if category_id not in valid_categories:
        return None, "Choose a valid category."

    values = {
        "title": title, "price": price, "condition": condition,
        "quantity": quantity, "category_id": category_id, "description": description,
    }
    return values, None


def current_seller():
    """The seller_ID saved in the session at login, or None if nobody is logged in."""
    return session.get("seller_id")


# ---------- Page 1: log in ----------

@seller_bp.route("/seller/login")
def login():
    if current_seller() is not None:              # already logged in
        return redirect(url_for("seller.seller_page"))
    return render_template("seller/login.html")


@seller_bp.route("/seller/login", methods=["POST"])
def do_login():
    seller_id = to_int(request.form.get("seller_id"))
    password = request.form.get("password", "")

    if seller_id is None or not check_login(seller_id, password):
        flash("Wrong seller ID or password.", "error")
        return redirect(url_for("seller.login"))

    session["seller_id"] = seller_id              # the "wristband"
    return redirect(url_for("seller.seller_page"))


@seller_bp.route("/seller/logout")
def logout():
    session.pop("seller_id", None)                # only the seller, a buyer stays signed in                              # take the wristband off
    flash("You signed out.", "success")
    return redirect(url_for("home"))             # back to the home page


# ---------- Page 2: the seller's dashboard ----------

@seller_bp.route("/seller")
def seller_page():
    seller_id = current_seller()
    if seller_id is None:
        flash("Please sign in first.", "error")
        return redirect(url_for("seller.login"))
    return render_template(
        "seller/listings.html",
        seller_id=seller_id,
        name=get_seller_name(seller_id),
        rows=get_listings(seller_id),
        categories=get_categories(),
        conditions=CONDITIONS,
        page="listings",
    )


@seller_bp.route("/seller/add", methods=["POST"])
def add():
    seller_id = current_seller()
    if seller_id is None:
        return redirect(url_for("seller.login"))

    values, error = read_listing_form(request.form)
    if error:
        flash(error, "error")
    else:
        new_id = create_listing(seller_id, values["title"], values["price"],
                                values["condition"], values["quantity"],
                                values["description"], values["category_id"])
        flash(f"Listing created with ID #{new_id}.", "success")

    return redirect(url_for("seller.seller_page"))


@seller_bp.route("/seller/price/<int:product_id>", methods=["POST"])
def update_price(product_id):
    seller_id = current_seller()
    if seller_id is None:
        return redirect(url_for("seller.login"))

    new_price = to_price(request.form.get("new_price"))
    info = get_price_and_status(seller_id, product_id)

    if info is None:
        flash("Product not found or it's not yours.", "error")
        return redirect(url_for("seller.seller_page"))

    current_price, status = info

    if status != "Active":
        flash(f"#{product_id} is {status}. Only active listings can change price.", "error")
    elif new_price is None or new_price <= 0:
        flash("Price must be a number greater than 0.", "error")
    elif new_price == current_price:
        flash(f"#{product_id} already costs ${current_price:.2f}.", "warning")
    else:
        change_price(seller_id, product_id, new_price)
        flash(f"Price of #{product_id} updated to ${new_price:.2f}.", "success")

    return redirect(url_for("seller.seller_page"))


@seller_bp.route("/seller/delete/<int:product_id>", methods=["POST"])
def delete(product_id):
    seller_id = current_seller()
    if seller_id is None:
        return redirect(url_for("seller.login"))

    result = remove_listing(seller_id, product_id)

    if result == "deleted":
        flash(f"Listing #{product_id} deleted.", "success")
    elif result == "not_found":
        flash("Product not found or it's not yours.", "error")
    else:
        flash(f"#{product_id} has orders or reviews, so it can't be deleted.", "error")

    return redirect(url_for("seller.seller_page"))


# ---------- Page 3: orders (sales to ship) ----------

@seller_bp.route("/seller/orders")
def orders_page():
    seller_id = current_seller()
    if seller_id is None:
        flash("Please sign in first.", "error")
        return redirect(url_for("seller.login"))

    orders = get_orders(seller_id)
    # "open" = still needs something; "closed" = finished
    open_orders = [o for o in orders if o["status"] in ("Paid", "Shipped", "Pending")]
    closed_orders = [o for o in orders if o["status"] in ("Delivered", "Cancelled")]
    to_ship = len([o for o in orders if o["status"] == "Paid"])

    return render_template(
        "seller/orders.html",
        seller_id=seller_id,
        name=get_seller_name(seller_id),
        open_orders=open_orders,
        closed_orders=closed_orders,
        to_ship=to_ship,
        carriers=CARRIERS,
        page="orders",
    )


@seller_bp.route("/seller/orders/<int:order_id>/ship", methods=["POST"])
def ship(order_id):
    seller_id = current_seller()
    if seller_id is None:
        return redirect(url_for("seller.login"))

    carrier = request.form.get("carrier")
    tracking = request.form.get("tracking_number", "").strip().upper()

    if carrier not in CARRIERS:
        flash("Choose a valid carrier.", "error")
    elif not tracking or len(tracking) > 40:
        flash("Enter a tracking number (up to 40 characters).", "error")
    else:
        result = ship_order(seller_id, order_id, carrier, tracking)
        if result == "shipped":
            flash(f"Order #{order_id} shipped with {carrier} ({tracking}).", "success")
        elif result == "not_found":
            flash("Order not found or it's not yours.", "error")
        elif result == "not_paid":
            flash(f"Order #{order_id} can't be shipped: it isn't paid, or it was already shipped.", "error")
        else:
            flash(f"Tracking number {tracking} is already used by another shipment.", "error")

    return redirect(url_for("seller.orders_page"))


@seller_bp.route("/seller/orders/<int:order_id>/delivered", methods=["POST"])
def delivered(order_id):
    seller_id = current_seller()
    if seller_id is None:
        return redirect(url_for("seller.login"))

    result = mark_delivered(seller_id, order_id)
    if result == "delivered":
        flash(f"Order #{order_id} marked as delivered.", "success")
    elif result == "not_found":
        flash("Order not found or it's not yours.", "error")
    else:
        flash(f"Order #{order_id} has to be shipped before it can be delivered.", "error")

    return redirect(url_for("seller.orders_page"))


# ---------- Page 4: one listing (product page) ----------

@seller_bp.route("/seller/listing/<int:product_id>")
def listing_page(product_id):
    seller_id = current_seller()
    if seller_id is None:
        flash("Please sign in first.", "error")
        return redirect(url_for("seller.login"))

    listing = get_listing(seller_id, product_id)
    if listing is None:
        flash("Product not found or it's not yours.", "error")
        return redirect(url_for("seller.seller_page"))

    reviews = get_listing_reviews(product_id)
    average = None
    if reviews:
        average = round(sum(r["rating"] for r in reviews) / len(reviews), 1)
    sales = [o for o in get_orders(seller_id) if o["product_ID"] == product_id]

    return render_template(
        "seller/listing.html",
        seller_id=seller_id,
        name=get_seller_name(seller_id),
        listing=listing,
        reviews=reviews,
        average=average,
        sales=sales,
        categories=get_categories(),
        conditions=CONDITIONS,
        page="listings",
    )


@seller_bp.route("/seller/listing/<int:product_id>/edit", methods=["POST"])
def edit_listing(product_id):
    seller_id = current_seller()
    if seller_id is None:
        return redirect(url_for("seller.login"))

    if get_listing(seller_id, product_id) is None:
        flash("Product not found or it's not yours.", "error")
        return redirect(url_for("seller.seller_page"))

    values, error = read_listing_form(request.form)
    if error:
        flash(error, "error")
    else:
        result = update_listing(seller_id, product_id, values["title"], values["price"],
                                values["condition"], values["quantity"],
                                values["category_id"], values["description"])
        if result == "updated":
            flash("Listing updated.", "success")
        else:
            flash("Only your active listings can be edited.", "error")

    return redirect(url_for("seller.listing_page", product_id=product_id))


# ---------- Page 5: the seller's profile ----------

def mask(text, keep=4):
    """'123-45-6789' -> '•••••••6789' so private numbers aren't shown in full."""
    if not text:
        return ""
    return "•" * (len(text) - keep) + text[-keep:]


@seller_bp.route("/seller/profile")
def profile_page():
    seller_id = current_seller()
    if seller_id is None:
        flash("Please sign in first.", "error")
        return redirect(url_for("seller.login"))

    profile = get_profile(seller_id)
    average, count = get_rating_summary(seller_id)
    return render_template(
        "seller/profile.html",
        seller_id=seller_id,
        name=get_seller_name(seller_id),
        p=profile,
        ssn_masked=mask(profile["SSN"]),
        bank_masked=mask(profile["bank_account_no"]),
        average=average,
        count=count,
        page="profile",
    )


@seller_bp.route("/seller/profile", methods=["POST"])
def save_profile():
    seller_id = current_seller()
    if seller_id is None:
        return redirect(url_for("seller.login"))

    f = request.form
    first_name = f.get("first_name", "").strip()
    last_name = f.get("last_name", "").strip()
    username = f.get("username", "").strip()
    email = f.get("email", "").strip()
    phone = f.get("phone_number", "").strip() or None      # optional in the schema
    street_no = f.get("street_no", "").strip()
    street_name = f.get("street_name", "").strip()
    city = f.get("city", "").strip()
    state = f.get("state", "").strip().upper()
    zip_code = f.get("zip_code", "").strip()
    bank = f.get("bank_account_no", "").strip() or None    # empty = keep current

    # Same limits as the CREATE TABLE seller in schema.sql
    if not first_name or not last_name or len(first_name) > 50 or len(last_name) > 50:
        error = "First and last name are required (up to 50 characters)."
    elif not username or len(username) > 30 or " " in username:
        error = "Username is required (up to 30 characters, no spaces)."
    elif "@" not in email or "." not in email.split("@")[-1] or len(email) > 100:
        error = "Enter a valid email address."
    elif phone is not None and len(phone) > 20:
        error = "Phone number is too long."
    elif not street_no or not street_name or not city:
        error = "Street number, street name and city are required."
    elif len(state) != 2 or not state.isalpha():
        error = "State must be 2 letters, for example LA."
    elif not zip_code or len(zip_code) > 10:
        error = "Enter a valid ZIP code."
    elif bank is not None and (not bank.isdigit() or not 4 <= len(bank) <= 20):
        error = "Bank account must be 4 to 20 digits."
    else:
        error = None

    if error:
        flash(error, "error")
        return redirect(url_for("seller.profile_page"))

    result = update_profile(seller_id, first_name, last_name, username, email, phone,
                            street_no, street_name, city, state, zip_code, bank)
    if result == "updated":
        flash("Your information was updated.", "success")
    elif result == "duplicate_email":
        flash("That email is already used by another seller.", "error")
    else:
        flash("That username is already taken.", "error")
    return redirect(url_for("seller.profile_page"))


@seller_bp.route("/seller/profile/password", methods=["POST"])
def save_password():
    seller_id = current_seller()
    if seller_id is None:
        return redirect(url_for("seller.login"))

    current = request.form.get("current_password", "")
    new = request.form.get("new_password", "")
    confirm = request.form.get("confirm_password", "")

    if len(new) < 8:
        flash("The new password must have at least 8 characters.", "error")
    elif new != confirm:
        flash("The new passwords don't match.", "error")
    elif not change_password(seller_id, current, new):
        flash("Your current password is wrong.", "error")
    else:
        flash("Password changed.", "success")
    return redirect(url_for("seller.profile_page"))
