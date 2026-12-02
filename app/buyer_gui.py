"""
Test login: buyer ID 38 (or its username), password "password-38" (every buyer is "password-<ID>").
Buyer 38 has delivered orders, so you can also try writing reviews.
"""
from datetime import date

from flask import Blueprint, render_template, request, redirect, url_for, flash, session

from seller_gui import read_account_fields      # same name/contact/address checks as sellers
from seller_db import get_rating_summary        # a seller's average rating and number of reviews
from photo_db import get_photos
from buyer_db import (
    get_seller_public,
    get_seller_items,
    get_seller_reviews,
    login_buyer,
    create_buyer,
    get_buyer_name,
    get_categories,
    search_listings,
    get_item,
    get_item_reviews,
    place_order,
    get_my_orders,
    pay_order,
    cancel_order,
    can_review,
    get_my_review,
    get_my_reviews,
    add_review,
    update_review,
    delete_review,
    get_review_product,
    get_profile,
    get_order_summary,
    update_profile,
    change_password,
)

buyer_bp = Blueprint("buyer", __name__)

PER_PAGE = 15

PAYMENT_METHODS = ["Credit Card", "Debit Card", "PayPal", "Apple Pay", "Gift Card"]


def to_int(text):
    """int() that returns None instead of crashing on bad input."""
    try:
        return int(text)
    except (ValueError, TypeError):
        return None


def to_price(text):
    """A price typed in a form, rounded to 2 decimals.
    Returns None when it's empty, not a number, or negative."""
    try:
        value = round(float(text), 2)
    except (ValueError, TypeError):
        return None
    return value if value >= 0 else None


def page_numbers(current, total_pages):
    """Which page links to show, e.g. [1, None, 4, 5, 6, None, 15].

    Always the first and last page, plus 2 pages on each side of the
    current one. None means a gap, shown as "…".
    """
    numbers = []
    for n in range(1, total_pages + 1):
        if n == 1 or n == total_pages or abs(n - current) <= 2:
            numbers.append(n)
        elif numbers[-1] is not None:
            numbers.append(None)
    return numbers


def current_buyer():
    """The buyer_ID saved in the session at login, or None if nobody is logged in."""
    return session.get("buyer_id")


def read_review_form(form):
    """Check the rating and comment of a review form.

    Returns (rating, comment, None) or (None, None, "error message").
    """
    rating = to_int(form.get("rating"))
    comment = form.get("comment", "").strip() or None     
    if rating is None or not 1 <= rating <= 5:
        return None, None, "Choose a rating from 1 to 5 stars."
    if comment is not None and len(comment) > 2000:
        return None, None, "The comment is too long (up to 2000 characters)."
    return rating, comment, None


def page_args(buyer_id, page):
    """Values every buyer page needs for the top navigation."""
    return {"buyer_id": buyer_id, "name": get_buyer_name(buyer_id), "page": page}


# ---------- Log in / log out ----------

@buyer_bp.route("/buyer/login")
def login():
    """First page: choose "Sign in" or "Create account"."""
    if current_buyer() is not None:               # already logged in
        return redirect(url_for("buyer.browse"))
    return render_template("buyer/login.html")


@buyer_bp.route("/buyer/signin")
def signin():
    if current_buyer() is not None:
        return redirect(url_for("buyer.browse"))
    return render_template("buyer/signin.html")


@buyer_bp.route("/buyer/login", methods=["POST"])
def do_login():
    login_value = request.form.get("login", "")
    password = request.form.get("password", "")

    buyer_id = login_buyer(login_value, password) if login_value.strip() else None
    if buyer_id is None:
        flash("Wrong buyer ID / username or password.", "error")
        return redirect(url_for("buyer.signin"))

    session["buyer_id"] = buyer_id
    return redirect(url_for("buyer.browse"))


@buyer_bp.route("/buyer/signup")
def signup():
    if current_buyer() is not None:
        return redirect(url_for("buyer.browse"))
    return render_template("buyer/signup.html", v={}, today=date.today().isoformat())


