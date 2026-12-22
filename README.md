# 🌙 Zippto Intelligence

### Business Intelligence & Unit Economics Platform for Late-Night Grocery Delivery

Zippto Intelligence is a data-driven business intelligence platform designed to evaluate the profitability, operational performance, customer behaviour, and free-delivery experiment outcomes of a late-night grocery delivery business.

## 1. Business Problem

Determine whether midnight-to-4 AM grocery delivery operations are financially sustainable and identify the factors influencing profitability.

## 2. Project Objectives

- Compare night and day delivery performance.
- Calculate contribution margins and unit economics.
- Evaluate free-delivery experiment outcomes.
- Measure customer retention and repeat purchasing.
- Compare financial performance across four cities.
- Analyze refunds and data quality.
- Generate evidence-backed business recommendations.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Data processing and analysis |
| Pandas & NumPy | Data manipulation |
| SciPy | Statistical analysis |
| SQL & DuckDB | Data querying |
| Plotly | Interactive visualizations |
| Streamlit | Interactive dashboard |
| Git & GitHub | Version control |

## 4. Key Business Findings

| Metric | Result |
|---|---:|
| Clean delivered orders | 316,981 |
| Post-launch orders | 173,726 |
| Night orders | 29,343 |
| Night order share | 16.89% |
| Night contribution per order after fixed costs | -₹21.52 |
| Day contribution per order | ₹97.17 |
| Night repeat-customer rate | 85.72% |
| Night refund rate | 2.72% |
| Day refund rate | 1.81% |

### Free-Delivery Experiment

The experiment evaluated the impact of free delivery on late-night customer behaviour.

- Night orders per assigned user increased by approximately 14.86%.
- Night GMV per assigned user increased by approximately 15.10%.
- Night variable contribution per assigned user decreased by ₹12.48.
- The conversion-rate difference was not statistically significant.

The results indicate that higher order volume does not necessarily translate into improved contribution economics.

## 5. Project Architecture

```text
Zippto-Intelligence/
│
├── dashboard/
│   └── app.py
│
├── data/
│   ├── processed/
│   │   └── data_quality_audit.json
│   ├── README.md
│   └── questions.md
│
├── reports/
│   ├── business_answers.md
│   └── business_results.json
│
├── src/
│   ├── analyze_business.py
│   ├── clean_data.py
│   └── inspect_data.py
│
├── sql/
├── tests/
├── requirements.txt
├── .gitignore
└── README.md
```

## 6. Dashboard Features

- Executive business overview.
- Night versus day performance.
- City-level financial comparison.
- Free-delivery experiment analysis.
- Weekly experiment trends.
- Refund analysis.
- Store economics.
- Data-quality validation.

## 7. Installation and Execution

Clone the repository:

```bash
git clone https://github.com/ruchithaseelam209-sketch/zippto-intelligence.git
cd zippto-intelligence
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the dashboard:

```bash
streamlit run dashboard/app.py
```

The dashboard requires the generated business results and data-quality audit JSON files. Raw competition datasets are not included in this deployment package.

## 8. Methodology and Validation

The analysis includes:

- Data cleaning and duplicate detection.
- Timestamp classification and validation.
- Financial reconciliation.
- Fixed store-cost allocation.
- Customer-level experiment analysis.
- Welch's statistical tests.
- Customer-clustered regression.
- Weekly treatment-effect analysis.
- Refund sensitivity analysis.

Financial figures are analytical estimates based on the configured cost assumptions, not audited accounting profit.

## 9. Data Availability

Competition datasets are subject to their original usage and redistribution restrictions. Obtain authorized data separately and follow the project's data preparation process before running the complete analysis.

## 10. Project Status

Business analysis and interactive dashboard implemented. GitHub version control established. Cloud deployment preparation in progress.