"""Build Phase 8 reports from the two cleaned source tables."""
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer, ENGLISH_STOP_WORDS

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data/processed"
OUT = ROOT / "reports/insights/intelligence"


def save(name: str, table: pd.DataFrame) -> None:
    table.to_csv(OUT / (name + ".csv"), index=False, encoding="utf-8-sig")


def group_metrics(products: pd.DataFrame, dimension: str) -> pd.DataFrame:
    return (products.groupby(dimension, dropna=False)
            .agg(listings=("uniq_id", "size"), priced=("discounted_price", "count"),
                 mean_retail_inr=("retail_price", "mean"), mean_offer_inr=("discounted_price", "mean"),
                 mean_discount_pct=("discount_pct", "mean"), rated=("product_rating", "count"),
                 mean_rating=("product_rating", "mean"))
            .round(2).reset_index().sort_values("listings", ascending=False))


def score(products: pd.DataFrame) -> pd.DataFrame:
    p = products.copy()
    by_category = p.groupby("category").discounted_price
    n = by_category.transform("count")
    ranks = by_category.rank(method="average")
    affordability = ((n-ranks) / (n-1).where(n.gt(1))).mask(n.eq(1), 0.5)
    p["rating_points"] = 60 * (p.product_rating-1) / 4
    p["discount_points"] = 0.2 * p.discount_pct
    p["price_points"] = (20 * affordability).where(p.discounted_price.notna())
    p["performance_score"] = (p.rating_points + p.discount_points + p.price_points).round(2)
    return p


def keywords(reviews: pd.DataFrame, label: str) -> pd.DataFrame:
    docs = reviews.loc[reviews.sentiment.eq(label), "review_text"]
    stop = sorted(ENGLISH_STOP_WORDS.difference({"not","no","never","nor"}))
    model = CountVectorizer(binary=True, min_df=2, stop_words=stop)
    counts = model.fit_transform(docs).sum(axis=0).A1
    return (pd.DataFrame({"word":model.get_feature_names_out(), "reviews_mentioning":counts})
            .sort_values(["reviews_mentioning","word"], ascending=[False,True]).head(25))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    columns = ["uniq_id","product_name","category","brand","retail_price","discounted_price",
               "discount_pct","product_rating","price_category"]
    products = score(pd.read_csv(INPUT / "products.csv", usecols=columns, low_memory=False))
    reviews = pd.read_csv(INPUT / "reviews.csv", usecols=["product_name","sentiment","rating","review_text"])
    save("catalogue", products)
    ranked = products.dropna(subset=["performance_score"]).sort_values(
        ["performance_score","uniq_id"], ascending=[False,True])
    save("shortlist", ranked.head(10))
    for dimension in ["brand","category","price_category"]:
        save(dimension + "_metrics", group_metrics(products, dimension))
    save("review_summary", reviews.groupby(["product_name","sentiment","rating"]).size().rename("reviews").reset_index())
    mix = reviews.sentiment.value_counts().rename("reviews").to_frame()
    mix["pct"] = (100 * mix.reviews / len(reviews)).round(2)
    save("sentiment_mix", mix.rename_axis("sentiment").reset_index())
    low = reviews.groupby("product_name").rating.agg(["mean","size"]).reset_index()
    save("low_rated_review_titles", low[low["size"] >= 20].sort_values(["mean","product_name"]).head(25))
    for label in ["positive","negative"]:
        save(label + "_keywords", keywords(reviews,label))
    negative = reviews.loc[reviews.sentiment.eq("negative"),"review_text"]
    patterns = {"quality or defects":r"\b(?:broken|defective|damaged|poor quality|bad quality)\b",
                "delivery":r"\b(?:delivery|delivered|late delivery)\b",
                "battery":r"\bbatter(?:y|ies)\b", "refund or return":r"\b(?:refund|return|replacement)\b"}
    themes = pd.Series({name:int(negative.str.contains(pattern).sum()) for name,pattern in patterns.items()})
    save("complaint_mentions", themes.rename("negative_reviews_mentioning").rename_axis("theme").reset_index())
    findings = [
        f"1. Only {len(ranked):,} of {len(products):,} listings have all scoring inputs. Use the shortlist to compare eligible listings and show coverage alongside it.",
        f"2. The median offered price is INR {products.discounted_price.median():,.0f}, versus a mean of INR {products.discounted_price.mean():,.2f}. Use category medians or price bands when describing a typical offer.",
        f"3. Among {len(negative):,} negative-labelled reviews, {themes.max():,} mention keywords for {themes.idxmax()}. Sample these comments before deciding on a corrective action. Themes overlap.",
        "Brand sentiment is unavailable because the inspection found no verified review-to-catalogue links. Review counts and labels are grouped by the review source's own title."
    ]
    (OUT/"recommendations.md").write_text("# Business recommendations\n\n"+"\n\n".join(findings)+"\n",encoding="utf-8")
    print(f"Phase 8 complete: {len(ranked):,} of {len(products):,} listings scored.")
    print(f"Shortlist: {min(10,len(ranked))} listings | Clean reviews summarized: {len(reviews):,}")


if __name__ == "__main__":
    main()
