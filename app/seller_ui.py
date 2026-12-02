from db import get_connection
import mysql.connector

def ask_int(prompt):
    while True:
        try:
            return int(input(prompt))
        except ValueError:
            print("Please enter a whole number.")
 
 
def ask_float(prompt):
    while True:
        try:
            return float(input(prompt))
        except ValueError:
            print("Please enter a number.")

def view_my_listings(seller_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT product_ID, title, price, quantity, status "
        "FROM listing WHERE seller_ID = %s ORDER BY product_ID",
        (seller_id,),
    )
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        print("You have no listings.")
    else:
        print("\n")
        for row in rows:
            product_id, title, price, quantity, status = row
            print(f"#{product_id:<5} {title:<35} ${price:>8}   qty: {quantity:<3} {status}")


def add_listing(seller_id):
    while True:
        title = input("Enter product title: ").strip()
        if 0 < len(title) <= 100:
            break
        print("Title is required (up to 100 characters).")

    while True:
        price = ask_float("Enter product price: ")
        if price > 0:
            break
        else:
            print("Price must be greater than 0.")
            
    print("Enter product condition: ")
    print("1. New")
    print("2. Like New")
    print("3. Good")
    print("4. Fair")
    print("5. Poor")
    
    while True:
        condition_key = ask_int("")
        if condition_key in [1, 2, 3, 4, 5]:
            break
        else:
            print("Invalid condition. Please select a number between 1 and 5.")
            
    condition = {
        1: "New",
        2: "Like New",
        3: "Good",
        4: "Fair",
        5: "Poor"
    }[condition_key]
    
    while True:
        quantity = ask_int("Enter product quantity:  ")
        if quantity > 0:
            break
        else:
            print("Quantity must be greater than 0.")
            
    while True:
        category_id = ask_int("Enter product category ID (1-10): ")
        if 1 <= category_id <= 10:
            break
        else:
            print("Category ID must be between 1 and 10.")
            
    description = input("Enter product description: \n")
    
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO listing (title, price, `condition`, quantity, description, "
        "seller_ID, category_ID) VALUES (%s, %s, %s, %s, %s, %s, %s)",
        (title, price, condition, quantity,description, seller_id, category_id)
    )
    conn.commit()
    print(f"\nListing created with ID #{cursor.lastrowid}\n")
    conn.close()
    view_my_listings(seller_id)

def update_price(seller_id):
    product_id = ask_int("Enter the product ID to update: ")
    while True:
        new_price = ask_float("Enter the new price: ")
        if new_price > 0:
            break
        else:
            print("Price must be greater than 0.")

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE listing SET price = %s WHERE product_ID = %s AND seller_ID = %s",
        (new_price, product_id, seller_id)
    )
    conn.commit()
    
    if cursor.rowcount == 0:
        print("\nProduct not found or it's not yours.\n")
    else:
        print("\nPrice updated.\n")
        view_my_listings(seller_id)
        
    conn.close()

def delete_listing(seller_id):
    product_id = ask_int("Enter the product ID to delete: ")
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "DELETE FROM listing WHERE product_ID = %s AND seller_ID = %s",
            (product_id, seller_id)
        )
        conn.commit()
 
        if cursor.rowcount == 0:
            print("\nProduct not found or it's not yours.\n")
        else:
            print("\nListing deleted.\n")
            view_my_listings(seller_id)
    except mysql.connector.IntegrityError:
        print("\nThis listing has orders or reviews, so it can't be deleted.\n")
 
    conn.close()

    
    
if __name__ == "__main__":
    from getpass import getpass
    from seller_db import login_seller

    # Same sign-in as the web page: seller ID (or username) + password ("password-<ID>" for test accounts)
    while True:
        login = input("Seller ID or username: ").strip()
        seller_id = login_seller(login, getpass("Password: ")) if login else None
        if seller_id is not None:
            break
        print("Wrong seller ID / username or password.\n")
    print(f"\nSigned in as seller #{seller_id}.\n")

    while True:
        path = ask_int("Enter your choice (1. Add Listing, 2. View My Listings, 3. Update Price, 4. Delete Listing, 5. Exit): ")
        if path == 1:
            add_listing(seller_id)  
        elif path == 2:
            view_my_listings(seller_id)
        elif path == 3:
            update_price(seller_id)
        elif path == 4:
            delete_listing(seller_id)
        elif path == 5:
            print("Exiting...")
            break
        else:
            print("\nInvalid choice.")
        print()
    