@buyer_bp.route("/buyer/signup", methods=["POST"])
def do_signup():
    f = request.form
    v, error = read_account_fields(f)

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
            error = "You must be at least 18 years old to buy."
        elif len(password) < 8:
            error = "The password must have at least 8 characters."
        elif password != confirm:
            error = "The passwords don't match."

    if error is None:
        result, new_id = create_buyer(
            v["first_name"], v["last_name"], dob, v["street_no"], v["street_name"],
            v["city"], v["state"], v["zip_code"], v["username"], password,
            v["phone_number"], v["email"],
        )
        if result == "created":
            session["buyer_id"] = new_id          # sign the new buyer in right away
            flash(f"Welcome, {v['first_name']}! Your buyer ID is #{new_id}. "
                  "You can sign in with it or with your username.", "success")
            return redirect(url_for("buyer.browse"))
        error = {
            "duplicate_username": "That username is already taken.",
            "duplicate_email": "That email already has a buyer account.",
        }[result]

    # Show the form again with what they typed (never the password)
    flash(error, "error")
    v["date_of_birth"] = f.get("date_of_birth", "")
    return render_template("buyer/signup.html", v=v, today=today.isoformat()), 400


@buyer_bp.route("/buyer/logout")
def logout():
    session.pop("buyer_id", None)                 # only the buyer, a seller stays signed in
    flash("You signed out.", "success")
    return redirect(url_for("home"))


# ---------- Page 1: browse and search ----------

