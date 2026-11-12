from db import get_connection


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
        for row in rows:
            product_id, title, price, quantity, status = row
            print(f"#{product_id:<5} {title:<35} ${price:>8}   qty: {quantity:<3} {status}")

if __name__ == "__main__":
    seller_id = int(input("Enter your seller ID: "))
    view_my_listings(seller_id)
    