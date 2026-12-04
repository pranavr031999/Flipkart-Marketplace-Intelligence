-- Each check counts violations. Zero means the check passed.
SELECT 'duplicate_listing_ids' AS check_name, COUNT(*)-COUNT(DISTINCT uniq_id) AS violations FROM products
UNION ALL SELECT 'duplicate_review_ids', COUNT(*)-COUNT(DISTINCT source_record) FROM reviews
UNION ALL SELECT 'offer_above_retail', COUNT(*) FROM products WHERE discounted_price > retail_price
UNION ALL SELECT 'wrong_discount', COUNT(*) FROM products
WHERE retail_price IS NOT NULL AND discounted_price IS NOT NULL AND
(discount_pct IS NULL OR ABS(discount_pct - 100.0*(retail_price-discounted_price)/retail_price) > 0.005001)
UNION ALL SELECT 'discount_without_price', COUNT(*) FROM products
WHERE discount_pct IS NOT NULL AND (discounted_price IS NULL OR retail_price IS NULL)
UNION ALL SELECT 'invalid_review_labels', COUNT(*) FROM reviews WHERE sentiment NOT IN ('positive','neutral','negative');