@buyer_bp.route("/buyer")
def browse():
    buyer_id = current_buyer()
    if buyer_id is None:
        flash("Please sign in first.", "error")
        return redirect(url_for("buyer.login"))

    keyword = request.args.get("q", "").strip()
    category_id = to_int(request.args.get("category"))

    min_price = to_price(request.args.get("min_price"))
    max_price = to_price(request.args.get("max_price"))
    if min_price is not None and max_price is not None and min_price > max_price:
        min_price, max_price = max_price, min_price         # typed backwards: swap them

    items = search_listings(keyword or None, category_id, "newest", min_price, max_price)

    total = len(items)
    total_pages = max(1, (total + PER_PAGE - 1) // PER_PAGE)
    page = to_int(request.args.get("page")) or 1
    page = min(max(page, 1), total_pages)
    start = (page - 1) * PER_PAGE

    return render_template(
        "buyer/browse.html",
        items=items[start:start + PER_PAGE],
        total=total,
        first=start + 1,
        last=min(start + PER_PAGE, total),
        current_page=page,
        total_pages=total_pages,
        page_numbers=page_numbers(page, total_pages),
        categories=get_categories(),
        keyword=keyword,
        category_id=category_id,
        min_price=min_price,
        max_price=max_price,
        **page_args(buyer_id, "browse"),
    )


# ---------- Page 2: one item (buy it, read/write reviews) ----------

@buyer_bp.route("/buyer/item/<int:product_id>")
def item_page(product_id):
    buyer_id = current_buyer()
    if buyer_id is None:
        flash("Please sign in first.", "error")
        return redirect(url_for("buyer.login"))

    item = get_item(product_id)
    if item is None:
        flash("That item doesn't exist.", "error")
        return redirect(url_for("buyer.browse"))

    reviews = get_item_reviews(product_id)
    average = None
    if reviews:
        average = round(sum(r["rating"] for r in reviews) / len(reviews), 1)

    return render_template(
        "buyer/item.html",
        item=item,
        photos=get_photos(product_id),
        reviews=reviews,
        average=average,
        methods=PAYMENT_METHODS,
        can_review=can_review(buyer_id, product_id),
        my_review=get_my_review(buyer_id, product_id),
        **page_args(buyer_id, "browse"),
    )


@buyer_bp.route("/buyer/item/<int:product_id>/buy", methods=["POST"])
def buy(product_id):
    buyer_id = current_buyer()
    if buyer_id is None:
        return redirect(url_for("buyer.login"))

    quantity = to_int(request.form.get("quantity"))
    method = request.form.get("method")

    if quantity is None or quantity <= 0:
        flash("Quantity must be a whole number greater than 0.", "error")
        return redirect(url_for("buyer.item_page", product_id=product_id))
    if method not in PAYMENT_METHODS:
        flash("Choose a valid payment method.", "error")
        return redirect(url_for("buyer.item_page", product_id=product_id))

    result, order_id = place_order(buyer_id, product_id, quantity, method)

    if result == "ordered":
        flash(f"Order #{order_id} placed and paid with {method}. "
              "The seller will ship it soon.", "success")
        return redirect(url_for("buyer.orders_page"))
    if result == "not_found":
        flash("That item doesn't exist.", "error")
        return redirect(url_for("buyer.browse"))
    if result == "not_available":
        flash("This item is no longer available.", "error")
    else:
        flash("There aren't that many in stock. Choose a smaller quantity.", "error")
    return redirect(url_for("buyer.item_page", product_id=product_id))


# ---------- A seller's public page ----------

@buyer_bp.route("/buyer/seller/<int:seller_id>")
def seller_page(seller_id):
    buyer_id = current_buyer()
    if buyer_id is None:
        flash("Please sign in first.", "error")
        return redirect(url_for("buyer.login"))

    seller = get_seller_public(seller_id)
    if seller is None:
        flash("That seller doesn't exist.", "error")
        return redirect(url_for("buyer.browse"))

    average, count = get_rating_summary(seller_id)
    return render_template(
        "buyer/seller.html",
        seller=seller,
        average=average,
        count=count,
        items=get_seller_items(seller_id),
        reviews=get_seller_reviews(seller_id),
        categories=get_categories(),
        **page_args(buyer_id, "browse"),
    )


# ---------- Page 3: my orders (status + shipment tracking) ----------

@buyer_bp.route("/buyer/orders")
def orders_page():
    buyer_id = current_buyer()
    if buyer_id is None:
        flash("Please sign in first.", "error")
        return redirect(url_for("buyer.login"))

    orders = get_my_orders(buyer_id)
    # "active" = still on its way; "past" = finished
    active = [o for o in orders if o["status"] in ("Pending", "Paid", "Shipped")]
    past = [o for o in orders if o["status"] in ("Delivered", "Cancelled")]

    return render_template(
        "buyer/orders.html",
        active=active,
        past=past,
        methods=PAYMENT_METHODS,
        **page_args(buyer_id, "orders"),
    )


@buyer_bp.route("/buyer/orders/<int:order_id>/pay", methods=["POST"])
def pay(order_id):
    buyer_id = current_buyer()
    if buyer_id is None:
        return redirect(url_for("buyer.login"))

    method = request.form.get("method")
    if method not in PAYMENT_METHODS:
        flash("Choose a valid payment method.", "error")
        return redirect(url_for("buyer.orders_page"))

    result = pay_order(buyer_id, order_id, method)
    if result == "paid":
        flash(f"Order #{order_id} is paid with {method}.", "success")
    elif result == "not_found":
        flash("Order not found or it's not yours.", "error")
    else:
        flash(f"Order #{order_id} doesn't need a payment.", "error")
    return redirect(url_for("buyer.orders_page"))


@buyer_bp.route("/buyer/orders/<int:order_id>/cancel", methods=["POST"])
def cancel(order_id):
    buyer_id = current_buyer()
    if buyer_id is None:
        return redirect(url_for("buyer.login"))

    result = cancel_order(buyer_id, order_id)
    if result == "cancelled":
        flash(f"Order #{order_id} cancelled. Any payment was refunded.", "success")
    elif result == "not_found":
        flash("Order not found or it's not yours.", "error")
    else:
        flash(f"Order #{order_id} has already shipped, so it can't be cancelled.", "error")
    return redirect(url_for("buyer.orders_page"))


# ---------- Page 4: my reviews (insert / update / delete) ----------

@buyer_bp.route("/buyer/reviews")
def reviews_page():
    buyer_id = current_buyer()
    if buyer_id is None:
        flash("Please sign in first.", "error")
        return redirect(url_for("buyer.login"))

    # Delivered items that the buyer hasn't reviewed yet
    to_review = {}
    for o in get_my_orders(buyer_id):
        if o["status"] == "Delivered" and o["my_review_ID"] is None:
            to_review[o["product_ID"]] = o["title"]

    return render_template(
        "buyer/reviews.html",
        reviews=get_my_reviews(buyer_id),
        to_review=to_review,
        **page_args(buyer_id, "reviews"),
    )


def back_to(form, product_id):
    """Go back to the page the form came from (item page or My reviews)."""
    if form.get("back") == "item" and product_id:
        return redirect(url_for("buyer.item_page", product_id=product_id))
    return redirect(url_for("buyer.reviews_page"))


@buyer_bp.route("/buyer/reviews/add/<int:product_id>", methods=["POST"])
def review_add(product_id):
    buyer_id = current_buyer()
    if buyer_id is None:
        return redirect(url_for("buyer.login"))

    rating, comment, error = read_review_form(request.form)
    if error:
        flash(error, "error")
        return back_to(request.form, product_id)

    result = add_review(buyer_id, product_id, rating, comment)
    if result == "added":
        flash("Review posted.", "success")
    elif result == "not_delivered":
        flash("You can review an item only after your order of it is delivered.", "error")
    else:
        flash("You already reviewed this item. You can edit your review instead.", "warning")
    return back_to(request.form, product_id)


@buyer_bp.route("/buyer/reviews/<int:review_id>/edit", methods=["POST"])
def review_edit(review_id):
    buyer_id = current_buyer()
    if buyer_id is None:
        return redirect(url_for("buyer.login"))

    product_id = get_review_product(buyer_id, review_id)
    rating, comment, error = read_review_form(request.form)
    if error:
        flash(error, "error")
    elif update_review(buyer_id, review_id, rating, comment) == "updated":
        flash("Your review was updated.", "success")
    else:
        flash("Review not found or it's not yours.", "error")
    return back_to(request.form, product_id)


@buyer_bp.route("/buyer/reviews/<int:review_id>/delete", methods=["POST"])
def review_delete(review_id):
    buyer_id = current_buyer()
    if buyer_id is None:
        return redirect(url_for("buyer.login"))

    product_id = get_review_product(buyer_id, review_id)
    if delete_review(buyer_id, review_id) == "deleted":
        flash("Your review was deleted.", "success")
    else:
        flash("Review not found or it's not yours.", "error")
    return back_to(request.form, product_id)


# ---------- Page 5: my profile ----------

@buyer_bp.route("/buyer/profile")
def profile_page():
    buyer_id = current_buyer()
    if buyer_id is None:
        flash("Please sign in first.", "error")
        return redirect(url_for("buyer.login"))

    order_count, total_spent = get_order_summary(buyer_id)
    return render_template(
        "buyer/profile.html",
        p=get_profile(buyer_id),
        order_count=order_count,
        total_spent=total_spent,
        **page_args(buyer_id, "profile"),
    )


@buyer_bp.route("/buyer/profile", methods=["POST"])
def save_profile():
    buyer_id = current_buyer()
    if buyer_id is None:
        return redirect(url_for("buyer.login"))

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

    # Same limits as the CREATE TABLE buyer in schema.sql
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
    elif len(street_no) > 10 or len(street_name) > 100 or len(city) > 50:
        error = "Part of the address is too long."
    elif len(state) != 2 or not state.isalpha():
        error = "State must be 2 letters, for example LA."
    elif not zip_code or len(zip_code) > 10:
        error = "Enter a valid ZIP code."
    else:
        error = None

    if error:
        flash(error, "error")
        return redirect(url_for("buyer.profile_page"))

    result = update_profile(buyer_id, first_name, last_name, username, email, phone,
                            street_no, street_name, city, state, zip_code)
    if result == "updated":
        flash("Your information was updated.", "success")
    elif result == "duplicate_email":
        flash("That email is already used by another buyer.", "error")
    else:
        flash("That username is already taken.", "error")
    return redirect(url_for("buyer.profile_page"))


@buyer_bp.route("/buyer/profile/password", methods=["POST"])
def save_password():
    buyer_id = current_buyer()
    if buyer_id is None:
        return redirect(url_for("buyer.login"))

    current = request.form.get("current_password", "")
    new = request.form.get("new_password", "")
    confirm = request.form.get("confirm_password", "")

    if len(new) < 8:
        flash("The new password must have at least 8 characters.", "error")
    elif new != confirm:
        flash("The new passwords don't match.", "error")
    elif not change_password(buyer_id, current, new):
        flash("Your current password is wrong.", "error")
    else:
        flash("Password changed.", "success")
    return redirect(url_for("buyer.profile_page"))

# ---------- Sidebar numbers ----------

@buyer_bp.context_processor
def sidebar_counts():
    """Numbers shown in the left menu of every buyer page: open orders and
    how many items are for sale in each category."""
    buyer_id = current_buyer()
    if buyer_id is None or request.endpoint in ("buyer.login", "buyer.signin", "buyer.signup"):
        return {}
    in_category = {}
    for item in search_listings():
        in_category[item["category"]] = in_category.get(item["category"], 0) + 1
    open_orders = [o for o in get_my_orders(buyer_id)
                   if o["status"] in ("Pending", "Paid", "Shipped")]
    return {"side": {
        "open_orders": len(open_orders),
        "categories": [(cid, cname, in_category.get(cname, 0)) for cid, cname in get_categories()],
        "category_id": to_int(request.args.get("category")) if request.endpoint == "buyer.browse" else None,
        "keyword": request.args.get("q", "") if request.endpoint == "buyer.browse" else "",
    }}
