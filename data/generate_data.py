"""
CSC 4402 Project — Resale Platform
generate_data.py: creates realistic fake (synthetic) data and writes it to
database/data.sql as INSERT statements.

Run (from the repo folder):
    python3 data/generate_data.py
Then load it into MySQL:
    mysql -u root -p resale_platform < database/data.sql

Only the Python standard library is used (random, datetime, hashlib, pathlib),
so nothing has to be installed. random.seed(4402) makes the output identical
every time it runs, on every computer.
"""

import hashlib
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(4402)

# "Today" is fixed so the data is the same no matter when the script runs.
TODAY = date(2026, 11, 10)

# How many rows to create
NUM_SELLERS = 30
NUM_BUYERS = 50
NUM_LISTINGS = 300
NUM_ORDERS = 150

# Where to write the output: <repo>/database/data.sql
OUTPUT_FILE = Path(__file__).resolve().parent.parent / "database" / "data.sql"


# ---------------------------------------------------------------------------
# Sample values the generator picks from
# ---------------------------------------------------------------------------
FIRST_NAMES = [
    "James", "Mary", "John", "Patricia", "Robert", "Jennifer", "Michael", "Linda",
    "David", "Elizabeth", "William", "Barbara", "Richard", "Susan", "Joseph", "Jessica",
    "Thomas", "Sarah", "Carlos", "Karen", "Daniel", "Lisa", "Matthew", "Nancy",
    "Anthony", "Sofia", "Mark", "Ashley", "Luis", "Emily", "Andrew", "Maria",
    "Joshua", "Camila", "Kevin", "Olivia", "Brian", "Valeria", "Jose", "Grace","Pablo","Minh",
    "Ava", "Diego", "Isabella", "Juan", "Mia", "Jorge", "Amelia", "Santiago", "Charlotte",
]
LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
    "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson",
    "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson", "Nguyen",
    "Landry", "Broussard", "Hebert", "Guidry", "Thibodeaux","Benitez","Alvarez","Vo","Sorto","Melga"
]
STREET_NAMES = [
    "Highland Rd", "Perkins Rd", "Nicholson Dr", "Government St", "College Dr",
    "Burbank Dr", "Siegen Ln", "Jefferson Hwy", "Florida Blvd", "Essen Ln",
    "Bluebonnet Blvd", "Stanford Ave", "Lee Dr", "Acadian Thruway", "Magnolia St",
    "Staring Ln", "Sherwood Forest Blvd", "Old Hammond Hwy", "Drusilla Ln",
    "North Blvd", "South Acadian Thruway", "Plank Rd", "Coursey Blvd", "Airline Hwy", "Jones Creek Rd", "Harrison Ave",
    "Cortana Pl", "Baker St", "St. Philip St", 
]
# (city, state, zip codes for that city)
CITIES = [
    ("Baton Rouge", "LA", ["70802", "70803", "70806", "70808", "70809", "70810", "70816"]),
    ("New Orleans", "LA", ["70112", "70115", "70118", "70119", "70130"]),
    ("Lafayette", "LA", ["70501", "70503", "70506", "70508"]),
    ("Shreveport", "LA", ["71101", "71104", "71105"]),
    ("Lake Charles", "LA", ["70601", "70605", "70607"]),
    ("Houston", "TX", ["77002", "77006", "77019"]),
    ("Jackson", "MS", ["39201", "39206", "39211"]),
    ("Atlanta", "GA", ["30303", "30305", "30309"]),
    ("Miami", "FL", ["33101", "33125", "33133"]),
    ("Dallas", "TX", ["75201", "75204", "75219"]),
    
]
EMAIL_DOMAINS = ["gmail.com", "yahoo.com", "outlook.com", "lsu.edu", "icloud.com"]

