CREATE TABLE products (
    uniq_id TEXT PRIMARY KEY NOT NULL,
    product_name TEXT NOT NULL,
    brand TEXT,
    category TEXT,
    retail_price REAL CHECK (retail_price > 0),
    discounted_price REAL CHECK (discounted_price > 0),
    discount_pct REAL CHECK (discount_pct BETWEEN 0 AND 100),
    product_rating REAL CHECK (product_rating BETWEEN 1 AND 5),
    price_category TEXT CHECK (price_category IN ('Budget','Mid-range','Premium','Luxury'))
);

CREATE TABLE reviews (
    source_record INTEGER PRIMARY KEY CHECK (source_record > 0),
    product_name TEXT NOT NULL,
    product_price REAL NOT NULL CHECK (product_price > 0),
    rating REAL NOT NULL CHECK (rating BETWEEN 1 AND 5),
    sentiment TEXT NOT NULL CHECK (sentiment IN ('positive','neutral','negative')),
    review_text TEXT NOT NULL CHECK (length(trim(review_text)) > 0)
);

-- Only a verified review-to-listing link belongs here.
CREATE TABLE review_matches (
    source_record INTEGER PRIMARY KEY REFERENCES reviews(source_record),
    uniq_id TEXT NOT NULL REFERENCES products(uniq_id)
);

CREATE INDEX products_category ON products(category);
CREATE INDEX products_brand ON products(brand);
CREATE INDEX reviews_title ON reviews(product_name);
CREATE INDEX review_matches_listing ON review_matches(uniq_id);
