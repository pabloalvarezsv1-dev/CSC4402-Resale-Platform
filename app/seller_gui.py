"""Seller pages of the website (a Flask Blueprint).

A Blueprint is a group of pages. main.py creates the website and plugs this
group in, so every page here lives under /seller/... and every link to it is
written as url_for("seller.<function name>").

Test login: seller ID 8, password "password-8" (every seller is "password-<ID>").
"""
import re
from datetime import date

from flask import Blueprint, render_template, request, redirect, url_for, flash, session

from seller_db import (
    login_seller,
    create_seller,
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
import photo_db
from photos import save_uploads, remove_files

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


# The 50 states + DC, for the "State" dropdown (value saved in the database = the 2 letters)
US_STATES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California",
    "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia",
    "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois",
    "IN": "Indiana", "IA": "Iowa", "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana",
    "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota",
    "MS": "Mississippi", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
    "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York",
    "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon",
    "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota",
    "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia",
    "WA": "Washington", "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
}


def read_account_fields(form):
    """Read and check the account fields shared by "Create account" and "Profile".

    Returns (values, None) when everything is valid, or (values, "error message").
    The limits are the same as CREATE TABLE seller in schema.sql.
    """
    v = {
        "first_name": form.get("first_name", "").strip(),
        "last_name": form.get("last_name", "").strip(),
        "username": form.get("username", "").strip(),
        "email": form.get("email", "").strip(),
        "phone_number": form.get("phone_number", "").strip() or None,   # optional
        "street_no": form.get("street_no", "").strip(),
        "street_name": form.get("street_name", "").strip(),
        "city": form.get("city", "").strip(),
        "state": form.get("state", "").strip().upper(),
        "zip_code": form.get("zip_code", "").strip(),
    }
    if not v["first_name"] or not v["last_name"] or len(v["first_name"]) > 50 or len(v["last_name"]) > 50:
        return v, "First and last name are required (up to 50 characters)."
    if not re.fullmatch(r"[A-Za-z0-9._-]{3,30}", v["username"]) or v["username"].isdigit():
        return v, "Username: 3 to 30 letters, numbers, dots, dashes or underscores, with at least one letter."
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", v["email"]) or len(v["email"]) > 100:
        return v, "Enter a valid email address."
    if v["phone_number"] is not None and len(v["phone_number"]) > 20:
        return v, "Phone number is too long (up to 20 characters)."
    if not v["street_no"] or not v["street_name"] or not v["city"]:
        return v, "Street number, street name and city are required."
    if len(v["street_no"]) > 10 or len(v["street_name"]) > 100 or len(v["city"]) > 50:
        return v, "Part of the address is too long."
    if v["state"] not in US_STATES:
        return v, "Choose your state from the list."
    if not v["zip_code"] or len(v["zip_code"]) > 10:
        return v, "Enter a valid ZIP code."
    return v, None


def current_seller():
    """The seller_ID saved in the session at login, or None if nobody is logged in."""
    return session.get("seller_id")


# ---------- Page 1: start (choose), sign in, create account ----------

@seller_bp.route("/seller/login")
def login():
    """First page: choose "Sign in" or "Create account"."""
    if current_seller() is not None:              # already logged in
        return redirect(url_for("seller.seller_page"))
    return render_template("seller/login.html")


@seller_bp.route("/seller/signin")
def signin():
    if current_seller() is not None:
        return redirect(url_for("seller.seller_page"))
    return render_template("seller/signin.html")


@seller_bp.route("/seller/login", methods=["POST"])
def do_login():
    login_value = request.form.get("login", "")
    password = request.form.get("password", "")

    seller_id = login_seller(login_value, password) if login_value.strip() else None
    if seller_id is None:
        flash("Wrong seller ID / username or password.", "error")
        return redirect(url_for("seller.signin"))

    session["seller_id"] = seller_id              # the "wristband"
    return redirect(url_for("seller.seller_page"))