# For every category: (item names, lowest price, highest price)
CATEGORIES = {
    "Electronics": (["iPhone 13", "Samsung Galaxy S22", "AirPods Pro", "iPad Air",
                     "Nintendo Switch", "PS5 Controller", "Bluetooth Speaker",
                     "Dell Monitor 27in", "Kindle Paperwhite", "GoPro Hero 10"], 15, 650),
    "Clothing": (["Nike Hoodie", "Levi's Jeans", "North Face Jacket", "LSU T-Shirt",
                  "Adidas Track Pants", "Columbia Rain Jacket", "Polo Shirt",
                  "Patagonia Fleece"], 8, 120),
    "Shoes": (["Nike Air Force 1", "Jordan 1 Mid", "Adidas Ultraboost", "Converse Chuck 70",
               "Vans Old Skool", "New Balance 550", "Timberland Boots"], 20, 180),
    "Home & Kitchen": (["KitchenAid Mixer", "Ninja Air Fryer", "Keurig Coffee Maker",
                        "Instant Pot", "Dyson Vacuum", "Crock-Pot", "Cast Iron Skillet"], 15, 300),
    "Furniture": (["IKEA Desk", "Office Chair", "Bookshelf", "Coffee Table",
                   "Dresser", "Bar Stools (set of 2)", "TV Stand"], 25, 400),
    "Books": (["Database System Concepts", "Calculus Textbook", "Harry Potter Box Set",
               "Atomic Habits", "Intro to Algorithms", "The Great Gatsby"], 5, 90),
    "Sports & Outdoors": (["Mountain Bike", "Yoga Mat", "Dumbbell Set", "Camping Tent",
                           "Fishing Rod", "Golf Clubs", "Kayak Paddle"], 10, 450),
    "Toys & Games": (["LEGO Star Wars Set", "Monopoly", "Hot Wheels Track",
                      "Barbie Dreamhouse", "Catan Board Game", "RC Car"], 8, 150),
    "Tools": (["DeWalt Drill", "Craftsman Tool Set", "Ryobi Leaf Blower",
               "Milwaukee Impact Driver", "Ladder 6ft"], 20, 250),
    "Video Games": (["Zelda: Tears of the Kingdom", "Madden NFL", "Mario Kart 8",
                     "Call of Duty", "Elden Ring", "Minecraft","Smash Bros"], 10, 60),
}

CONDITIONS = ["New", "Like New", "Good", "Fair", "Poor"]
CONDITION_WEIGHTS = [15, 30, 35, 15, 5]           # most used items are "Good"
PAYMENT_METHODS = ["Credit Card", "Debit Card", "PayPal", "Apple Pay", "Gift Card"]
CARRIERS = ["USPS", "UPS", "FedEx", "DHL"]
REVIEW_COMMENTS = {
    5: ["Exactly as described, fast shipping!", "Great seller, would buy again.",
        "Perfect condition, very happy.", "Excellent communication and packaging.",
        "Item arrived early and works great!", "Highly recommend this seller!",
        "Fantastic product, exceeded expectations.", "Very satisfied with my purchase."],
    4: ["Good item, minor wear but fine.", "Arrived a bit late but works great.", 
        "Pretty good deal for the price.", "Item is as described, happy with it.",
        "Satisfied with the purchase, would buy again.", "Works well, but shipping took longer than expected."],
    3: ["It's okay, a little more used than expected.", "Average. Does the job.", "Not bad, but could be better.", 
        "Item is functional but has some issues.", "Decent quality, but not as described.", "Item arrived with minor scratches."],
    2: ["Not as described, some damage.", "Took too long to arrive.", "Poor quality, not worth the price.", 
        "Item is missing parts.", "Disappointed with the purchase."],
    1: ["Item was broken.", "Very disappointed, would not recommend.", "Terrible experience, do not buy.", 
        "Item never arrived.", "Seller was unresponsive and unhelpful.", "Product is completely different from description."],
}


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------
def random_date(start, end):
    """Return a random date between start and end (both included)."""
    days = (end - start).days
    return start + timedelta(days=random.randint(0, max(days, 0)))


def sql_value(value):
    """Turn a Python value into text that MySQL understands."""
    if value is None:
        return "NULL"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, date):
        return f"'{value.isoformat()}'"
    # Text: escape backslashes and single quotes ('Levi''s Jeans')
    text = str(value).replace("\\", "\\\\").replace("'", "''")
    return f"'{text}'"


