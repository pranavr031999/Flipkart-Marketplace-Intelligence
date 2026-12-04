-- 01_catalogue_size | How many unique listings and known brands are represented?
SELECT COUNT(*) AS listings, COUNT(DISTINCT brand) AS known_brands FROM products;

-- 02_category_count | Which categories contain the most listings?
SELECT category, COUNT(*) AS listings FROM products
GROUP BY category ORDER BY listings DESC, category;

-- 03_brand_count | Which known brands have the largest assortments?
SELECT brand, COUNT(*) AS listings FROM products WHERE brand IS NOT NULL
GROUP BY brand ORDER BY listings DESC, brand;

-- 04_brand_prices | What is the average offered price per known brand?
SELECT brand, COUNT(discounted_price) AS priced, ROUND(AVG(discounted_price),2) AS mean_offer_inr
FROM products WHERE brand IS NOT NULL AND discounted_price IS NOT NULL
GROUP BY brand ORDER BY mean_offer_inr DESC, brand;

-- 05_category_prices | How do listed and offered prices vary by category?
SELECT category, COUNT(retail_price) AS listed_count, COUNT(discounted_price) AS offer_count,
       ROUND(AVG(retail_price),2) AS mean_retail_inr, ROUND(AVG(discounted_price),2) AS mean_offer_inr
FROM products GROUP BY category ORDER BY mean_offer_inr DESC, category;

-- 06_brand_discount | Which known brands average the largest discounts across at least 10 priced comparisons?
SELECT brand, COUNT(discount_pct) AS comparisons, ROUND(AVG(discount_pct),2) AS mean_discount_pct
FROM products WHERE brand IS NOT NULL GROUP BY brand HAVING COUNT(discount_pct) >= 10
ORDER BY mean_discount_pct DESC, brand;

-- 07_discount_ranks | Which 25 listings have the largest percentage discounts?
WITH ranked AS (
    SELECT uniq_id, product_name, discount_pct, DENSE_RANK() OVER (ORDER BY discount_pct DESC) AS discount_rank
    FROM products WHERE discount_pct IS NOT NULL
)
SELECT * FROM ranked ORDER BY discount_rank, uniq_id LIMIT 25;

-- 08_top_review_titles | Which review-source titles average the highest ratings across at least 20 reviews?
SELECT product_name, COUNT(*) AS reviews, ROUND(AVG(rating),3) AS mean_rating
FROM reviews GROUP BY product_name HAVING COUNT(*) >= 20
ORDER BY AVG(rating) DESC, reviews DESC, product_name LIMIT 25;

-- 09_category_ratings | What is each category's rating, and how many listings contribute?
SELECT category, COUNT(*) AS listings, COUNT(product_rating) AS rated,
       ROUND(AVG(product_rating),2) AS mean_rating FROM products
GROUP BY category ORDER BY rated DESC, category;

-- 10_review_volume | Which review-source titles appear most often?
SELECT product_name, COUNT(*) AS reviews FROM reviews
GROUP BY product_name ORDER BY reviews DESC, product_name;

-- 11_sentiment_mix | What share of all reviews carries each source label?
SELECT sentiment, COUNT(*) AS reviews, ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM reviews),2) AS pct
FROM reviews GROUP BY sentiment ORDER BY reviews DESC;

-- 12_negative_share | What percentage of all cleaned reviews carry a negative label?
SELECT COUNT(*) AS reviews,
       ROUND(100.0 * AVG(CASE WHEN sentiment='negative' THEN 1 ELSE 0 END),2) AS negative_pct
FROM reviews;

-- 13_lowest_rated | Which listings have the lowest recorded catalogue ratings?
SELECT uniq_id, product_name, product_rating FROM products WHERE product_rating IS NOT NULL
ORDER BY product_rating, uniq_id LIMIT 25;

-- 14_verified_brand_sentiment | How does sentiment vary by brand among independently verified links?
SELECT p.brand, r.sentiment, COUNT(*) AS verified_reviews FROM review_matches AS m
JOIN products AS p ON p.uniq_id=m.uniq_id JOIN reviews AS r ON r.source_record=m.source_record
WHERE p.brand IS NOT NULL GROUP BY p.brand, r.sentiment ORDER BY p.brand, r.sentiment;

-- 15_expensive_low_rated | Which listings in the top offered-price band have a rating below 3?
SELECT uniq_id, product_name, discounted_price, product_rating FROM products
WHERE price_category='Luxury' AND product_rating < 3
ORDER BY discounted_price DESC, uniq_id;

-- 16_pricing_overview | What are the average prices and mean listing discount across available values?
SELECT COUNT(discounted_price) AS priced, ROUND(AVG(retail_price),2) AS mean_retail_inr,
       ROUND(AVG(discounted_price),2) AS mean_offer_inr, ROUND(AVG(discount_pct),2) AS mean_discount_pct
FROM products;
