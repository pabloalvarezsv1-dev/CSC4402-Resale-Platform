"""Saving and removing listing photo files (app/static/uploads/).

Every file gets a new random name, so two sellers uploading "photo.jpg"
never overwrite each other, and nobody can choose a path on the server.
"""
import os
import re
import shutil
import uuid

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "uploads")
# The 70 sample product photos that come with the project (one per kind of product)
SAMPLE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "sample_photos")
MAX_FILE_BYTES = 5 * 1024 * 1024        # 5 MB per photo

# The first bytes of each allowed image type -> the extension we save it with.
# Checking the bytes (not only the name) stops someone renaming any file to .jpg.
SIGNATURES = [
    (b"\xff\xd8\xff", "jpg"),
    (b"\x89PNG\r\n\x1a\n", "png"),
    (b"GIF87a", "gif"),
    (b"GIF89a", "gif"),
]


def image_type(head):
    """Return "jpg", "png", "gif" or "webp" from a file's first bytes, or None."""
    for signature, ext in SIGNATURES:
        if head.startswith(signature):
            return ext
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    return None


def save_uploads(files, room):
    """Check and save uploaded photos (from request.files.getlist(...)).

    room = how many more photos this listing can take.
    Returns (saved file names, error message or None). When there is an
    error nothing is saved.
    """
    files = [f for f in files if f and f.filename]        # an empty file input sends one blank file
    if not files:
        return [], None
    if len(files) > room:
        return [], f"A listing can have up to {room} more photo{'s' if room != 1 else ''}."

    checked = []
    for f in files:
        data = f.read(MAX_FILE_BYTES + 1)
        if len(data) > MAX_FILE_BYTES:
            return [], f"{f.filename} is bigger than 5 MB."
        ext = image_type(data[:16])
        if ext is None:
            return [], f"{f.filename} isn't a JPG, PNG, GIF or WebP image."
        checked.append((data, ext))

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    names = []
    for data, ext in checked:
        name = f"{uuid.uuid4().hex}.{ext}"
        with open(os.path.join(UPLOAD_DIR, name), "wb") as out:
            out.write(data)
        names.append(name)
    return names, None


def remove_files(names):
    """Delete photo files from disk (missing files are ignored)."""
    for name in names:
        path = os.path.join(UPLOAD_DIR, os.path.basename(name))
        try:
            os.remove(path)
        except FileNotFoundError:
            pass


def ensure_sample_photos(names):
    """Make sure every sample photo row from data.sql has its file in uploads/.

    data.sql gives each listing a row like 'sample-7-fishing-rod.jpg'. Its picture
    is data/sample_photos/fishing-rod.jpg, copied here under the listing's own name,
    so deleting one listing only deletes its own copy. Returns how many were copied.
    """
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    copied = 0
    for name in names:
        match = re.fullmatch(r"sample-\d+-([a-z0-9-]+\.jpg)", name)
        destination = os.path.join(UPLOAD_DIR, name)
        if not match or os.path.exists(destination):
            continue
        source = os.path.join(SAMPLE_DIR, match.group(1))
        if os.path.exists(source):
            shutil.copyfile(source, destination)
            copied += 1
    return copied
