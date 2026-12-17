# CommerceIQ: data audit and cleaning report

Generated (UTC): 2026-12-13T05:56:57.357356+00:00

## 1. Source inventory

| Table | Source rows | Clean rows | Missing fields |
| --- | ---: | ---: | --- |
| customers | 99,441 | 99,441 | None |
| orders | 99,441 | 99,441 | order_approved_at: 160; order_delivered_carrier_date: 1,783; order_delivered_customer_date: 2,965 |
| order_items | 112,650 | 112,650 | None |
| order_payments | 103,886 | 103,886 | None |
| order_reviews | 99,224 | 99,224 | review_comment_title: 87,658; review_comment_message: 58,274 |
| products | 32,951 | 32,951 | product_category_name: 610; product_name_lenght: 610; product_description_lenght: 610; product_photos_qty: 610; product_weight_g: 2; product_length_cm: 2; product_height_cm: 2; product_width_cm: 2 |
| sellers | 3,095 | 3,095 | None |
| category_translation | 71 | 71 | None |
| geolocation | 1,000,163 | 738,332 | None |
| marketing_leads | 8,000 | 8,000 | origin: 60 |
| closed_deals | 842 | 842 | business_segment: 1; lead_type: 6; lead_behaviour_profile: 177; has_company: 779; has_gtin: 778; average_stock: 776; business_type: 10; declared_product_catalog_size: 773 |

## 2. Cleaning decisions

- Raw files are unchanged; SHA-256 hashes are stored in audit.json.
- Blank fields become null; structured whitespace is trimmed. Nonblank review text is preserved.
- IDs and ZIP prefixes stay text; ZIP prefixes are padded to five digits.
- Exact duplicate geolocation rows are removed only from processed data. Multiple coordinates per ZIP remain.
- Invalid dates/numbers become null and are listed in quality_issues.csv. Missing values are never filled with zero.
- Chronology problems are flagged, not silently repaired. Late-delivery eligibility follows the Step 1 rules and excludes estimates dated before purchase.
- Delivery-before-carrier anomalies are visible separately; they do not change purchase-to-delivery eligibility when that interval is valid.
- Products retain missing source categories; category_display uses Unknown for missing or untranslated names.
- Product name/description length spelling is corrected in processed column names.
- Money is also stored as exact integer cents. Use cents columns for sums and reconciliation.
- Reviews are averaged per order before joining; items and payments are aggregated independently.
- No order, item, customer, seller, review, payment, or marketing row is dropped.
- source_record_number is a 1-based CSV data-record position, not a physical line number (reviews may contain newlines).

## 3. Flagged values and chronology

| Table | Column | Reason | Rows |
| --- | --- | --- | ---: |
| orders | order_delivered_carrier_date | before_purchase | 166 |
| orders | order_delivered_customer_date | delivery_before_carrier_handoff | 23 |

## 4. Child-table coverage (all order statuses)

| Table | Orders without records | Orders with multiple records |
| --- | ---: | ---: |
| order_items | 775 | 9,803 |
| order_payments | 1 | 2,961 |
| order_reviews | 768 | 547 |

## 5. Full-extract baseline and KPI coverage

These are historical purchase-cohort outcomes, not a current-period dashboard. Boundary months are partial; no monthly growth claim is made.

| Measure | Value |
| --- | ---: |
| scope | Full extract; delivered purchase cohorts; no date or segment filter |
| purchase_min | 2016-09-04 21:15:19 |
| purchase_max | 2018-10-17 17:30:18 |
| delivered_orders | 96478 |
| delivered_gmv_brl | 13221498.11 |
| aov_brl | 137.0416 |
| delivered_orders_with_incomplete_item_values | 0 |
| delivered_orders_missing_purchase_date | 0 |
| late_deliveries | 6534 |
| late_delivery_eligible_orders | 96470 |
| late_delivery_excluded_orders | 8 |
| late_delivery_coverage_pct | 99.9917 |
| late_delivery_rate_pct | 6.7731 |
| average_delivery_days | 12.5582 |
| delivery_duration_eligible_orders | 96470 |
| average_order_review_score | 4.1562 |
| reviewed_delivered_orders | 95832 |
| unreviewed_delivered_orders | 646 |
| review_coverage_pct | 99.3304 |
| low_rating_share_pct | 12.7692 |
| purchasing_customers | 93358 |
| repeat_customers | 2801 |
| repeat_customer_rate_pct | 3.0003 |
| delivered_orders_without_customer_identity | 0 |

Missing product categories: 610. Products with a category but no English translation: 13.
Closed deals matching marketplace sellers: 380. Marketing remains separate from order facts.

## 6. Acceptance checks

- PASS: customers: unique nonempty key — {"null_rows": 0, "duplicate_rows": 0}
- PASS: orders: unique nonempty key — {"null_rows": 0, "duplicate_rows": 0}
- PASS: order_items: unique nonempty key — {"null_rows": 0, "duplicate_rows": 0}
- PASS: order_payments: unique nonempty key — {"null_rows": 0, "duplicate_rows": 0}
- PASS: products: unique nonempty key — {"null_rows": 0, "duplicate_rows": 0}
- PASS: sellers: unique nonempty key — {"null_rows": 0, "duplicate_rows": 0}
- PASS: category_translation: unique nonempty key — {"null_rows": 0, "duplicate_rows": 0}
- PASS: marketing_leads: unique nonempty key — {"null_rows": 0, "duplicate_rows": 0}
- PASS: closed_deals: unique nonempty key — {"null_rows": 0, "duplicate_rows": 0}
- PASS: orders.customer_id references customers — {"orphan_rows": 0}
- PASS: order_items.order_id references orders — {"orphan_rows": 0}
- PASS: order_items.product_id references products — {"orphan_rows": 0}
- PASS: order_items.seller_id references sellers — {"orphan_rows": 0}
- PASS: order_payments.order_id references orders — {"orphan_rows": 0}
- PASS: order_reviews.order_id references orders — {"orphan_rows": 0}
- PASS: closed_deals.mql_id references marketing_leads — {"orphan_rows": 0}
- PASS: One analytical row per source order — {"source_orders": 99441, "analytical_orders": 99441}
- PASS: Item joins preserve row count — {"before": 112650, "after": 112650}
- PASS: GMV reconciles in integer cents — {"source": 1322149811, "order_fact": 1322149811, "category": 1322149811, "seller": 1322149811}
- PASS: All-status item value preserved — {"source_cents": 1359164370}
- PASS: Raw source hashes unchanged — {"files": 11}

## 7. Interpretation and next step

Missing review comments are optional text, not invalid review scores. Missing delivery dates depend on status; do not delete all incomplete orders.
Distinct category/seller order counts do not add to total orders. Order-level delivery/review outcomes cannot isolate responsibility in multi-seller orders.
No marketing spend, marketplace commission, verified refunds, or operating costs are supplied; do not calculate profit or ROI.
Next: load the processed tables into SQL and implement views using the Step 1 KPI contract. audit.json contains the full machine-readable profile and source hashes.
