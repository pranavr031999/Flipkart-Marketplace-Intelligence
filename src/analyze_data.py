"""Generate Phase 5 tables, figures and a short interpretation of each chart."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.feature_extraction.text import CountVectorizer, ENGLISH_STOP_WORDS

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed"
TABLES = ROOT / "reports/insights/eda"
FIGURES = ROOT / "reports/figures/eda"
LABELS = ["positive", "neutral", "negative"]
COLORS = ["#17735d", "#a36b16", "#9c3346"]


def write_table(name: str, frame: pd.DataFrame) -> None:
    frame.to_csv(TABLES / f"{name}.csv", index=False, encoding="utf-8-sig")


def listing_groups(products: pd.DataFrame, column: str) -> pd.DataFrame:
    return (products.groupby(column, dropna=False)
            .agg(listings=("uniq_id", "size"), priced=("discounted_price", "count"),
                 mean_offer_inr=("discounted_price", "mean"), mean_discount_pct=("discount_pct", "mean"),
                 rated=("product_rating", "count"), mean_rating=("product_rating", "mean"))
            .reset_index().sort_values("listings", ascending=False))


def save_plot(ax, name: str, title: str, xlabel: str, ylabel: str) -> None:
    ax.set(title=title, xlabel=xlabel, ylabel=ylabel)
    ax.figure.tight_layout()
    ax.figure.savefig(FIGURES / f"{name}.png", dpi=150, bbox_inches="tight")
    plt.close(ax.figure)


def terms(reviews: pd.DataFrame, label: str, n: int) -> pd.DataFrame:
    docs = reviews.loc[reviews.sentiment.eq(label), "review_text"]
    stop = sorted(ENGLISH_STOP_WORDS.difference({"no", "not", "never", "nor"}))
    model = CountVectorizer(binary=True, ngram_range=(n, n), min_df=2,
                            stop_words=stop if n == 1 else None)
    matrix = model.fit_transform(docs)
    counts = np.asarray(matrix.sum(axis=0)).ravel()
    return (pd.DataFrame({"term":model.get_feature_names_out(), "reviews_containing_term":counts})
            .sort_values(["reviews_containing_term", "term"], ascending=[False, True]).head(40))


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    p = pd.read_csv(DATA / "products.csv", low_memory=False)
    r = pd.read_csv(DATA / "reviews.csv", low_memory=False)
    if not p.uniq_id.is_unique or not r.source_record.is_unique:
        raise ValueError("Duplicate cleaned keys. Rerun Phase 4.")
    if not r.sentiment.isin(LABELS).all():
        raise ValueError("Unexpected review label. Inspect Phase 4 output.")
    kpis = dict(listings=len(p), known_brands=p.brand.nunique(), categories=p.category.nunique(),
                priced_listings=p.discounted_price.count(), rated_listings=p.product_rating.count(),
                mean_retail_inr=p.retail_price.mean(), mean_offer_inr=p.discounted_price.mean(),
                median_offer_inr=p.discounted_price.median(), mean_discount_pct=p.discount_pct.mean(),
                mean_listing_rating=p.product_rating.mean(), reviews=len(r), mean_review_rating=r.rating.mean())
    write_table("overview", pd.DataFrame([kpis]))
    brand = listing_groups(p, "brand")
    category = listing_groups(p, "category")
    write_table("brands", brand)
    write_table("categories", category)
    cols = ["uniq_id", "product_name", "brand", "category", "retail_price", "discounted_price", "discount_pct"]
    for name, metric, order in [("lowest_offers", "discounted_price", True),
                                ("highest_offers", "discounted_price", False),
                                ("highest_discounts", "discount_pct", False)]:
        write_table(name, p[cols].dropna(subset=[metric]).sort_values([metric,"uniq_id"], ascending=[order,True]).head(25))
    sentiment = r.sentiment.value_counts().reindex(LABELS, fill_value=0).rename("reviews").to_frame()
    sentiment["percent"] = sentiment.reviews / len(r) * 100
    write_table("sentiment", sentiment.rename_axis("sentiment").reset_index())
    by_title = pd.crosstab(r.product_name, r.sentiment).reindex(columns=LABELS, fill_value=0)
    by_title["reviews"] = by_title.sum(axis=1)
    by_title["mean_rating"] = r.groupby("product_name").rating.mean()
    write_table("review_titles", by_title.sort_values("reviews", ascending=False).reset_index())
    ratings = pd.crosstab(r.rating, r.sentiment).reindex(columns=LABELS, fill_value=0)
    write_table("rating_sentiment", ratings.reset_index())
    write_table("catalogue_ratings", p.product_rating.value_counts().sort_index().rename_axis("rating")
                .reset_index(name="listings"))
    for label in ["positive","negative"]:
        write_table(f"{label}_words", terms(r, label, 1))
    write_table("negative_phrases", terms(r, "negative", 2))
    themes = {"quality or defects":r"\b(?:broken|defective|damaged|poor quality|bad quality)\b",
              "delivery":r"\b(?:delivery|delivered|late delivery)\b",
              "battery":r"\bbatter(?:y|ies)\b", "refund or return":r"\b(?:refund|return|replacement)\b"}
    negatives = r.loc[r.sentiment.eq("negative"), "review_text"]
    complaints = pd.Series({theme:int(negatives.str.contains(regex).sum())
                            for theme, regex in themes.items()}, name="negative_reviews_mentioning")
    write_table("complaint_mentions", complaints.rename_axis("theme").reset_index())
    sns.set_theme(style="whitegrid")
    notes = []
    top = category.dropna(subset=["category"]).head(8).set_index("category").listings
    ax = top.sort_values().plot.barh(color=COLORS[0], figsize=(9,5))
    save_plot(ax,"categories","Largest catalogue categories","Listings","Category")
    notes.append(f"categories.png — {top.index[0]} leads the catalogue with {top.iloc[0]:,} listings.")
    prices = p.discounted_price.dropna()
    ax = plt.subplots(figsize=(8,4))[1]
    ax.hist(prices, bins=np.geomspace(prices.min(), prices.max()*1.001, 36), color=COLORS[0])
    ax.set_xscale("log")
    save_plot(ax,"offer_prices","Distribution of offered prices","Offered price (INR, log scale)","Listings")
    notes.append(f"offer_prices.png — Half of priced listings cost INR {prices.median():,.0f} or less.")
    ax = plt.subplots(figsize=(7,5))[1]
    ax.scatter(p.retail_price,p.discounted_price,alpha=.13,s=8,color=COLORS[0])
    bounds = [prices.min(), p.retail_price.max()]
    ax.plot(bounds,bounds,"--",label="Equal prices",color=COLORS[2])
    ax.set(xscale="log",yscale="log")
    ax.legend()
    save_plot(ax,"price_comparison","Listed and offered prices","Retail price (INR, log scale)","Offered price (INR, log scale)")
    notes.append(f"price_comparison.png — {(p.discount_amount > 0).sum():,} listings have an offer below retail; points on the line have equal prices.")
    ax = p.product_rating.dropna().plot.hist(bins=np.linspace(.75,5.25,10),color=COLORS[0])
    save_plot(ax,"listing_ratings","Ratings among rated listings","Product rating (1–5)","Listings")
    notes.append(f"listing_ratings.png — Only {p.product_rating.count():,} listings have ratings. Their average is {p.product_rating.mean():.2f}/5.")
    shares = ratings.div(ratings.sum(axis=1), axis=0)*100
    ax = shares.plot.bar(stacked=True, color=COLORS,rot=0,figsize=(8,4))
    ax.legend(title="Source sentiment", bbox_to_anchor=(1,1))
    save_plot(ax,"rating_sentiment","Review sentiment by star rating","Review rating (1–5)","Reviews within rating (%)")
    notes.append(f"rating_sentiment.png — {shares.loc[5,'positive']:.1f}% of five-star reviews carry a positive label.")
    (TABLES / "findings.md").write_text("# Flipkart EDA findings\n\n" + "\n\n".join(notes)
        + "\n\nComplaint counts measure keyword mentions in negative-labelled reviews. Themes overlap and do not establish the cause of dissatisfaction."
        + "\n\nReview-title summaries use titles in the review file. No catalogue brand or category is assigned to a review.\n",encoding="utf-8")
    print(f"Phase 5 complete: {len(p):,} listings | {len(r):,} reviews")
    print("Tables: reports/insights/eda | Charts: reports/figures/eda")


if __name__ == "__main__":
    main()
