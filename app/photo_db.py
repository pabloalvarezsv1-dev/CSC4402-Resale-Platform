"""Data layer for listing photos: only talks to MySQL.

The image files themselves live in app/static/uploads/ (see photos.py).
The database only keeps each file's name and which listing it belongs to.
"""
from db import get_connection

MAX_PHOTOS = 8          # photos per listing

CREATE_TABLE = (
    "CREATE TABLE IF NOT EXISTS listing_photo ("
    "    photo_ID    INT AUTO_INCREMENT PRIMARY KEY,"
    "    product_ID  INT          NOT NULL,"
    "    filename    VARCHAR(100) NOT NULL UNIQUE,"
    "    uploaded_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,"
    "    CONSTRAINT fk_photo_listing FOREIGN KEY (product_ID)"
    "        REFERENCES listing(product_ID) ON DELETE CASCADE"
    ") ENGINE=InnoDB"
)


def ensure_table():
    """Create the listing_photo table if this database doesn't have it yet
    (databases made before photos were added)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(CREATE_TABLE)
    conn.commit()
    conn.close()


def get_photos(product_id):
    """Return the photos of one listing, first uploaded first, as dictionaries."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT photo_ID, filename FROM listing_photo "
        "WHERE product_ID = %s ORDER BY photo_ID",
        (product_id,),
    )
    rows = cursor.fetchall()
    conn.close()
    return rows


def count_photos(product_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM listing_photo WHERE product_ID = %s", (product_id,))
    n = cursor.fetchone()[0]
    conn.close()
    return n


def get_seller_covers(seller_id):
    """{product_ID: filename of its first photo} for every listing of a seller that has one."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT ph.product_ID, ph.filename FROM listing_photo ph "
        "JOIN listing l ON l.product_ID = ph.product_ID "
        "WHERE l.seller_ID = %s AND ph.photo_ID = "
        "      (SELECT MIN(photo_ID) FROM listing_photo WHERE product_ID = ph.product_ID)",
        (seller_id,),
    )
    covers = dict(cursor.fetchall())
    conn.close()
    return covers


def add_photos(product_id, filenames):
    """Save the names of newly uploaded files for a listing."""
    if not filenames:
        return
    conn = get_connection()
    cursor = conn.cursor()
    cursor.executemany(
        "INSERT INTO listing_photo (product_ID, filename) VALUES (%s, %s)",
        [(product_id, name) for name in filenames],
    )
    conn.commit()
    conn.close()


def delete_photo(seller_id, product_id, photo_id):
    """Delete one photo of one of the seller's listings.

    Returns the file name so the file can be removed too, or None if not found / not theirs.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT ph.filename FROM listing_photo ph "
        "JOIN listing l ON l.product_ID = ph.product_ID "
        "WHERE ph.photo_ID = %s AND ph.product_ID = %s AND l.seller_ID = %s",
        (photo_id, product_id, seller_id),
    )
    row = cursor.fetchone()
    if row is not None:
        cursor.execute("DELETE FROM listing_photo WHERE photo_ID = %s", (photo_id,))
        conn.commit()
    conn.close()
    return None if row is None else row[0]


def get_filenames(product_id=None, seller_id=None):
    """File names of every photo of one listing, or of all of a seller's listings.
    Used before deleting a listing or account, so the files can be removed afterwards."""
    conn = get_connection()
    cursor = conn.cursor()
    if product_id is not None:
        cursor.execute("SELECT filename FROM listing_photo WHERE product_ID = %s", (product_id,))
    else:
        cursor.execute(
            "SELECT ph.filename FROM listing_photo ph "
            "JOIN listing l ON l.product_ID = ph.product_ID WHERE l.seller_ID = %s",
            (seller_id,),
        )
    names = [r[0] for r in cursor.fetchall()]
    conn.close()
    return names


def sample_filenames():
    """File names of the sample photos that data.sql gave the listings
    (sample-<product_ID>-<product>.jpg)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT filename FROM listing_photo WHERE filename LIKE 'sample-%'")
    names = [row[0] for row in cursor.fetchall()]
    conn.close()
    return names
