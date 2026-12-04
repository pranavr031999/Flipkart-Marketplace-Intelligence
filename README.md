
# Flipkart Marketplace Intelligence & Product Analytics

An end-to-end data analytics portfolio project exploring Flipkart's e-commerce product catalogue, pricing patterns, brand and category performance, customer review sentiment, and product recommendations.

Built using **Python, SQL, SQLite, Scikit-learn, Jupyter Notebook and Power BI**, this project demonstrates a complete analytics workflow, from raw data preparation to business insights and interactive dashboard development.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Dashboard Preview](#dashboard-preview)
- [Key Project Metrics](#key-project-metrics)
- [Business Analysis and Findings](#business-analysis-and-findings)
- [Machine Learning](#machine-learning)
- [Technology Stack](#technology-stack)
- [Project Workflow](#project-workflow)
- [Repository Structure](#repository-structure)
- [Dataset Sources](#dataset-sources)
- [Installation and Execution](#installation-and-execution)
- [Power BI Dashboard](#power-bi-dashboard)
- [Testing](#testing)
- [Limitations](#limitations)
- [License](#license)

---

## Project Overview

This project analyses two publicly available Flipkart-related datasets:

1. **Product Catalogue:** Product listings containing titles, categories, brands, prices, ratings and specifications.
2. **Customer Reviews:** Product review information containing review titles, summaries, ratings and source-provided sentiment labels.

The objective is to transform raw e-commerce data into meaningful insights through data cleaning, exploratory analysis, SQL querying, machine learning and interactive Power BI visualizations.

### Key Objectives

- Understand product catalogue distribution across categories and brands.
- Analyse product pricing, discounts and price variations.
- Evaluate available product ratings and develop a product scoring mechanism.
- Analyse customer review sentiment and recurring complaint themes.
- Develop machine learning models for sentiment classification.
- Build an interactive five-page Power BI dashboard.

---

## Dashboard Preview

The Power BI dashboard contains five pages designed to present different aspects of the analysis.

### 1. Product Overview

![Product Overview](powerbi/screenshots/01-product-overview.png)

Provides an overview of catalogue size, brands, categories and product distribution.

### 2. Pricing and Discounts

![Pricing and Discounts](powerbi/screenshots/02-pricing-discounts.png)

Explores product price ranges, discounts and pricing variations.

### 3. Brands and Categories

![Brands and Categories](powerbi/screenshots/03-brands-categories.png)

Compares brand and category distribution using interactive visualizations.

### 4. Customer Reviews

![Customer Reviews](powerbi/screenshots/04-customer-reviews.png)

Presents review sentiment distribution and recurring customer complaint themes.

### 5. Product Shortlist

![Product Shortlist](powerbi/screenshots/05-product-shortlist.png)

Displays eligible products ranked using a weighted scoring mechanism.

---

## Key Project Metrics

| Metric | Result |
|---|---:|
| Product Listings | 20,000 |
| Brands | 3,369 |
| Cleaned Review Records | 170,672 |
| Exact Duplicate Reviews Removed | 34,375 |
| Quarantined Review Records | 5 |
| Listings with Prices | 19,922 |
| Listings with Ratings | 1,849 |
| Listings Eligible for Product Scoring | 1,839 |
| Negative Reviews Mentioning Quality or Defects | 3,571 |

These are results from the analysed dataset, not live Flipkart marketplace statistics.

---

## Business Analysis and Findings

### Product Catalogue Analysis

- The catalogue contains 20,000 product listings.
- Clothing is the largest category, with 6,198 listings.
- Of 19,922 priced listings, the median offered price is ₹550.
- The mean offered price is ₹1,973.40.

The median and mean together help explain the distribution of product prices.

### Product Rating and Scoring

Only 1,849 listings have an available rating, and 1,839 are eligible for the composite product score.

The scoring mechanism uses three weighted components:

| Component | Weight |
|---|---:|
| Normalized Product Rating | 60% |
| Discount | 20% |
| Relative Price within Category | 20% |

The shortlist should be interpreted alongside its limited rating coverage.

### Customer Review Analysis

- The cleaned review dataset contains 170,672 records.
- 34,375 exact duplicate reviews were removed.
- Five records were quarantined during cleaning.
- 3,571 negative-labelled reviews mention quality or defect-related keywords.

Customer complaint themes are based on review text and should not automatically be interpreted as verified product defects.

---

## Machine Learning

The project includes a sentiment classification experiment using two machine learning algorithms:

1. Logistic Regression
2. Multinomial Naive Bayes

### Model Development

- Normalized duplicate texts were removed.
- Conflicting labels were excluded.
- Stratified training and validation splits were used.
- TF-IDF vectorization was fitted on training text.
- Validation macro F1 was used for model selection.

Logistic Regression was selected over Multinomial Naive Bayes in the reference experiment.

### Test Results

| Evaluation Metric | Result |
|---|---:|
| Test Accuracy | 86.24% |
| Test Macro F1 | 0.719 |
| Test Text Records | 21,923 |

The sentiment labels are provided by the source dataset. These results measure performance against those labels, not independently verified customer opinions.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Data processing and analysis |
| Pandas | Data manipulation |
| SQLite | Relational database management |
| SQL | Business queries and data quality checks |
| Scikit-learn | Machine learning and sentiment classification |
| TF-IDF | Text feature extraction |
| Jupyter Notebook | Exploratory analysis |
| Power BI | Interactive dashboards |
| Git & GitHub | Version control and project publishing |
| GitHub Actions | Automated testing |

---

## Project Workflow

```mermaid
flowchart TD
    A[Raw Product and Review Datasets]
    B[Data Inspection and Cleaning]
    C[SQLite Database]
    D[Exploratory Data Analysis]
    E[SQL Business Analysis]
    F[Sentiment Classification]
    G[Product Scoring]
    H[Power BI Dashboard]
    I[Business Insights]

    A --> B
    B --> C
    B --> D
    C --> E
    B --> F
    D --> G
    D --> H
    E --> I
    F --> I
    G --> H
    H --> I
```

---

## Repository Structure

```text
Flipkart-Marketplace-Intelligence/
│
├── .github/
│   └── workflows/
│       └── tests.yml
│
├── notebooks/
│   ├── 01_data_understanding.ipynb
│   ├── 02_exploratory_data_analysis.ipynb
│   └── 03_sentiment_analysis.ipynb
│
├── powerbi/
│   ├── screenshots/
│   └── phase9/
│       └── dashboard_guide.md
│
├── reports/
│   └── figures/
│       └── eda/
│
├── sql/
│   ├── schema.sql
│   ├── data_quality.sql
│   └── business_analysis.sql
│
├── src/
│   ├── analyze_data.py
│   ├── clean_data.py
│   ├── database.py
│   └── ...
│
├── tests/
│
├── main.py
├── requirements.txt
├── README.md
└── LICENSE
```

Raw datasets, generated database files and the saved Power BI report are intentionally excluded from the public source repository.

---

## Dataset Sources

The project uses the following publicly available datasets.

**1. Flipkart Product Catalogue**

[PromptCloud Flipkart Products Dataset – Kaggle](https://www.kaggle.com/datasets/PromptCloudHQ/flipkart-products)

**2. Flipkart Customer Reviews**

[Flipkart Product Customer Reviews Dataset – Kaggle](https://www.kaggle.com/datasets/niraliivaghani/flipkart-product-customer-reviews-dataset)

Download both datasets and place the CSV files inside:

```text
data/
└── raw/
    ├── flipkart_com-ecommerce_sample.csv
    └── Dataset-SA.csv
```

The original datasets are not included in this repository. Their respective providers' terms apply.

---

## Installation and Execution

### Prerequisites

- Windows
- Python 3.11
- Git
- Power BI Desktop (for dashboard reproduction)

### Step 1: Clone the Repository

```bash
git clone https://github.com/YOUR-USERNAME/Flipkart-Marketplace-Intelligence.git
cd Flipkart-Marketplace-Intelligence
```

Replace `YOUR-USERNAME` with your GitHub username.

### Step 2: Create a Virtual Environment

```powershell
py -3.11 -m venv .venv
```

### Step 3: Install Dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Step 4: Download the Datasets

Download both datasets from the links above and place them inside `data/raw/` using the specified filenames.

### Step 5: Run the Complete Pipeline

```powershell
.\.venv\Scripts\python.exe main.py all
```

### Run Individual Pipeline Stages

The pipeline also supports individual stages:

```powershell
python main.py inspect
python main.py clean
python main.py analyze
python main.py database
python main.py train
python main.py score
python main.py dashboard
```

Refer to the source code and notebooks for implementation details.

---

## Power BI Dashboard

After running the pipeline:

1. Open the generated Power BI project in `powerbi/phase9/project/Flipkart.pbip` using Power BI Desktop.
2. Refresh the report.
3. Explore all five dashboard pages.
4. Review the measures, slicers and visualizations.

Refer to `powerbi/phase9/dashboard_guide.md` for dashboard documentation and verification instructions.

Generated Power BI project files and `.pbix` files are kept locally and are not committed to this repository.

---

## Testing

The project includes nine checks.

### Local Testing

Run the complete local test suite after preparing the required datasets and Power BI report:

```powershell
.\.venv\Scripts\python.exe main.py test
```

### GitHub Actions

GitHub Actions automatically runs seven fixture-based tests on:

- Push events
- Pull requests

The remaining two checks require locally generated datasets and the saved Power BI report.

---

## Limitations

- The product catalogue and customer review datasets do not contain verified common product identifiers.
- Review sentiment is analysed at the review-source title level.
- Brand-level review sentiment cannot be reliably inferred without verified product matching.
- Product scoring is limited by the availability of ratings.
- Source-provided sentiment labels are not independently verified.
- The project does not contain actual sales, transactions or order-volume data.

These limitations are considered when interpreting the analytical results.

---

## License

This project's code is released under the [MIT License](LICENSE).

The source datasets remain subject to their respective providers' terms.

---

## Author

**Pranav Ved**

Data Analytics | Python | SQL | Power BI | Machine Learning

GitHub: https://github.com/pranavr031999