def insert_statement(table, columns, rows):
    """Build one multi-row INSERT statement for a table."""
    col_list = ", ".join(f"`{c}`" for c in columns)
    values = ",\n  ".join("(" + ", ".join(sql_value(v) for v in row) + ")" for row in rows)
    return f"INSERT INTO {table} ({col_list}) VALUES\n  {values};\n"


def fake_password_hash(user_id):
    """Synthetic password hash (SHA-256). Never store real passwords in plain text.

    The test password of every user is "password-<their ID>", for example
    seller 8 -> "password-8" and buyer 12 -> "password-12".
    """
    return hashlib.sha256(f"password-{user_id}".encode()).hexdigest()


def make_person(person_id, used_usernames, used_emails):
    """Create the columns that sellers and buyers have in common."""
    first = random.choice(FIRST_NAMES)
    last = random.choice(LAST_NAMES)

    username = f"{first.lower()}{last.lower()}{random.randint(1, 99)}"
    while username in used_usernames:                     # UNIQUE in the schema
        username = f"{first.lower()}{last.lower()}{random.randint(100, 999)}"
    used_usernames.add(username)

    email = f"{first.lower()}.{last.lower()}{person_id}@{random.choice(EMAIL_DOMAINS)}"
    while email in used_emails:                           # UNIQUE in the schema
        email = f"{first.lower()}.{last.lower()}{random.randint(100, 999)}@gmail.com"
    used_emails.add(email)

    city, state, zips = random.choice(CITIES)
    return {
        "first_name": first,
        "last_name": last,
        "date_of_birth": random_date(date(1960, 1, 1), date(2005, 12, 31)),
        "street_no": str(random.randint(100, 9999)),
        "street_name": random.choice(STREET_NAMES),
        "city": city,
        "state": state,
        "zip_code": random.choice(zips),
        "username": username,
        "phone_number": f"({random.choice(['225', '504', '337', '318'])}) "
                        f"{random.randint(200, 999)}-{random.randint(1000, 9999)}",
        "email": email,
        "join_date": random_date(date(2023, 1, 1), date(2025, 12, 31)),
    }


# ---------------------------------------------------------------------------
# 1. seller
# ---------------------------------------------------------------------------
used_usernames, used_emails, used_ssns = set(), set(), set()

sellers = []
for seller_id in range(1, NUM_SELLERS + 1):
    person = make_person(seller_id, used_usernames, used_emails)

    ssn = f"{random.randint(100, 899):03d}-{random.randint(10, 99)}-{random.randint(1000, 9999)}"
    while ssn in used_ssns:                               # UNIQUE in the schema
        ssn = f"{random.randint(100, 899):03d}-{random.randint(10, 99)}-{random.randint(1000, 9999)}"
    used_ssns.add(ssn)

    person.update({
        "seller_ID": seller_id,
        "password_hash": fake_password_hash(seller_id),
        "SSN": ssn,
        "bank_account_no": str(random.randint(10**9, 10**12 - 1)),
    })
    sellers.append(person)

# ---------------------------------------------------------------------------
# 2. buyer
# ---------------------------------------------------------------------------
buyers = []
for buyer_id in range(1, NUM_BUYERS + 1):
    person = make_person(NUM_SELLERS + buyer_id, used_usernames, used_emails)
    person.update({
        "buyer_ID": buyer_id,
        "password_hash": fake_password_hash(buyer_id),
        # bank_account_no is optional for buyers: about half have one
        "bank_account_no": str(random.randint(10**9, 10**12 - 1)) if random.random() < 0.5 else None,
    })
    buyers.append(person)

# ---------------------------------------------------------------------------
# 3. category
# ---------------------------------------------------------------------------
categories = [{"category_ID": i, "name": name} for i, name in enumerate(CATEGORIES, start=1)]

