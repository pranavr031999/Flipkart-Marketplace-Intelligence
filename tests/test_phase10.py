import json
from pathlib import Path
import sqlite3
from contextlib import closing

import pandas as pd
import unittest
import tempfile
from unittest.mock import patch

from src import clean_data as etl, database, inspect_data, phase8_intelligence as intelligence, phase9_dashboard as dashboard


class ProjectTests(unittest.TestCase):
    def test_price_and_rating(self):
        values = etl.price(pd.Series(["2,000","bad",-1,None]))
        assert values.iloc[0] == 2000 and values.iloc[1:].isna().all()
        assert etl.rating(pd.Series([1,5,0,6,"No rating available"])).count() == 2


    def test_discount(self):
        frame = pd.DataFrame(dict(uniq_id=["a","b"],product_name=["A","B"],brand=["ABC","abc"],
            product_category_tree=['["Shoes >> Boots"]']*2,retail_price=[100,100],discounted_price=[75,None],
            product_rating=[4,5],overall_rating=[4,5],product_specifications=[None,None]))
        out = etl.products_frame(frame,{})
        assert out.discount_pct.iloc[0] == 25 and pd.isna(out.discount_pct.iloc[1])
        assert out.brand.nunique()==1 and out.category.eq("Shoes").all()


    def test_reviews(self):
        row = dict(product_name="A",Rate=2,product_price=100,Review=" NOT good!",Summary=None,Sentiment=" Negative ")
        out,bad = etl.reviews_frame(pd.DataFrame([row,row,{**row,"Review":None}]),{})
        assert len(out)==1 and out.review_text.iloc[0]=="not good" and out.sentiment.iloc[0]=="negative"
        assert len(bad)==1


    def test_matches_and_loading(self):
        tmp_path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(inspect_data,"OUT",tmp_path))
        self.enterContext(patch.object(inspect_data,"RAW",tmp_path))
        frame=pd.DataFrame(dict(product_name=["Blue Boot","Blue Boot","Red Socks"],uniq_id=["a","b","c"]))
        frame.to_csv(tmp_path/"p.csv",index=False)
        matches=inspect_data.audit_matches(inspect_data.load("p.csv"),pd.DataFrame(dict(product_name=["red socks","blue boot","shoe"])))
        assert set(matches.status)=={"unique_exact","ambiguous_exact","unmatched"}


    def test_database_constraints(self):
        with closing(sqlite3.connect(":memory:")) as conn:
            conn.executescript((database.SQL/"schema.sql").read_text())
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("INSERT INTO reviews VALUES (1,'A',100,9,'positive','ok')")


    def test_score(self):
        p=pd.DataFrame(dict(category=["A","A"],discounted_price=[50,100],product_rating=[5,None],discount_pct=[50,0]))
        result=intelligence.score(p)
        assert result.performance_score.iloc[0]==90 and pd.isna(result.performance_score.iloc[1])


    def test_generated_project(self):
        tmp_path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        inputs=tmp_path/"reports/insights/intelligence"
        inputs.mkdir(parents=True)
        for name in ["catalogue","review_summary","complaint_mentions"]:
            (inputs/f"{name}.csv").touch()
        self.enterContext(patch.object(dashboard,"ROOT",tmp_path))
        self.enterContext(patch.object(dashboard,"BASE",tmp_path/"pbi"))
        dashboard.build()
        pages=tmp_path/"pbi/Flipkart.Report/definition/pages"
        assert len(json.loads((pages/"pages.json").read_text())["pageOrder"])==5
        assert len(list(pages.glob("*/visuals/*/visual.json")))==39

    def test_pipeline_outputs(self):
        root = Path(__file__).resolve().parents[1]
        folder = root / "reports/insights/intelligence"
        db = root / "data/processed/marketplace_analytics.sqlite"
        self.assertTrue(db.is_file(), "Run Phase 6 to create the analytics database.")
        with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as conn:
            counts = [conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in ("products","reviews")]
            self.assertEqual(counts, [20000,170672])
            checks = (root/"sql/data_quality.sql").read_text(encoding="utf-8")
            self.assertTrue(all(count == 0 for _, count in conn.execute(checks)))
        catalogue = pd.read_csv(folder/"catalogue.csv",usecols=["uniq_id","performance_score"])
        self.assertEqual(catalogue.uniq_id.nunique(), counts[0])
        self.assertEqual(catalogue.performance_score.count(),1839)
        grouped = pd.read_csv(folder/"review_summary.csv",usecols=["reviews"])
        self.assertEqual(grouped.reviews.sum(), counts[1])

    def test_saved_pbix(self):
        root = Path(__file__).resolve().parents[1]
        files = list(root.rglob("Flipkart-Marketplace-Intelligence.pbix"))
        self.assertTrue(any(f.is_file() and f.stat().st_size > 0 for f in files),
                        "Expected a nonempty Flipkart-Marketplace-Intelligence.pbix inside the project.")
