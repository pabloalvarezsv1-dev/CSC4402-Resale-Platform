import mysql.connector
import config


def get_connection():
    return mysql.connector.connect(
        host=config.HOST,
        user=config.USER,
        password=config.PASSWORD,
        database=config.DATABASE,
    )


if __name__ == "__main__":
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM listing")
    print("Listings in the database:", cursor.fetchone()[0])
    conn.close()