"""Train on distinct normalized texts, select on validation, evaluate once on test."""
from pathlib import Path
import re
import unicodedata

from threadpoolctl import threadpool_limits
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, ConfusionMatrixDisplay, f1_score
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/model_evaluation"
LABELS = ["negative","neutral","positive"]


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).casefold().replace("’", "'")
    return " ".join(re.sub(r"[^\w\s']+", " ", text).split())


def distinct_texts(frame):
    data = frame.assign(text=frame.review_text.map(normalize))
    data = data[data.text.ne("")]
    consistent = data.groupby("text").sentiment.transform("nunique").eq(1)
    return data.loc[consistent, ["text","sentiment"]].drop_duplicates("text")


def train():
    with threadpool_limits(limits=1):
        _train()


def _train():
    OUT.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(ROOT/"data/processed/reviews.csv", usecols=["review_text","sentiment"])
    data = distinct_texts(raw)
    dev, test = train_test_split(data,test_size=.2,stratify=data.sentiment,random_state=42)
    fit, valid = train_test_split(dev,test_size=.2,stratify=dev.sentiment,random_state=42)
    scores, candidates = {}, {}
    for name, clf in [("logistic", LogisticRegression(class_weight="balanced",max_iter=400,solver="lbfgs",random_state=42,tol=.001)), ("naive_bayes",MultinomialNB(alpha=.25))]:
        pipe = Pipeline([("tfidf",TfidfVectorizer(ngram_range=(1,2),min_df=2,max_features=45000,sublinear_tf=True)),("classifier",clf)])
        pipe.fit(fit.text,fit.sentiment)
        scores[name] = f1_score(valid.sentiment,pipe.predict(valid.text),average="macro")
        candidates[name] = pipe
    winner = max(scores,key=scores.get)
    model = candidates[winner].fit(dev.text,dev.sentiment)
    predictions = model.predict(test.text)
    report = classification_report(test.sentiment,predictions,labels=LABELS,output_dict=True,zero_division=0)
    pd.DataFrame({k:v for k,v in report.items() if k != "accuracy"}).T.to_csv(OUT/"test_metrics.csv")
    pd.DataFrame([{"model":winner,"test_texts":len(test),"accuracy":report["accuracy"],"macro_f1":report["macro avg"]["f1-score"]}]).to_csv(OUT/"test_summary.csv",index=False)
    pd.Series(scores,name="validation_macro_f1").to_csv(OUT/"comparison.csv")
    pd.DataFrame({k:v.sentiment.value_counts() for k,v in dict(raw=raw,unique_consistent=data,train=fit,validation=valid,test=test).items()}).to_csv(OUT/"class_counts.csv")
    ConfusionMatrixDisplay.from_predictions(test.sentiment,predictions,labels=LABELS,cmap="Blues",values_format="d")
    plt.tight_layout()
    plt.savefig(OUT/"confusion_matrix.png",dpi=140)
    plt.close()
    joblib.dump(model,OUT/"sentiment.joblib",compress=3)
    joblib.dump(model.named_steps["tfidf"],OUT/"vectorizer.joblib",compress=3)
    print(f"{winner}: held-out accuracy {report['accuracy']:.4f}, macro F1 {report['macro avg']['f1-score']:.4f}; {len(test)} test texts")


def predict(text: str) -> str:
    cleaned = normalize(text)
    if not cleaned:
        raise ValueError("Enter a review containing words.")
    return str(joblib.load(OUT/"sentiment.joblib").predict([cleaned])[0])
