# CommerceIQ — Business Intelligence System

**Business intelligence and decision support using historical Olist marketplace data, with reproducible data auditing, analytical tables, and a planned Excel dashboard.**

CommerceIQ explores sales performance, customer purchasing, seller activity,
delivery reliability, and customer satisfaction. The aim is to turn transaction
data into consistent KPIs and evidence that supports business decisions.

The Python pipeline provides a repeatable audit, cleaned analytical tables, and
independent checks for the supplied extract. Planned Excel reporting will present
sales, customers, and operations through consistent KPIs and interactive views.

**Project documentation:** [Business questions and KPIs](03_business_analysis/business_questions_and_kpis.md)
 · [Data quality report](12_reports/data_quality_report/audit.md)

## Project overview

| Area | Scope |
| --- | --- |
| Domain | E-commerce marketplace analytics |
| Data | Olist Brazilian e-commerce and marketing extracts |
| Purchase observation window | September 2016–October 2018 |
| Planned reporting tools | Excel, Power Query, PivotTables, and Power Pivot |
| Supporting implementation | Python and pandas for auditing, cleaning, and reconciliation |
| Intended users | Management, category teams, logistics, customer experience, and seller management |

The analysis is organized around six business questions:

1. How do delivered sales and order volumes change over time?
2. Which categories and customer states contribute most to sales?
3. Where are late deliveries most common?
4. How do customer reviews differ between late and on-time orders?
5. What share of purchasing customers buy more than once?
6. Which sellers combine substantial sales with weak associated service outcomes?

## Current status

| Deliverable | Status |
| --- | --- |
| Business questions and KPI definitions | Documented |
| Python audit and cleaning pipeline | Implemented and run on the local extract |
| Audit reports and reconciliation checks | Included |
| Focused Python tests | Four tests passing at initial publication |
| Excel workbook and dashboard | Planned |
| SQL, statistics, machine learning, and Streamlit extensions | Future work |

## KPI framework

| KPI | Definition |
| --- | --- |
| Delivered merchandise value (GMV) | Sum of item prices for delivered orders, excluding freight |
| Delivered orders | Distinct orders with delivered status |
| Average order value (AOV) | Delivered GMV divided by delivered orders |
| Late-delivery rate | Late delivered orders divided by delivered orders eligible for timing analysis |
| Average order review score | Mean of order-level average valid review scores for reviewed delivered orders |
| Repeat-customer rate | Customers with at least two delivered orders divided by purchasing customers in the selected period |

Results use purchase-date cohorts. Late delivery compares actual and promised
calendar dates; missing or invalid dates are excluded and reported. Repeat
purchasing uses `customer_unique_id`. Items, payments, and reviews are summarized
independently before order-level joins to prevent inflated totals.

See the [full KPI specification](03_business_analysis/business_questions_and_kpis.md)
for eligibility, coverage, attribution, and aggregation rules.

## Data and reproducibility

Raw datasets and generated data tables remain local and are excluded from Git.
The repository includes documentation, code, tests, and audit reports for the
original local extract.

The Python audit requires all eleven source files. E-commerce and marketing
remain separate analytical tracks. Follow the
[data setup instructions](02_data/README.md) for names and directory placement.

The Python process:

- Profiles schemas, missing values, source keys, numeric ranges, and dates.
- Checks declared relationships and records individual quality exceptions.
- Preserves incomplete records and removes only redundant exact geolocation rows.
- Builds separate order-level and item-level analytical tables.
- Reconciles merchandise value in integer cents.
- Records source-file SHA-256 hashes to verify raw inputs remain unchanged.

The committed [audit report](12_reports/data_quality_report/audit.md) records 21
passing acceptance checks for the original run. Regenerate reports when using
different or updated source files.

## Run the Python audit

Python 3.11 and pandas 2.3.3 were used for validation. From a terminal:

```powershell
git clone https://github.com/CodeByHassanX/CommerceIQ-Business-Intelligence-System.git
cd CommerceIQ-Business-Intelligence-System
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Place the datasets according to [02_data/README.md](02_data/README.md), then run:

```powershell
.\.venv\Scripts\python.exe 06_python/scripts/audit_and_clean.py
.\.venv\Scripts\python.exe -m unittest discover -s 11_testing -p "test_*.py" -v
```

The script reads from `02_data/raw` and writes analytical CSVs to
`02_data/processed`. Rerunning replaces generated tables and audit reports.
Import identifiers and ZIP prefixes as text in downstream tools; use `*_cents`
columns for exact monetary sums and divide by 100 for BRL display.

## Repository guide

| Location | Contents |
| --- | --- |
| [02_data/README.md](02_data/README.md) | Local source-data setup |
| [03_business_analysis](03_business_analysis) | Business overview, questions, and KPI contract |
| [06_python/scripts](06_python/scripts) | Reproducible audit and cleaning script |
| [11_testing](11_testing) | Focused cleaning and KPI-rule tests |
| [12_reports/data_quality_report](12_reports/data_quality_report) | Human-readable report, JSON profile, and record-level exceptions |

## Interpretation and limitations

- The extract describes historical transactions and recorded outcomes; it is not
  a live view of marketplace performance.
- GMV represents merchandise transaction value. The supplied fields do not
  establish marketplace revenue, profit, operating costs, or marketing ROI.
- Missing delivery dates and reviews affect metric coverage and must remain visible.
- Order-level delivery and review outcomes cannot establish individual seller
  responsibility in multi-seller orders.
- Boundary periods have incomplete coverage. Compare like-for-like periods and
  distinguish observed associations from causal explanations.

## Roadmap

The next deliverable is a validated Excel workbook with Power Query preparation,
sales and customer analysis, operations reporting, and an interactive dashboard.
Later extensions can add a SQL analytical layer, deeper statistical analysis,
delivery-risk modeling, a Streamlit application, and recurring report automation.
These extensions will build on the documented KPI definitions and quality checks.
