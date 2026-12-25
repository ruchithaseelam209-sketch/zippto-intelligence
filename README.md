# 🌙 Zippto Intelligence

### Night-time Grocery Delivery Analytics, Unit Economics & Experimentation

**India AI Open --- Round 2 \| Data Analyst (Gen AI)**

[![Live
Dashboard](https://img.shields.io/badge/Live%20Dashboard-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://zippto-intelligence.streamlit.app)
[![Source
Code](https://img.shields.io/badge/Source-GitHub-181717?logo=github)](https://github.com/ruchithaseelam209-sketch/zippto-intelligence)

> An end-to-end analytics project evaluating the financial
> sustainability and operating performance of Zippto's midnight-to-4 AM
> grocery delivery service, including a randomized free-delivery
> experiment.

## 1. Project at a glance

Zippto operates a 10-minute grocery delivery service across Bengaluru,
Gurugram, Hyderabad and Mumbai. This project investigates whether
late-night operations create sustainable contribution after accounting
for order-level costs and fixed store-night expenses.

The work combines data preparation, financial modelling, statistical
experimentation, reporting, forecasting, an interactive Streamlit
dashboard and a natural-language analytical question interface.

**Primary business question:** Can Zippto's midnight-to-4 AM service
grow sustainably, and how should the business adjust its operating model
and delivery incentives?

### Quick links

-   **[Open the live
    dashboard](https://zippto-intelligence.streamlit.app)**
-   [Browse the source
    code](https://github.com/ruchithaseelam209-sketch/zippto-intelligence/tree/main/src)
-   [Business questions and answers](reports/business_answers.md)
-   [Business results (JSON)](reports/business_results.json)
-   [CFO memo (Markdown)](reports/cfo_memo.md) · [CFO memo
    (PDF)](reports/cfo_memo.pdf)
-   [AI judgment and verification](reports/ai_judgment.md)
-   [Four-week demand forecast](reports/four_week_demand_forecast.md)
-   [Night-user daytime
    analysis](reports/night_user_daytime_analysis.md)
-   [Data-quality audit](data/processed/data_quality_audit.json)
-   [Deployment operations](reports/deployment_operations.md)
-   [Analysis notebook](notebooks/Zippto_Night_Owl_Analysis.ipynb) ---
    included in the local project; becomes available from GitHub after
    the notebook is committed and pushed.

## 2. Executive findings

The following figures are from the project's published analytical
outputs and use the configured competition cost assumptions.

### Operating performance

  Metric                                           Result
  --------------------------------------------- ---------
  Clean delivered orders                          316,981
  Post-launch orders                              173,726
  Post-launch night orders (00:00--03:59 IST)      29,343
  Post-launch day orders                          144,383
  Night share of post-launch orders                16.89%
  Night average order value                       ₹475.08
  Day average order value                         ₹575.30
  Night on-time delivery rate                      80.31%
  Day on-time delivery rate                        66.58%
  Night repeat-customer rate                       85.72%

### Unit economics

  Metric                                              Result
  ------------------------------------------- --------------
  Night variable contribution per order               ₹48.71
  Night fully loaded contribution per order          -₹21.52
  Day contribution per order                          ₹97.17
  Total night fully loaded contribution         -₹631,513.43

Night orders have positive variable contribution on average, but the
allocated fixed store-night costs make the overall night contribution
negative under the model assumptions.

### Free-delivery experiment

  Metric                                               Control   Free delivery
  ------------------------------------------------- ---------- ---------------
  Assigned customers                                    20,902          21,098
  Night orders per assigned customer                  0.650129        0.746706
  Contribution per assigned customer                    ₹40.30          ₹27.82
  Fully loaded contribution per assigned customer       -₹5.41         -₹24.58

Night orders per assigned customer increased by approximately
**14.85%**, while variable contribution per assigned customer decreased
by approximately **30.96%**. The conversion-rate difference was
approximately +0.35 percentage points and was not statistically
significant (p ≈ 0.377).

**Business interpretation:** Order growth should not be treated as
success on its own. Incentives need to be evaluated against incremental
contribution and the full cost of serving the order.

## 3. Business objectives and scope

The project addresses these analytical objectives:

1.  Inspect and clean operational order data, documenting issues and
    row-level reconciliation.
2.  Standardise city names and convert mixed timestamp sources to IST.
3.  Separate delivered orders, cancellations, test orders and refund
    records appropriately.
4.  Calculate order-level variable contribution and fully loaded
    store-night economics.
5.  Compare day and night performance, cities and hour bands.
6.  Answer the 12 competition business questions.
7.  Evaluate the randomized free-delivery experiment using
    customer-level outcomes.
8.  Validate findings with statistical tests, confidence intervals and
    regression/trend analyses.
9.  Present results in a filterable business dashboard.
10. Extend the analysis with four-week demand forecasting, daytime
    behaviour of night users and an ask-your-data interface.

## 4. Data and definitions

The original competition data includes approximately 340,000 raw order
rows and supporting customer, store, rider, experiment-assignment and
cost information.

  -----------------------------------------------------------------------
  Input                               Purpose
  ----------------------------------- -----------------------------------
  `orders.csv`                        Order transactions, timestamps,
                                      status, GMV, discounts, delivery
                                      fees and delivery performance

  `customers.csv`                     Customer dimension

  `stores.csv`                        Store dimension and operating
                                      attributes

  `riders.csv`                        Rider dimension

  `experiment_assignment.csv`         Customer-level experiment group
                                      assignment

  `cost_sheet.json`                   Financial assumptions

  `cost_rider_by_hour.csv`            Hour-specific rider cost
                                      assumptions

  `questions.md`                      Competition business questions and
                                      definitions
  -----------------------------------------------------------------------

The night window is **00:00--03:59 IST**. The post-launch analysis
begins at **28 September 2026, 00:00 IST**. The analysis covers
Bengaluru, Gurugram, Hyderabad and Mumbai.

Competition data is subject to its original usage and redistribution
restrictions. Raw datasets are intentionally not distributed in this
public repository. Obtain authorised copies separately and follow the
preparation workflow before attempting full reproduction.

## 5. Methodology

### Data quality and preparation

The cleaning and validation work addresses:

-   Duplicate order identifiers and duplicate records.
-   Test orders.
-   Cancelled orders.
-   City-name variations.
-   Mixed IST-naive and UTC timestamps.
-   Refund records represented as negative transactions.
-   Reconciliation between raw and cleaned populations.

Selected audit results:

  Audit item                                          Rows
  ---------------------------------------------- ---------
  Raw order rows                                   340,249
  Test rows identified                                 917
  Cancelled rows excluded after test filtering       8,762
  Duplicate delivered rows removed                   3,461
  Duplicate refund rows removed                        123
  Clean delivered orders                           316,981
  Clean refund rows                                 10,005

The full audit is available in
[`data/processed/data_quality_audit.json`](data/processed/data_quality_audit.json).
These counts describe the recorded cleaning workflow; consult the audit
for the complete reconciliation and definitions.

### Unit economics

Configured assumptions:

  Cost component                             Assumption
  ---------------------------- ------------------------
  Gross margin on goods                             22%
  Packaging                                ₹7 per order
  Night store operating cost     ₹2,300 per store-night

Rider cost varies by hour according to the supplied cost schedule.

The model calculates:

``` text
Net revenue
    = 0.22 × (GMV − Discount) + Delivery Fee

Variable contribution
    = Net revenue − Rider Cost − Packaging Cost

Fully loaded contribution
    = Variable contribution − Allocated Fixed Store Cost
```

The fixed-cost model includes **16 night-enabled stores × 56 nights =
896 store-nights**, including zero-order store-nights. Total allocated
night store cost is **₹2,060,800**.

These are analytical estimates based on configured assumptions, not
audited accounting profit.

### Experiment and statistical validation

The free-delivery analysis compares the assigned customer groups using
customer-level outcomes. The project includes Welch's tests,
two-proportion tests, confidence intervals, Wilson intervals,
customer-clustered regression, weekly treatment-effect analysis,
randomization-balance checks and Holm multiple-testing correction.

The experiment results should be interpreted using the documented
analysis population, outcome definitions and statistical validation
outputs in
[`reports/business_results.json`](reports/business_results.json).

### Refund sensitivity

Refunds are retained for separate analysis and sensitivity checks rather
than being treated as ordinary delivered orders. See the refund analysis
outputs and the business-results report for the documented calculations.

## 6. The 12 business questions

The project answers all 12 competition questions. The complete
question-by-question answers and calculation expressions are in
[`reports/business_answers.md`](reports/business_answers.md); the
machine-readable results are in
[`reports/business_results.json`](reports/business_results.json).

The work covers overall performance, night-versus-day behaviour, city
and hour-band economics, customer repeat behaviour, delivery
performance, refunds, data-quality impacts and the free-delivery
experiment. Refer to the linked report for the exact wording and
corresponding answer for each question.

## 7. Dashboard

The deployed Streamlit application provides these sections:

1.  Executive Overview
2.  Night vs Day
3.  City Performance
4.  Free Delivery Experiment
5.  Statistical Validation
6.  Refund Analysis
7.  Store Economics
8.  Data Quality

The dashboard brings together order and GMV metrics, AOV, contribution,
customer behaviour, city performance, experiment outcomes, refund
patterns, store economics and data-quality findings.

**[Launch Zippto
Intelligence](https://zippto-intelligence.streamlit.app)**

The dashboard source is [`dashboard/app.py`](dashboard/app.py). The
deployment architecture and operational recovery notes are in
[`reports/deployment_operations.md`](reports/deployment_operations.md).

## 8. Bonus work and AI-assisted analytics

### Four-week demand forecast

The forecasting module evaluates demand patterns and produces a
four-week projection. See
[`src/forecast_demand.py`](src/forecast_demand.py), [forecast
report](reports/four_week_demand_forecast.md) and [forecast
results](reports/four_week_demand_forecast.json).

### Daytime behaviour of night users

An additional analysis examines the daytime behaviour of customers who
use the night service. See [analysis
report](reports/night_user_daytime_analysis.md) and
[results](reports/night_user_daytime_analysis.json).

### Ask Your Data

[`src/ask_your_data.py`](src/ask_your_data.py) provides a
natural-language interface for supported questions over configured
analytical sources. It resolves questions and returns answers with
supporting evidence/source information. It should be understood as a
deterministic, evidence-linked question-answering workflow unless a
separate generative model integration is explicitly configured.

### AI judgment

[`reports/ai_judgment.md`](reports/ai_judgment.md) documents where AI
assistance was used, how outputs were checked and an example of an
incorrect result that required correction. AI assistance does not
replace data validation or statistical verification.

## 9. Repository structure

``` text
Zippto-Intelligence/
├── dashboard/
│   └── app.py                         # Streamlit dashboard
├── data/
│   ├── processed/
│   │   └── data_quality_audit.json    # Data-quality audit output
│   ├── cost_sheet.json                # Cost assumptions
│   ├── questions.md                   # Competition questions
│   └── README.md                      # Dataset documentation
├── notebooks/
│   └── Zippto_Night_Owl_Analysis.ipynb # Reproducible analysis notebook
├── reports/
│   ├── ai_judgment.md                 # AI-use and verification notes
│   ├── business_answers.md            # Answers to 12 questions
│   ├── business_results.json          # Machine-readable results
│   ├── cfo_memo.md                    # CFO recommendation
│   ├── cfo_memo.pdf                   # CFO memo PDF
│   ├── deployment_operations.md       # Deployment and operations
│   ├── final_completion_report.json   # Completion report
│   ├── final_submission_audit.json    # Submission audit
│   ├── four_week_demand_forecast.md   # Forecast report
│   ├── four_week_demand_forecast.json # Forecast outputs
│   ├── night_user_daytime_analysis.md # Daytime behaviour report
│   └── night_user_daytime_analysis.json
├── src/
│   ├── analyze_bonus.py               # Additional analysis module
│   ├── analyze_business.py             # Main business and experiment analysis
│   ├── ask_your_data.py                # Natural-language analytical Q&A
│   ├── clean_data.py                   # Data-cleaning utilities
│   ├── forecast_demand.py              # Demand forecasting
│   └── inspect_data.py                 # Dataset inspection
├── tests/
│   └── test_ask_your_data.py           # Q&A tests
├── requirements.txt                   # Python dependencies
└── .gitignore                          # Excluded files and data
```

The notebook shown above was created and its 13 code cells passed the
project's execution harness. It must be committed and pushed before the
notebook link and tree entry resolve in the public GitHub repository.
Local backups and recovery files are not part of the intended public
project structure.

## 10. Source-code guide

  --------------------------------------------------------------------------------------------------
  File                                                           Responsibility
  -------------------------------------------------------------- -----------------------------------
  [`src/clean_data.py`](src/clean_data.py)                       City standardisation, IST timestamp
                                                                 conversion and deduplication
                                                                 utilities

  [`src/inspect_data.py`](src/inspect_data.py)                   Initial dataset inspection

  [`src/analyze_business.py`](src/analyze_business.py)           Input validation, unit economics,
                                                                 business answers, experiment
                                                                 analysis, statistical validation,
                                                                 refund sensitivity and report
                                                                 generation

  [`src/analyze_bonus.py`](src/analyze_bonus.py)                 Additional/bonus analysis code

  [`src/forecast_demand.py`](src/forecast_demand.py)             Forecast model evaluation and
                                                                 four-week demand projection

  [`src/ask_your_data.py`](src/ask_your_data.py)                 Natural-language question handling
                                                                 and evidence-backed answers

  [`dashboard/app.py`](dashboard/app.py)                         Interactive Streamlit dashboard

  [`tests/test_ask_your_data.py`](tests/test_ask_your_data.py)   Automated tests for the
                                                                 question-answering component
  --------------------------------------------------------------------------------------------------

There is currently no populated `sql/` directory or published SQL query
collection in this repository. The documented analytical implementation
is Python-based.

## 11. CFO recommendation

The results do not support treating night-time order growth as proof of
profitability. Average night variable contribution is positive, but
fully loaded contribution is negative after allocating fixed store-night
costs. The free-delivery test increased order frequency but reduced
contribution per assigned customer.

The decision implication is to avoid blanket free delivery and evaluate
targeted interventions against incremental contribution, city/store
economics, service quality and fixed-cost utilisation. The detailed
recommendation and supporting context are in the [CFO
memo](reports/cfo_memo.md) and [PDF version](reports/cfo_memo.pdf).

## 12. Setup and execution

### Requirements

-   Python environment compatible with the versions in
    `requirements.txt`.
-   Git.
-   Authorised access to the original competition datasets.
-   Required input files prepared according to the project's data
    preparation process.

### Clone the repository

``` bash
git clone https://github.com/ruchithaseelam209-sketch/zippto-intelligence.git
cd zippto-intelligence
```

### Create and activate a virtual environment (Windows PowerShell)

``` powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Run the dashboard

``` powershell
streamlit run dashboard/app.py
```

The dashboard's deployed configuration retrieves operational data from a
separately maintained private data repository. A local run may require
the appropriate authorised data files and configuration; do not place
credentials in source code or commit them.

### Run analytical workflows

The analysis scripts depend on the expected input files and project
configuration. Review each script's input-loading logic and the data
preparation documentation before running it. Do not assume that the
public repository alone contains the restricted source datasets.

### Open the notebook

Open `notebooks/Zippto_Night_Owl_Analysis.ipynb` in VS Code with the
Jupyter extension or in Jupyter Notebook/JupyterLab, select an
environment with the project dependencies, and provide the authorised
prepared data files. The notebook's code cells have passed the project's
execution harness; native Jupyter UI execution is a separate
verification.

## 13. Deployment and data security

The live dashboard is hosted on Streamlit Community Cloud. The public
GitHub repository contains application code and publishable reports.
Operational data is stored in a separate private GitHub repository and
accessed by the deployed app using a read-only token held in Streamlit
Cloud Secrets.

Security practices:

-   Never commit access tokens or secrets.
-   Keep restricted competition data out of the public repository unless
    redistribution is authorised.
-   Use the minimum required private-repository permissions.
-   Keep local backups, logs and recovery artifacts out of commits.
-   Review staged files before every commit and push.

See
[`reports/deployment_operations.md`](reports/deployment_operations.md)
for deployment configuration and maintenance notes.

## 14. Validation and limitations

Validation performed includes data-quality reconciliation, financial
checks, statistical tests, comparison of recalculated metrics with
published outputs, and automated tests for the ask-your-data component.
The notebook's 13 code cells passed the custom execution harness.

The reported profitability depends on the configured cost assumptions
and allocation method. Results are analytical estimates, not audited
accounting statements. Full reproduction requires authorised source
datasets and the expected prepared inputs. Dashboard availability does
not mean the restricted datasets are publicly downloadable.

## 15. Project status

  Component                                   Status
  ------------------------------------------- -----------------------------------------
  Data cleaning and quality audit             Implemented
  Business analysis and 12-question report    Implemented
  Unit economics and store-night allocation   Implemented
  Randomized experiment analysis              Implemented
  Statistical validation                      Implemented
  Streamlit dashboard                         Deployed
  CFO memo                                    Available
  Four-week demand forecast                   Implemented
  Night-user daytime analysis                 Available
  Ask Your Data workflow                      Implemented
  Jupyter notebook                            Created; 13 code cells execution-tested
  Public source repository                    Available

------------------------------------------------------------------------

**Live application:**
[zippto-intelligence.streamlit.app](https://zippto-intelligence.streamlit.app)\
**GitHub repository:**
[ruchithaseelam209-sketch/zippto-intelligence](https://github.com/ruchithaseelam209-sketch/zippto-intelligence)

**Data notice:** Competition datasets remain subject to their original
usage and redistribution restrictions. Obtain authorised data separately
before reproducing the complete analysis.
