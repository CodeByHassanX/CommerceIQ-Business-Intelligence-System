# CommerceIQ Business Intelligence System

Historical analysis of the supplied Olist marketplace and marketing CSV extracts.

## Learn the project in Excel

Follow the [14-day Excel self-study guide](04_excel/EXCEL_14_DAY_SELF_STUDY_GUIDE.md)
to build the workbook yourself, from business understanding and data cleaning to
KPI calculations, PivotTables, Power Pivot, and an interactive dashboard.
The [Day 1 guide](04_excel/DAY_01_BUSINESS_UNDERSTANDING.md) is also available separately.
The workbook is a planned learning deliverable; a completed Excel dashboard is
not included yet.

## Current progress

- Step 1: [Business questions and KPI definitions](03_business_analysis/business_questions_and_kpis.md).
- Step 2: reproducible source audit, conservative cleaning, analytical CSVs, and quality checks.
- [Step 2 walkthrough](01_documentation/step_2_audit_and_cleaning.md) explains the rules and initial findings.
- SQL, Excel dashboards, statistics, ML, Streamlit, and automation remain future steps.

## Run the audit and cleaning

Clone this repository, then place the source CSVs according to the
[data setup instructions](02_data/README.md). Raw datasets and generated data
tables are excluded from Git. The committed reports describe the original local
extract; a new run regenerates them from your local files.

Python 3.11 was used for validation. From this project directory in PowerShell:

```powershell
python -m pip install -r requirements.txt
python 06_python/scripts/audit_and_clean.py
python -m unittest discover -s 11_testing -p "test_*.py" -v
```

The script never writes to `02_data/raw`. It reads all 11 source files, validates
schemas and keys, and publishes outputs only after acceptance checks pass.
Rerunning replaces the generated files; do not edit processed CSVs manually.

## Outputs

- `02_data/processed/`: eleven cleaned source tables plus `order_analytics.csv`
  (one row per order) and `item_analytics.csv` (one row per order item).
- [Human-readable quality report](12_reports/data_quality_report/audit.md).
- `12_reports/data_quality_report/audit.json`: profiles, exclusions, baseline KPIs,
  reconciliation results, environment version, and raw-file SHA-256 hashes.
- `12_reports/data_quality_report/quality_issues.csv`: record-level exceptions.

All identifiers and ZIP prefixes must be imported as text in downstream tools.
Blank fields in generated CSVs represent missing values. Use `*_cents` columns for
monetary calculations and divide by 100 for BRL display. Do not infer CSV types
from filenames or assume blank amounts mean zero. Source-record numbers identify
CSV data records, not physical lines.

Cleaning preserves incomplete records, makes exclusions explicit, and removes
only redundant exact geolocation records. It does not invent delivery dates,
ratings, categories, or marketing attributes. See the generated report for details.
