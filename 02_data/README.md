# Local data setup

This project uses Olist Brazilian e-commerce and marketing funnel extracts.
Source datasets and generated CSV tables are kept locally and are not included
in the Git repository. Existing local source files do not need to be moved.

Place the following files beneath this directory before running the Python audit:

```text
02_data/
  raw/
    ecommerce/
      olist_customers_dataset.csv
      olist_geolocation_dataset.csv
      olist_order_items_dataset.csv
      olist_order_payments_dataset.csv
      olist_order_reviews_dataset.csv
      olist_orders_dataset.csv
      olist_products_dataset.csv
      olist_sellers_dataset.csv
      product_category_name_translation.csv
    marketing/
      olist_closed_deals_dataset.csv
      olist_marketing_qualified_leads_dataset.csv
```

Keep original source headers and preserve IDs and ZIP prefixes as text when
importing into Excel. The Python audit expects all eleven files and validates
their headers. Keep marketing acquisition analysis separate from core order facts
to preserve the correct table grain and metric definitions.

From the project root, run:

```powershell
python -m pip install -r requirements.txt
python 06_python/scripts/audit_and_clean.py
```

The script creates cleaned and analytical CSVs under `02_data/processed` and
refreshes the reports under `12_reports/data_quality_report`. Source files remain
unchanged. Integer-cent columns support exact monetary reconciliation.

See the root README for the project overview, test command, and report links.
