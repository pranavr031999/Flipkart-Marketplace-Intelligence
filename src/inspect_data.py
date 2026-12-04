"""Profile both original CSVs. Run from VS Code with python src/inspect_data.py."""
from pathlib import Path
import logging

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "reports" / "inspection"
MEANINGS = {
    "uniq_id": "Catalogue record identifier", "crawl_timestamp": "Time listing was collected",
    "product_url": "Listing URL", "product_name": "Source product title",
    "product_category_tree": "Source category hierarchy", "pid": "Source product identifier",
    "retail_price": "Listed retail price (INR)", "discounted_price": "Offered price (INR)",
    "image": "Serialized image links", "is_FK_Advantage_product": "Source programme flag",
    "description": "Listing description", "product_rating": "Listing rating or unavailable marker",
    "overall_rating": "Overall rating or unavailable marker", "brand": "Source brand label",
    "product_specifications": "Serialized product attributes", "product_price": "Review-source price (INR)",
    "Rate": "Reviewer rating", "Review": "Review text, often a short headline",
    "Summary": "Review text, often a longer comment", "Sentiment": "Source sentiment label",
}


def load(filename: str) -> pd.DataFrame:
    path = RAW / filename
    if not path.is_file():
        raise FileNotFoundError(f"Extract the original CSV to {path}")
    return pd.read_csv(path, low_memory=False)


def profile(name: str, df: pd.DataFrame) -> None:
    fields, summaries = [], []
    for col, series in df.items():
        values = series.astype("string").str.strip().replace("", pd.NA)
        counts = values.value_counts()
        fields.append(dict(column=col, meaning=MEANINGS[col], dtype=str(series.dtype),
                           missing_or_blank=values.isna().sum(), distinct=values.nunique()))
        for value, count in counts.head(5).items():
            summaries.append(dict(column=col, value=value, count=count))
    pd.DataFrame(fields).to_csv(OUT / f"{name}_dictionary.csv", index=False)
    pd.DataFrame(summaries).to_csv(OUT / f"{name}_frequencies.csv", index=False)


def numeric_profile(name: str, df: pd.DataFrame, columns: list[str]) -> None:
    records = []
    for col in columns:
        raw = df[col].astype("string").str.strip().replace("", pd.NA)
        # Accept plain numbers and correctly grouped prices. Preserve malformed tokens for audit.
        if "price" in col:
            grouped = raw.str.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", na=False)
            raw = raw.mask(grouped, raw.str.replace(",", "", regex=False))
        unavailable = raw.str.lower().eq("no rating available").fillna(False)
        numbers = pd.to_numeric(raw.mask(unavailable), errors="coerce")
        valid = numbers.gt(0) if "price" in col else numbers.between(1, 5)
        bad = raw.notna() & ~unavailable & numbers.isna()
        row = dict(column=col, missing=raw.isna().sum(), unavailable=unavailable.sum(),
                   unparseable=bad.sum(), unexpected_tokens=str(raw[bad].value_counts().head().to_dict()),
                   out_of_range=(numbers.notna() & ~valid).sum())
        records.append({**row, **numbers[valid.fillna(False)].describe().to_dict()})
    pd.DataFrame(records).to_csv(OUT / f"{name}_numeric.csv", index=False)


def normalize(names: pd.Series) -> pd.Series:
    return (names.fillna("").str.normalize("NFKC").str.casefold()
            .str.replace(r"[^\w]+", " ", regex=True).str.strip())


def audit_matches(products: pd.DataFrame, reviews: pd.DataFrame) -> pd.DataFrame:
    catalogue = products.assign(key=normalize(products.product_name))
    groups = catalogue.loc[catalogue.key.ne("")].groupby("key")
    titles = groups.product_name.first()
    sizes = groups.size()
    ids = groups.uniq_id.first()
    vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
    vectors = vectorizer.fit_transform(titles.index)
    rows = []
    for title, count in reviews.product_name.fillna("").value_counts().items():
        key = normalize(pd.Series([title])).iat[0]
        accepted = key in sizes and sizes[key] == 1
        row = dict(review_product=title, review_rows=count, candidate="", score=0.0,
                   catalogue_id="", status="unmatched", candidate_listings=0)
        if key:
            scores = (vectorizer.transform([key]) @ vectors.T).toarray()[0]
            best = key if key in sizes else titles.index[scores.argmax()]
            if key in sizes or scores.max() > 0:
                row.update(candidate=titles[best], candidate_listings=int(sizes[best]),
                           score=1.0 if key in sizes else round(float(scores.max()), 6))
            if accepted:
                row.update(catalogue_id=ids[key], status="unique_exact")
            elif key in sizes:
                row["status"] = "ambiguous_exact"
        rows.append(row)
    matches = pd.DataFrame(rows)
    accepted = matches.status.eq("unique_exact")
    matches[accepted].to_csv(OUT / "matched_names.csv", index=False)
    matches[~accepted].to_csv(OUT / "unmatched_names.csv", index=False)
    return matches


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    products = load("flipkart_com-ecommerce_sample.csv")
    reviews = load("Dataset-SA.csv")
    overview = []
    for name, df in [("products", products), ("reviews", reviews)]:
        profile(name, df)
        overview.append(dict(dataset=name, rows=len(df), columns=len(df.columns),
                             duplicate_rows_after_first=int(df.duplicated().sum())))
    pd.DataFrame(overview).to_csv(OUT / "overview.csv", index=False)
    numeric_profile("products", products, ["retail_price", "discounted_price", "product_rating", "overall_rating"])
    numeric_profile("reviews", reviews, ["product_price", "Rate"])
    checks = {
        "offered_price_above_retail": (products.discounted_price > products.retail_price).sum(),
        "repeated_pid_after_first": products.pid.dropna().duplicated().sum(),
        "both_review_text_fields_blank": reviews[["Review", "Summary"]].fillna("").apply(
            lambda s: s.str.strip().eq("")).all(axis=1).sum(),
    }
    pd.Series(checks, name="rows").rename_axis("check").to_csv(OUT / "quality_checks.csv")
    matches = audit_matches(products, reviews)
    print(pd.DataFrame(overview).to_string(index=False))
    print(matches.groupby("status").review_rows.agg(["size", "sum"]).to_string())
    print(f"Inspection complete. Reports: {OUT}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