# ---------------------------------------------------------------------------
# 4. listing
# ---------------------------------------------------------------------------
listings = []
for product_id in range(1, NUM_LISTINGS + 1):
    category = random.choice(categories)
    items, low, high = CATEGORIES[category["name"]]
    seller = random.choice(sellers)
    item = random.choice(items)
    condition = random.choices(CONDITIONS, weights=CONDITION_WEIGHTS)[0]

    listings.append({
        "product_ID": product_id,
        "title": f"{item} ({condition})",
        "price": round(random.uniform(low, high), 2),
        "condition": condition,
        "quantity": random.choices([1, 2, 3, 5, 10], weights=[30, 25, 20, 15, 10])[0],
        "status": "Active",
        # an item can only be posted after the seller joined
        "date_posted": random_date(seller["join_date"], TODAY - timedelta(days=30)),
        "description": f"{condition} {item}. Pickup in {seller['city']} or shipping available.",
        "seller_ID": seller["seller_ID"],
        "category_ID": category["category_ID"],
    })

# A few listings were taken down by their seller
for listing in random.sample(listings, 6):
    listing["status"] = "Removed"

# ---------------------------------------------------------------------------
# 5. orders  (each order buys ONE listing)
# ---------------------------------------------------------------------------
ORDER_STATUSES = ["Delivered", "Shipped", "Paid", "Pending", "Cancelled"]
ORDER_STATUS_WEIGHTS = [55, 12, 13, 10, 10]

orders = []
order_id = 0
while len(orders) < NUM_ORDERS:
    # only listings that are still for sale and have stock can be ordered
    available = [l for l in listings if l["status"] == "Active" and l["quantity"] > 0]
    if not available:
        break
    listing = random.choice(available)
    buyer = random.choice(buyers)
    order_id += 1

    status = random.choices(ORDER_STATUSES, weights=ORDER_STATUS_WEIGHTS)[0]
    quantity = random.randint(1, min(2, listing["quantity"]))   # never more than in stock

    orders.append({
        "order_ID": order_id,
        # an order happens after the listing was posted and after the buyer joined
        "order_date": random_date(max(listing["date_posted"], buyer["join_date"]), TODAY),
        "status": status,
        "quantity": quantity,
        "buyer_ID": buyer["buyer_ID"],
        "product_ID": listing["product_ID"],
    })

    # cancelled orders give the stock back, so only real sales lower the quantity
    if status != "Cancelled":
        listing["quantity"] -= quantity
        if listing["quantity"] == 0:
            listing["status"] = "Sold"

listing_by_id = {l["product_ID"]: l for l in listings}

# ---------------------------------------------------------------------------
# 6. payment  (amount = listing price × order quantity)
# ---------------------------------------------------------------------------
payments = []
for order in orders:
    amount = round(listing_by_id[order["product_ID"]]["price"] * order["quantity"], 2)
    method = random.choice(PAYMENT_METHODS)

    def add_payment(status, pay_date):
        payments.append({
            "pay_ID": len(payments) + 1,
            "pay_date": pay_date,
            "amount": amount,
            "method": method,
            "status": status,
            "order_ID": order["order_ID"],
        })

    # about 1 in 10 paid orders had a failed first attempt (a retry)
    if order["status"] in ("Paid", "Shipped", "Delivered") and random.random() < 0.10:
        add_payment("Failed", order["order_date"])

    if order["status"] == "Pending":
        add_payment("Pending", order["order_date"])
    elif order["status"] == "Cancelled":
        add_payment("Refunded", order["order_date"])
    else:
        add_payment("Completed", order["order_date"])

