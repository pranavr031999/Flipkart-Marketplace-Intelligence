"""Run python src/clean_data.py in the project workspace."""
import json
import logging
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
OUT = ROOT / "data/processed"
REPORT = ROOT / "reports/cleaning"


def tidy(series: pd.Series) -> pd.Series:
    return (series.astype("string").str.normalize("NFKC").str.strip()
            .str.replace(r"\s+", " ", regex=True).replace("", pd.NA))


def price(series: pd.Series) -> pd.Series:
    raw = tidy(series)
    grouped = raw.str.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", na=False)
    numbers = pd.to_numeric(raw.mask(grouped, raw.str.replace(",", "", regex=False)), errors="coerce")
    return numbers.where(numbers.gt(0) & np.isfinite(numbers))


def rating(series: pd.Series) -> pd.Series:
    numbers = pd.to_numeric(series, errors="coerce")
    return numbers.where(numbers.between(1, 5))


def specs(value: object) -> tuple:
    if pd.isna(value):
        return None, "missing"
    # Replace Ruby hash separators outside quoted strings only.
    pattern = r'"(?:\\.|[^"\\])*"|=>|\bnil\b'
    converted = re.sub(pattern, lambda m: {"=>": ":", "nil": "null"}.get(m[0], m[0]), value)
    try:
        items = json.loads(converted)["product_specification"]
        if items is None:
            return None, "missing"
        if isinstance(items, list):
            return json.dumps(items, ensure_ascii=False), "parsed"
    except (ValueError, TypeError, KeyError):
        pass
    return None, "unparsed"


def products_frame(raw: pd.DataFrame, audit: dict) -> pd.DataFrame:
    p = raw.drop_duplicates().copy()
    if p.uniq_id.isna().any() or not p.uniq_id.is_unique:
        raise ValueError("Inspect missing or conflicting catalogue identifiers.")
    p["product_name"] = tidy(p.product_name)
    brand = tidy(p.brand)
    key = brand.str.casefold()
    p["brand"] = key.map(brand.groupby(key).first())
    p["category"] = (tidy(p.product_category_tree).str.removeprefix('["').str.removesuffix('"]')
                     .str.split(">>", n=1).str[0].str.strip().replace("", pd.NA))
    for col in ["retail_price", "discounted_price"]:
        p[col] = price(p[col])
    for col in ["product_rating", "overall_rating"]:
        p[col] = rating(p[col])
    difference = p.retail_price - p.discounted_price
    p["discount_amount"] = difference.where(difference.ge(0))
    p["discount_pct"] = (100 * p.discount_amount / p.retail_price).round(2)
    q = p.discounted_price.quantile([.25, .50, .75]).tolist()
    if not np.isfinite(q).all():
        raise ValueError("Price bands require valid offered prices.")
    bands = pd.Series("Luxury", index=p.index, dtype="string")
    for cutoff, name in reversed(list(zip(q, ["Budget", "Mid-range", "Premium"]))):
        bands = bands.mask(p.discounted_price.le(cutoff).fillna(False), name)
    p["price_category"] = bands.where(p.discounted_price.notna())
    p[["specifications_json", "specification_status"]] = pd.DataFrame(
        p.product_specifications.map(specs).tolist(), index=p.index)
    audit.update(product_rows=len(p), product_duplicates_removed=len(raw)-len(p),
                 offered_price_quartiles_inr=q, specification_status=p.specification_status.value_counts().to_dict(),
                 missing_clean_values=p[["brand", "category", "discount_pct", "product_rating"]].isna().sum().to_dict())
    return p


def reviews_frame(raw: pd.DataFrame, audit: dict) -> tuple:
    r = raw.drop_duplicates().copy()
    r.insert(0, "source_record", r.index + 1)
    r = r.rename(columns={"Rate":"rating", "Review":"headline", "Summary":"summary", "Sentiment":"sentiment"})
    for col in ["product_name", "headline", "summary", "sentiment"]:
        r[col] = tidy(r[col])
    r["sentiment"] = r.sentiment.str.casefold()
    r["rating"] = rating(r.rating)
    r["product_price"] = price(r.product_price)
    combined = r.headline.fillna("") + " " + r.summary.fillna("")
    r["review_text"] = (combined.str.casefold().str.replace("’", "'", regex=False)
                        .str.replace(r"[^\w\s']+", " ", regex=True)
                        .str.replace(r"\s+", " ", regex=True).str.strip())
    reasons = pd.Series("", index=r.index)
    checks = {"missing_product": r.product_name.isna(), "invalid_rating": r.rating.isna(),
              "invalid_price": r.product_price.isna(), "empty_text": r.review_text.eq(""),
              "invalid_sentiment": ~r.sentiment.isin(["positive", "negative", "neutral"])}
    for reason, mask in checks.items():
        reasons.loc[mask] += reason + "|"
    rejected = raw.loc[reasons[reasons.ne("")].index].copy()
    rejected.insert(0, "source_record", rejected.index + 1)
    rejected["reason"] = reasons.loc[rejected.index].str.rstrip("|")
    clean = r.loc[reasons.eq("")].copy()
    audit.update(review_rows=len(clean), review_duplicates_removed=len(raw)-len(r),
                 quarantined_reviews=len(rejected), review_flags={k:int(v.sum()) for k,v in checks.items()})
    return clean, rejected


def main() -> None:
    REPORT.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=REPORT / "etl.log", level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    logging.info("Starting Phase 4")
    audit = {}
    products = products_frame(pd.read_csv(RAW / "flipkart_com-ecommerce_sample.csv", low_memory=False), audit)
    reviews, rejected = reviews_frame(pd.read_csv(RAW / "Dataset-SA.csv", low_memory=False), audit)
    with TemporaryDirectory(dir=OUT) as tmp:
        stage = Path(tmp)
        for name, table in [("products", products), ("reviews", reviews), ("quarantined_reviews", rejected)]:
            table.to_csv(stage / f"{name}.csv", index=False)
        with closing(sqlite3.connect(stage / "marketplace.sqlite")) as db:
            for name, table, key in [("products", products, "uniq_id"), ("reviews", reviews, "source_record")]:
                table.to_sql(name, db, index=False, chunksize=5000)
                db.execute(f"CREATE UNIQUE INDEX idx_{name}_key ON {name} ({key})")
                if db.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0] != len(table):
                    raise RuntimeError(f"SQLite row count mismatch for {name}")
            db.commit()
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise RuntimeError("SQLite integrity check failed")
        for file in stage.iterdir():
            file.replace(OUT / file.name)
    (REPORT / "cleaning_report.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(json.dumps(audit, indent=2))
    logging.info("Completed: %s", audit)
    print("Phase 4 complete. CSVs and SQLite database: data/processed")


if __name__ == "__main__":
    main()
