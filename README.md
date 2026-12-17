# CommerceIQ — Business Intelligence System

**A practical business intelligence project using historical Olist marketplace data, with a guided 14-day Excel learning plan and a reproducible Python data audit.**

CommerceIQ explores sales performance, customer purchasing, seller activity,
delivery reliability, and customer satisfaction. The aim is to turn transaction
data into consistent KPIs and evidence that supports business decisions.

The Excel track follows the work from business understanding to an interactive
dashboard. The accompanying Python pipeline provides a repeatable audit, cleaned
analytical tables, and independent checks for the supplied extract.

**Start here:** [14-day Excel self-study guide](04_excel/EXCEL_14_DAY_SELF_STUDY_GUIDE.md)
 · [Business questions and KPIs](03_business_analysis/business_questions_and_kpis.md)
 · [Data quality report](12_reports/data_quality_report/audit.md)

## Project overview

| Area | Scope |
| --- | --- |
| Domain | E-commerce marketplace analytics |
| Data | Olist Brazilian e-commerce and marketing extracts |
| Purchase observation window | September 2016–October 2018 |
| Main learning track | Excel, Power Query, PivotTables, and Power Pivot |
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
| 14-day Excel guide and separate Day 1 walkthrough | Available |
| Python audit and cleaning pipeline | Implemented and run on the local extract |
| Audit reports and reconciliation checks | Included |
| Focused Python tests | Four tests passing at initial publication |
| Completed Excel workbook and dashboard | Planned; to be built using the guide |
| SQL, statistics, machine learning, and Streamlit extensions | Future work |

The learning guide is available; completion of the Excel exercises and dashboard
remains a separate deliverable.

## 14-day Excel plan

Follow the [complete self-study guide](04_excel/EXCEL_14_DAY_SELF_STUDY_GUIDE.md)
for instructions, formulas, Power Query examples, checkpoints, and daily checklists.
Each day represents a learning stage; take additional sessions where needed.

| Day | Focus | Skills and activities | Expected deliverable |
| --- | --- | --- | --- |
| 1 | Business understanding | Problem statement, stakeholders, decisions, and KPI definitions | Business understanding sheet |
| 2 | Data understanding | Columns, data types, primary and foreign keys, relationships | Data dictionary and source connections |
| 3 | Data quality assessment | Missing values, duplicate keys, invalid values, date inconsistencies | Data quality audit log |
| 4 | Data cleaning | Text and date functions, explicit types, Power Query cleaning steps | Reusable cleaning queries |
| 5 | Data transformation | IF, IFS, AND, OR, IFERROR, calculated columns, delivery flags | Analytical fields and formula practice |
| 6 | Data integration | VLOOKUP, XLOOKUP, INDEX-MATCH, grouped summaries, safe merges | Order-level and item-level tables |
| 7 | Business KPI calculations | SUMIFS, COUNTIFS, AVERAGEIFS, SUMPRODUCT, consistent date filters | KPI calculation sheet |
| 8 | Sales analysis | Monthly trends, growth, category and product performance | Sales PivotTables and charts |
| 9 | Customer analysis | Person identity, repeat purchases, geography, purchasing patterns | Customer analysis sheet |
| 10 | Logistics and operations | Delivery duration, delays, cancellations, seller-associated outcomes | Operations analysis sheet |
| 11 | Financial and statistical analysis | Payments, freight, distributions, quartiles, outlier review | Financial and statistical summaries |
| 12 | Advanced Excel | Power Pivot, DAX measures, dynamic arrays, scenarios, Goal Seek | Data Model and hypothetical scenario exercise |
| 13 | Dashboard development | PivotCharts, slicers, timelines, KPI cards, shared filters | Interactive dashboard |
| 14 | Validation and documentation | Reconciliation, refresh testing, findings, handover instructions | Checked and documented workbook |

Save your workbook as `04_excel/workbooks/CommerceIQ_Excel_Project.xlsx` and
screenshots under `04_excel/screenshots`. Create these folders if they are absent
after cloning; Git does not retain empty directories.

The full Excel route assumes a Windows desktop edition with Power Query and
Power Pivot available. Features depend on the installed edition. The guide
includes alternatives for selected lookup and grouping tasks.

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

The main Excel exercises start with eight e-commerce files. Geolocation and
marketing are optional Excel extensions. The Python audit requires all eleven
source files. Follow the [data setup instructions](02_data/README.md) for names
and directory placement.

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
| [01_documentation](01_documentation) | Audit and cleaning walkthrough |
| [02_data/README.md](02_data/README.md) | Local source-data setup |
| [03_business_analysis](03_business_analysis) | Business overview, questions, and KPI contract |
| [04_excel](04_excel) | Full Excel learning guide and Day 1 instructions |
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

The next deliverable is a validated Excel workbook built from the learning plan.
Later extensions can add a SQL analytical layer, deeper statistical analysis,
delivery-risk modeling, a Streamlit application, and recurring report automation.
These extensions will build on the documented KPI definitions and quality checks.