# ---------------------------------------------------------------------------
# 7. shipment  (only for orders that were shipped or delivered)
# ---------------------------------------------------------------------------
shipments = []
used_tracking = set()
delivery_by_order = {}
for order in orders:
    if order["status"] not in ("Shipped", "Delivered"):
        continue
    ship_date = min(order["order_date"] + timedelta(days=random.randint(1, 3)), TODAY)
    delivery_date = None                                  # NULL = not delivered yet
    if order["status"] == "Delivered":
        delivery_date = min(ship_date + timedelta(days=random.randint(2, 7)), TODAY)
        delivery_by_order[order["order_ID"]] = delivery_date

    carrier = random.choice(CARRIERS)
    tracking = f"{carrier[:2].upper()}{random.randint(10**11, 10**12 - 1)}"
    while tracking in used_tracking:                      # UNIQUE in the schema
        tracking = f"{carrier[:2].upper()}{random.randint(10**11, 10**12 - 1)}"
    used_tracking.add(tracking)

    shipments.append({
        "ship_ID": len(shipments) + 1,
        "ship_date": ship_date,
        "carrier": carrier,
        "tracking_number": tracking,
        "delivery_date": delivery_date,
        "order_ID": order["order_ID"],
    })

# ---------------------------------------------------------------------------
# 8. review  (only buyers who received the item can review it, once per item)
# ---------------------------------------------------------------------------
reviews = []
reviewed = set()
for order in orders:
    if order["status"] != "Delivered" or random.random() > 0.65:
        continue
    key = (order["buyer_ID"], order["product_ID"])
    if key in reviewed:
        continue
    reviewed.add(key)

    rating = random.choices([5, 4, 3, 2, 1], weights=[45, 30, 12, 8, 5])[0]
    delivered = delivery_by_order[order["order_ID"]]
    reviews.append({
        "review_ID": len(reviews) + 1,
        "rating": rating,
        "review_date": min(delivered + timedelta(days=random.randint(0, 10)), TODAY),
        "comment": random.choice(REVIEW_COMMENTS[rating]),
        "buyer_ID": order["buyer_ID"],
        "product_ID": order["product_ID"],
    })


# ---------------------------------------------------------------------------
# 9. admin  (the people who run the platform)
# ---------------------------------------------------------------------------
admins = [
    {"admin_ID": 1, "name": "Laura Bennett", "role": "Super Admin"},
    {"admin_ID": 2, "name": "Marcus Hill",   "role": "Moderator"},
    {"admin_ID": 3, "name": "Sofia Ramirez", "role": "Support"},
]

# ---------------------------------------------------------------------------
# 10. admin_action  (log of what the admins did, consistent with the data above)
#     Created last, so the random numbers used before don't change and the
#     other tables stay exactly the same.
# ---------------------------------------------------------------------------
admin_actions = []


def log_action(admin_id, when, action, order_ID=None, product_ID=None, category_ID=None):
    admin_actions.append({
        "action_ID": len(admin_actions) + 1,
        "action": action,
        "action_date": when,
        "admin_ID": admin_id,
        "order_ID": order_ID,
        "product_ID": product_ID,
        "category_ID": category_ID,
    })


# The Super Admin created the categories before the first seller joined
launch = min(s["join_date"] for s in sellers) - timedelta(days=7)
for category in categories:
    log_action(1, launch, f'Added category "{category["name"]}"',
               category_ID=category["category_ID"])

# Support cancelled and refunded some of the cancelled orders for the buyers
cancelled = [o for o in orders if o["status"] == "Cancelled"]
for order in random.sample(cancelled, min(5, len(cancelled))):
    refunded = sum(p["amount"] for p in payments
                   if p["order_ID"] == order["order_ID"] and p["status"] == "Refunded")
    log_action(3, min(order["order_date"] + timedelta(days=random.randint(0, 2)), TODAY),
               f"Cancelled order #{order['order_ID']} and refunded ${refunded:.2f}",
               order_ID=order["order_ID"], product_ID=order["product_ID"])

# The Moderator took down two of the removed listings (the sellers removed the rest)
removed = [l for l in listings if l["status"] == "Removed"]
for listing in random.sample(removed, min(2, len(removed))):
    log_action(2, random_date(listing["date_posted"], TODAY),
               f"Removed listing #{listing['product_ID']} from the shop",
               product_ID=listing["product_ID"])

admin_actions.sort(key=lambda a: a["action_date"])
for number, action in enumerate(admin_actions, start=1):
    action["action_ID"] = number