@seller_bp.route("/seller/signup")
def signup():
    if current_seller() is not None:
        return redirect(url_for("seller.seller_page"))
    return render_template("seller/signup.html", v={}, today=date.today().isoformat())


@seller_bp.route("/seller/signup", methods=["POST"])
def do_signup():
    f = request.form
    v, error = read_account_fields(f)

    # Extra fields that only the new account asks for
    ssn = re.sub(r"\D", "", f.get("ssn", ""))                 # keep only the digits
    bank = f.get("bank_account_no", "").strip()
    password = f.get("password", "")
    confirm = f.get("confirm_password", "")
    try:
        dob = date.fromisoformat(f.get("date_of_birth", ""))
    except ValueError:
        dob = None
    today = date.today()

    if error is None:
        if dob is None:
            error = "Enter your date of birth."
        elif dob > today or dob.year < 1900:
            error = "Enter a valid date of birth."
        elif (today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))) < 18:
            error = "You must be at least 18 years old to sell."
        elif len(ssn) != 9:
            error = "SSN must have 9 digits (123-45-6789)."
        elif not bank.isdigit() or not 4 <= len(bank) <= 20:
            error = "Bank account must be 4 to 20 digits."
        elif len(password) < 8:
            error = "The password must have at least 8 characters."
        elif password != confirm:
            error = "The passwords don't match."

    if error is None:
        result, new_id = create_seller(
            v["first_name"], v["last_name"], f"{ssn[:3]}-{ssn[3:5]}-{ssn[5:]}", dob, bank,
            v["street_no"], v["street_name"], v["city"], v["state"], v["zip_code"],
            v["username"], password, v["phone_number"], v["email"],
        )
        if result == "created":
            session["seller_id"] = new_id         # sign the new seller in right away
            flash(f"Welcome, {v['first_name']}! Your seller ID is #{new_id}. "
                  "You can sign in with it or with your username. Add your first listing below.",
                  "success")
            return redirect(url_for("seller.seller_page"))
        error = {
            "duplicate_username": "That username is already taken.",
            "duplicate_email": "That email already has a seller account.",
            "duplicate_ssn": "That SSN already has a seller account.",
        }[result]

    # Show the form again with what they typed (but never the password, SSN or bank number)
    flash(error, "error")
    v["date_of_birth"] = f.get("date_of_birth", "")
    return render_template("seller/signup.html", v=v, today=today.isoformat()), 400


@seller_bp.route("/seller/logout")
def logout():
    session.pop("seller_id", None)                # only the seller, a buyer stays signed in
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
        covers=photo_db.get_seller_covers(seller_id),
        max_photos=photo_db.MAX_PHOTOS,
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
    photos = []
    if error is None:
        # Check the photos before the listing is created, so a bad file doesn't leave a half-made listing
        photos, error = save_uploads(request.files.getlist("photos"), photo_db.MAX_PHOTOS)
    if error:
        flash(error, "error")
    else:
        new_id = create_listing(seller_id, values["title"], values["price"],
                                values["condition"], values["quantity"],
                                values["description"], values["category_id"])
        photo_db.add_photos(new_id, photos)
        extra = f" with {len(photos)} photo{'s' if len(photos) != 1 else ''}" if photos else ""
        flash(f"Listing #{new_id} posted{extra}.", "success")

    return redirect(url_for("seller.seller_page"))


