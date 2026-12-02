# data/

Task 2 goes here: `generate_data.py` (synthetic data, standard library only, `random.seed(4402)`). It writes `../database/data.sql`.

`sample_photos/` has one photo for each of the 70 kinds of product (free Unsplash photos, credits in `sample_photos/CREDITS.md`). The generator gives every listing a `listing_photo` row that points to its product's photo, and the app copies the files into `app/static/uploads/` when it starts.