# ---------------------------------------------------------------------------
# 11. listing_photo  (one sample photo per listing)
#    The 70 photos are in data/sample_photos/, one per kind of product
#    ("fishing-rod.jpg"). Each listing gets its own row and its own file name,
#    sample-<product_ID>-<product>.jpg, because filename is UNIQUE. When the app
#    starts it copies data/sample_photos/<product>.jpg to that name in
#    app/static/uploads/ (see photos.py: ensure_sample_photos).
#    No random numbers are used here, so the other tables don't change.
# ---------------------------------------------------------------------------
def photo_slug(title):
    """'Levi's Jeans (Good)' -> 'levis-jeans', 'Bar Stools (set of 2) (Fair)' -> 'bar-stools'."""
    name = title.split(" (", 1)[0].lower().replace("'", "")
    return "-".join("".join(ch if ch.isalnum() else " " for ch in name).split())


SAMPLE_PHOTO_DIR = Path(__file__).resolve().parent / "sample_photos"
listing_photos = []
for listing in listings:
    slug = photo_slug(listing["title"])
    if not (SAMPLE_PHOTO_DIR / f"{slug}.jpg").exists():
        raise SystemExit(f"Missing sample photo data/sample_photos/{slug}.jpg")
    listing_photos.append({
        "photo_ID": len(listing_photos) + 1,
        "product_ID": listing["product_ID"],
        "filename": f"sample-{listing['product_ID']}-{slug}.jpg",
        "uploaded_at": f"{listing['date_posted'].isoformat()} 12:00:00",
    })


# ---------------------------------------------------------------------------
# Write database/data.sql  (parents before children, so no FOREIGN KEY fails)
# ---------------------------------------------------------------------------
TABLES = [
    ("seller", sellers, ["seller_ID", "first_name", "last_name", "SSN", "date_of_birth",
                         "bank_account_no", "street_no", "street_name", "city", "state",
                         "zip_code", "username", "password_hash", "phone_number", "email",
                         "join_date"]),
    ("buyer", buyers, ["buyer_ID", "first_name", "last_name", "date_of_birth",
                       "bank_account_no", "street_no", "street_name", "city", "state",
                       "zip_code", "username", "password_hash", "phone_number", "email",
                       "join_date"]),
    ("category", categories, ["category_ID", "name"]),
    ("listing", listings, ["product_ID", "title", "price", "condition", "quantity", "status",
                           "date_posted", "description", "seller_ID", "category_ID"]),
    ("orders", orders, ["order_ID", "order_date", "status", "quantity", "buyer_ID",
                        "product_ID"]),
    ("payment", payments, ["pay_ID", "pay_date", "amount", "method", "status", "order_ID"]),
    ("shipment", shipments, ["ship_ID", "ship_date", "carrier", "tracking_number",
                             "delivery_date", "order_ID"]),
    ("review", reviews, ["review_ID", "rating", "review_date", "comment", "buyer_ID",
                         "product_ID"]),
    ("admin", admins, ["admin_ID", "name", "role"]),
    ("admin_action", admin_actions, ["action_ID", "action", "action_date", "admin_ID",
                                     "order_ID", "product_ID", "category_ID"]),
    ("listing_photo", listing_photos, ["photo_ID", "product_ID", "filename", "uploaded_at"]),
]

lines = [
    "-- =====================================================================",
    "-- CSC 4402 Project — Resale Platform",
    "-- data.sql: synthetic data generated by data/generate_data.py",
    "-- (random.seed(4402) — regenerate with: python3 data/generate_data.py)",
    "-- Load:  mysql -u root -p resale_platform < database/data.sql",
    "-- =====================================================================",
    "",
    "USE resale_platform;",
    "",
]
for table, rows, columns in TABLES:
    lines.append(f"-- {table}: {len(rows)} rows")
    lines.append(insert_statement(table, columns, [[r[c] for c in columns] for r in rows]))

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
OUTPUT_FILE.write_text("\n".join(lines), encoding="utf-8")

print(f"Wrote {OUTPUT_FILE}")
for table, rows, _ in TABLES:
    print(f"  {table:<12} {len(rows):>4} rows")