@seller_bp.route("/seller/listing/<int:product_id>/photos", methods=["POST"])
def upload_photos(product_id):
    seller_id = current_seller()
    if seller_id is None:
        return redirect(url_for("seller.login"))

    if get_listing(seller_id, product_id) is None:
        flash("Product not found or it's not yours.", "error")
        return redirect(url_for("seller.seller_page"))

    room = photo_db.MAX_PHOTOS - photo_db.count_photos(product_id)
    if room <= 0:
        flash(f"A listing can have up to {photo_db.MAX_PHOTOS} photos. Delete one first.", "error")
        return redirect(url_for("seller.listing_page", product_id=product_id))

    photos, error = save_uploads(request.files.getlist("photos"), room)
    if error:
        flash(error, "error")
    elif not photos:
        flash("Choose at least one photo to upload.", "warning")
    else:
        photo_db.add_photos(product_id, photos)
        flash(f"{len(photos)} photo{'s' if len(photos) != 1 else ''} added.", "success")
    return redirect(url_for("seller.listing_page", product_id=product_id))


@seller_bp.route("/seller/listing/<int:product_id>/photos/<int:photo_id>/delete", methods=["POST"])
def delete_photo(product_id, photo_id):
    seller_id = current_seller()
    if seller_id is None:
        return redirect(url_for("seller.login"))

    filename = photo_db.delete_photo(seller_id, product_id, photo_id)
    if filename is None:
        flash("Photo not found or it's not yours.", "error")
    else:
        remove_files([filename])
        flash("Photo deleted.", "success")
    return redirect(url_for("seller.listing_page", product_id=product_id))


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
        flash(f"Listing #{product_id} is {status.lower()}. Only active listings can change price.", "error")
    elif new_price is None or new_price <= 0:
        flash("Price must be a number greater than 0.", "error")
    elif new_price == current_price:
        flash(f"Listing #{product_id} already costs ${current_price:.2f}.", "warning")
    else:
        change_price(seller_id, product_id, new_price)
        flash(f"Listing #{product_id} now costs ${new_price:.2f}.", "success")

    return redirect(url_for("seller.seller_page"))


@seller_bp.route("/seller/delete/<int:product_id>", methods=["POST"])
def delete(product_id):
    seller_id = current_seller()
    if seller_id is None:
        return redirect(url_for("seller.login"))

    photo_files = photo_db.get_filenames(product_id=product_id)
    result = remove_listing(seller_id, product_id)

    if result == "deleted":
        remove_files(photo_files)                 # the rows went with the listing (ON DELETE CASCADE)
        flash(f"Listing #{product_id} deleted.", "success")
    elif result == "not_found":
        flash("Product not found or it's not yours.", "error")
    else:
        flash(f"Listing #{product_id} has orders or reviews, so it can't be deleted.", "error")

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
        photos=photo_db.get_photos(product_id),
        max_photos=photo_db.MAX_PHOTOS,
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

    v, error = read_account_fields(request.form)
    bank = request.form.get("bank_account_no", "").strip() or None    # empty = keep current
    if error is None and bank is not None and (not bank.isdigit() or not 4 <= len(bank) <= 20):
        error = "Bank account must be 4 to 20 digits."

    if error:
        flash(error, "error")
        return redirect(url_for("seller.profile_page"))

    result = update_profile(seller_id, v["first_name"], v["last_name"], v["username"],
                            v["email"], v["phone_number"], v["street_no"], v["street_name"],
                            v["city"], v["state"], v["zip_code"], bank)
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


# ---------- Sidebar numbers ----------

@seller_bp.context_processor
def sidebar_counts():
    """Numbers shown next to the links in the left menu of every seller page."""
    seller_id = current_seller()
    if seller_id is None or request.endpoint in ("seller.login", "seller.signin", "seller.signup"):
        return {}
    listings = get_listings(seller_id)              # (id, title, price, qty, status)
    orders = get_orders(seller_id)
    by_status = {}
    for listing in listings:
        by_status[listing[4]] = by_status.get(listing[4], 0) + 1
    return {"side": {
        "listings": len(listings),
        "to_ship": sum(1 for o in orders if o["status"] == "Paid"),
        "status": by_status,                         # {"Active": 12, "Sold": 3, ...}
    }}


@seller_bp.app_context_processor
def state_list():
    """Every page (seller and buyer forms) can use `us_states` for the State dropdown."""
    return {"us_states": US_STATES}
