"""Audit local Olist CSVs and create traceable analytical data. Never edits raw data.

Run from any directory: python path/to/audit_and_clean.py
Only pandas and the Python standard library are required.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd


PROJECT = Path(__file__).resolve().parents[2]
SPECS = {
    "customers": ("ecommerce/olist_customers_dataset.csv", ["customer_id"], [], []),
    "orders": ("ecommerce/olist_orders_dataset.csv", ["order_id"],
               ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
                "order_delivered_customer_date", "order_estimated_delivery_date"], []),
    "order_items": ("ecommerce/olist_order_items_dataset.csv", ["order_id", "order_item_id"],
                    ["shipping_limit_date"], ["order_item_id", "price", "freight_value"]),
    "order_payments": ("ecommerce/olist_order_payments_dataset.csv", ["order_id", "payment_sequential"],
                       [], ["payment_sequential", "payment_installments", "payment_value"]),
    "order_reviews": ("ecommerce/olist_order_reviews_dataset.csv", [],
                      ["review_creation_date", "review_answer_timestamp"], ["review_score"]),
    "products": ("ecommerce/olist_products_dataset.csv", ["product_id"], [],
                 ["product_name_lenght", "product_description_lenght", "product_photos_qty",
                  "product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"]),
    "sellers": ("ecommerce/olist_sellers_dataset.csv", ["seller_id"], [], []),
    "category_translation": ("ecommerce/product_category_name_translation.csv",
                             ["product_category_name"], [], []),
    "geolocation": ("ecommerce/olist_geolocation_dataset.csv", [], [],
                    ["geolocation_lat", "geolocation_lng"]),
    "marketing_leads": ("marketing/olist_marketing_qualified_leads_dataset.csv", ["mql_id"],
                        ["first_contact_date"], []),
    "closed_deals": ("marketing/olist_closed_deals_dataset.csv", ["mql_id"], ["won_date"],
                     ["declared_product_catalog_size", "declared_monthly_revenue"]),
}
HEADERS = {
    "customers": "customer_id customer_unique_id customer_zip_code_prefix customer_city customer_state",
    "orders": "order_id customer_id order_status order_purchase_timestamp order_approved_at order_delivered_carrier_date order_delivered_customer_date order_estimated_delivery_date",
    "order_items": "order_id order_item_id product_id seller_id shipping_limit_date price freight_value",
    "order_payments": "order_id payment_sequential payment_type payment_installments payment_value",
    "order_reviews": "review_id order_id review_score review_comment_title review_comment_message review_creation_date review_answer_timestamp",
    "products": "product_id product_category_name product_name_lenght product_description_lenght product_photos_qty product_weight_g product_length_cm product_height_cm product_width_cm",
    "sellers": "seller_id seller_zip_code_prefix seller_city seller_state",
    "category_translation": "product_category_name product_category_name_english",
    "geolocation": "geolocation_zip_code_prefix geolocation_lat geolocation_lng geolocation_city geolocation_state",
    "marketing_leads": "mql_id first_contact_date landing_page_id origin",
    "closed_deals": "mql_id seller_id sdr_id sr_id won_date business_segment lead_type lead_behaviour_profile has_company has_gtin average_stock business_type declared_product_catalog_size declared_monthly_revenue",
}
STATES = set("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split())
STATUSES = set("created approved invoiced processing shipped delivered unavailable canceled".split())
MONEY = {"price", "freight_value", "payment_value", "declared_monthly_revenue"}


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def cents(value):
    """Reject malformed, infinite, negative, or sub-cent money; never round it."""
    if pd.isna(value):
        return pd.NA
    try:
        amount = Decimal(str(value)) * 100
        if not amount.is_finite() or amount < 0 or amount != amount.to_integral_value():
            return pd.NA
        if amount > 9223372036854775807:
            return pd.NA
        return int(amount)
    except (InvalidOperation, ValueError, OverflowError):
        return pd.NA


def delivery_features(orders):
    delivered = orders["order_status"].eq("delivered").fillna(False)
    purchase = orders["order_purchase_timestamp"]
    actual = orders["order_delivered_customer_date"]
    estimated = orders["order_estimated_delivery_date"]
    nonnegative = purchase.notna() & actual.notna() & actual.ge(purchase)
    eligible = delivered & nonnegative & estimated.notna()
    # An estimate earlier than purchase is an inconsistent promise, not a valid denominator.
    eligible &= estimated.dt.normalize().ge(purchase.dt.normalize())
    late = pd.Series(pd.NA, index=orders.index, dtype="boolean")
    late.loc[eligible] = actual.loc[eligible].dt.normalize().gt(estimated.loc[eligible].dt.normalize())
    days = ((actual - purchase).dt.total_seconds() / 86400).where(delivered & nonnegative)
    return delivered, eligible, late, days


def order_review_summary(reviews):
    valid = reviews.loc[reviews["review_score"].between(1, 5).fillna(False)].copy()
    return valid.groupby("order_id", as_index=False).agg(
        order_review_score=("review_score", "mean"), valid_review_count=("review_score", "size"))


def rate(numerator, denominator):
    return 100 * int(numerator) / int(denominator) if denominator else None


def execute(project):
    raw = project / "02_data/raw"
    output = project / "02_data/processed"
    reports = project / "12_reports/data_quality_report"
    tables, profiles, issues, checks = {}, {}, [], []
    hashes = {}

    def issue(table, frame, mask, column, reason):
        mask = mask.fillna(False)
        for idx in frame.index[mask]:
            value = frame.at[idx, column] if column in frame else ""
            issues.append({"table": table, "source_record_number": int(frame.at[idx, "source_record_number"]),
                           "column": column, "value": "" if pd.isna(value) else str(value), "reason": reason})

    def check(name, passed, details):
        checks.append({"name": name, "passed": bool(passed), "details": details})

    for name, (relative, key, dates, numbers) in SPECS.items():
        path = raw / relative
        hashes[relative] = sha256(path)
        frame = pd.read_csv(path, dtype="string", keep_default_na=False, encoding="utf-8-sig")
        if list(frame.columns) != HEADERS[name].split():
            raise ValueError(f"Unexpected source schema for {name}: {list(frame.columns)}")
        source_columns = list(frame.columns)
        exact_duplicate_mask = frame.duplicated()
        duplicate_rows = int(exact_duplicate_mask.sum())
        # Strip structured fields only. Preserve free-text reviews verbatim, including whitespace.
        changed = {}
        for column in source_columns:
            before = frame[column]
            if column not in {"review_comment_title", "review_comment_message"}:
                after = before.str.strip()
                changed[column] = int(before.ne(after).sum())
                frame[column] = after
            frame[column] = frame[column].mask(frame[column].str.strip().eq(""), pd.NA)
        missing = {c: int(frame[c].isna().sum()) for c in source_columns}
        profile = {"source": relative, "source_rows": len(frame), "source_columns": source_columns,
                   "missing_before_type_conversion": missing, "exact_duplicate_rows": duplicate_rows,
                   "whitespace_trimmed": {k: v for k, v in changed.items() if v},
                   "primary_key": key, "invalid_values": {}, "numeric_ranges": {}, "date_ranges": {}}
        frame["source_record_number"] = pd.Series(range(1, len(frame) + 1), dtype="Int64")
        if key:
            bad_key = frame[key].isna().any(axis=1)
            repeated = frame.duplicated(key, keep=False)
            profile["null_key_rows"] = int(bad_key.sum())
            profile["duplicate_key_rows"] = int(repeated.sum())
            check(f"{name}: unique nonempty key", not bad_key.any() and not repeated.any(),
                  {"null_rows": int(bad_key.sum()), "duplicate_rows": int(repeated.sum())})
        if name == "geolocation":
            # ZIP prefix is NOT unique. Only redundant full source records may be removed.
            frame = frame.loc[~exact_duplicate_mask].copy()
        for column in frame.columns:
            if column.endswith("_state"):
                frame[column] = frame[column].str.upper()
                issue(name, frame, frame[column].notna() & ~frame[column].isin(STATES), column, "invalid_state")
            if column.endswith("zip_code_prefix"):
                invalid = frame[column].notna() & ~frame[column].str.fullmatch(r"\d{1,5}", na=False)
                issue(name, frame, invalid, column, "invalid_zip_prefix")
                frame[column] = frame[column].mask(invalid).str.zfill(5)
        for column in dates:
            source = frame[column]
            fmt = "%Y-%m-%d" if column == "first_contact_date" else "%Y-%m-%d %H:%M:%S"
            parsed = pd.to_datetime(source, format=fmt, errors="coerce")
            invalid = source.notna() & parsed.isna()
            issue(name, frame, invalid, column, "invalid_datetime")
            profile["invalid_values"][column] = int(invalid.sum())
            frame[column] = parsed
            profile["date_ranges"][column] = {
                "min": str(parsed.min()) if parsed.notna().any() else None,
                "max": str(parsed.max()) if parsed.notna().any() else None}
        for column in numbers:
            source = frame[column]
            parsed = pd.to_numeric(source, errors="coerce")
            invalid = source.notna() & (parsed.isna() | parsed.isin([float("inf"), float("-inf")]))
            if column in {"geolocation_lat", "geolocation_lng"}:
                limit = 90 if column.endswith("lat") else 180
                invalid |= parsed.notna() & ~parsed.between(-limit, limit)
            else:
                invalid |= parsed.lt(0).fillna(False)
                if column not in MONEY:
                    invalid |= parsed.mod(1).ne(0).fillna(False)
                if column in {"order_item_id", "payment_sequential"}:
                    invalid |= parsed.eq(0).fillna(False)
                if column == "review_score":
                    invalid |= parsed.notna() & ~parsed.between(1, 5)
            if column in MONEY:
                exact = source.map(cents).astype("Int64")
                invalid |= source.notna() & exact.isna()
                frame[column + "_cents"] = exact
            issue(name, frame, invalid, column, "invalid_numeric_or_range")
            profile["invalid_values"][column] = int(invalid.sum())
            parsed = parsed.mask(invalid)
            frame[column] = parsed
            profile["numeric_ranges"][column] = {
                "min": float(parsed.min()) if parsed.notna().any() else None,
                "max": float(parsed.max()) if parsed.notna().any() else None}
        if name == "orders":
            issue(name, frame, ~frame["order_status"].isin(STATUSES), "order_status", "unknown_status")
            profile["status_counts"] = {str(k): int(v) for k, v in frame["order_status"].value_counts(dropna=False).items()}
            purchase = frame["order_purchase_timestamp"]
            for column in dates[1:]:
                # Estimates are promises for a calendar date, other fields are event timestamps.
                if column == "order_estimated_delivery_date":
                    bad = frame[column].dt.normalize().lt(purchase.dt.normalize())
                else:
                    bad = frame[column].lt(purchase)
                issue(name, frame, bad, column, "before_purchase")
            issue(name, frame, frame["order_delivered_customer_date"].lt(frame["order_delivered_carrier_date"]),
                  "order_delivered_customer_date", "delivery_before_carrier_handoff")
        if name == "products":
            frame = frame.rename(columns={"product_name_lenght": "product_name_length",
                                          "product_description_lenght": "product_description_length"})
        profile["clean_rows"] = len(frame)
        profile["removed_exact_duplicate_rows"] = profile["source_rows"] - len(frame)
        tables[name] = frame
        profiles[name] = profile
        print(f"Profiled {name}: {profile['source_rows']:,} source rows", flush=True)

    # Structural ambiguity is a blocker; do not guess which conflicting record is correct.
    if any(not c["passed"] for c in checks):
        raise ValueError("Duplicate/null source keys block publication: " + json.dumps(checks))

    relationships = [
        ("orders", "customer_id", "customers", "customer_id"),
        ("order_items", "order_id", "orders", "order_id"),
        ("order_items", "product_id", "products", "product_id"),
        ("order_items", "seller_id", "sellers", "seller_id"),
        ("order_payments", "order_id", "orders", "order_id"),
        ("order_reviews", "order_id", "orders", "order_id"),
        ("closed_deals", "mql_id", "marketing_leads", "mql_id"),
    ]
    for child, foreign_key, parent, primary_key in relationships:
        bad = ~tables[child][foreign_key].isin(tables[parent][primary_key])
        issue(child, tables[child], bad, foreign_key, f"missing_reference:{parent}")
        check(f"{child}.{foreign_key} references {parent}", not bad.any(), {"orphan_rows": int(bad.sum())})
    if any(not c["passed"] for c in checks):
        raise ValueError("Broken source relationships block publication: " + json.dumps(checks))

    products = tables["products"].merge(
        tables["category_translation"][["product_category_name", "product_category_name_english"]],
        on="product_category_name", how="left", validate="many_to_one")
    products["category_translation_missing"] = products["product_category_name"].notna() & products["product_category_name_english"].isna()
    products["category_display"] = products["product_category_name_english"].fillna("Unknown")
    tables["products"] = products

    orders = tables["orders"].copy()
    delivered, eligible, late, days = delivery_features(orders)
    orders["is_delivered"] = delivered
    orders["late_delivery_eligible"] = eligible
    orders["is_late"] = late
    orders["delivery_days"] = days
    orders["delivery_before_purchase"] = orders["order_delivered_customer_date"].lt(orders["order_purchase_timestamp"])
    orders["delivery_before_carrier_handoff"] = orders["order_delivered_customer_date"].lt(orders["order_delivered_carrier_date"])
    tables["orders"] = orders

    items = tables["order_items"]
    item_summary = items.groupby("order_id", as_index=False).agg(
        item_count=("order_item_id", "size"), valid_price_count=("price_cents", "count"),
        valid_freight_count=("freight_value_cents", "count"))
    sums = items.groupby("order_id")[["price_cents", "freight_value_cents"]].sum(min_count=1).reset_index()
    item_summary = item_summary.merge(sums, on="order_id", validate="one_to_one")
    item_summary = item_summary.rename(columns={"price_cents": "merchandise_value_cents", "freight_value_cents": "freight_total_cents"})
    payments = tables["order_payments"]
    payment_summary = payments.groupby("order_id", as_index=False).agg(
        payment_record_count=("payment_sequential", "size"), valid_payment_count=("payment_value_cents", "count"))
    payment_summary = payment_summary.merge(
        payments.groupby("order_id")["payment_value_cents"].sum(min_count=1).reset_index(), on="order_id", validate="one_to_one")
    fact = orders.merge(tables["customers"].drop(columns="source_record_number"), on="customer_id", how="left", validate="many_to_one")
    for summary in [item_summary, payment_summary, order_review_summary(tables["order_reviews"])]:
        fact = fact.merge(summary, on="order_id", how="left", validate="one_to_one")
    for column in ["item_count", "valid_price_count", "valid_freight_count", "payment_record_count", "valid_payment_count", "valid_review_count"]:
        fact[column] = fact[column].fillna(0).astype("Int64")
    fact["merchandise_value_complete"] = fact["item_count"].gt(0) & fact["item_count"].eq(fact["valid_price_count"])
    fact["freight_value_complete"] = fact["item_count"].gt(0) & fact["item_count"].eq(fact["valid_freight_count"])
    fact["payment_value_complete"] = fact["payment_record_count"].gt(0) & fact["payment_record_count"].eq(fact["valid_payment_count"])
    fact["has_review"] = fact["valid_review_count"].gt(0)

    item_fact = items.merge(products[["product_id", "product_category_name", "category_display", "category_translation_missing"]],
                            on="product_id", how="left", validate="many_to_one")
    item_fact = item_fact.merge(orders[["order_id", "order_status", "order_purchase_timestamp", "is_delivered"]],
                                on="order_id", how="left", validate="many_to_one")
    check("One analytical row per source order", len(fact) == len(orders) and fact["order_id"].is_unique,
          {"source_orders": len(orders), "analytical_orders": len(fact)})
    check("Item joins preserve row count", len(items) == len(item_fact), {"before": len(items), "after": len(item_fact)})
    source_gmv = int(items.loc[items["order_id"].isin(orders.loc[delivered, "order_id"]), "price_cents"].sum())
    fact_gmv = int(fact.loc[fact["is_delivered"], "merchandise_value_cents"].sum())
    delivered_items = item_fact.loc[item_fact["is_delivered"]]
    category_gmv = int(delivered_items.groupby("category_display", dropna=False)["price_cents"].sum().sum())
    seller_gmv = int(delivered_items.groupby("seller_id", dropna=False)["price_cents"].sum().sum())
    check("GMV reconciles in integer cents", source_gmv == fact_gmv == category_gmv == seller_gmv,
          {"source": source_gmv, "order_fact": fact_gmv, "category": category_gmv, "seller": seller_gmv})
    source_total = int(items["price_cents"].sum())
    check("All-status item value preserved", source_total == int(item_fact["price_cents"].sum()), {"source_cents": source_total})

    d = fact.loc[fact["is_delivered"]]
    purchased = d.loc[d["order_purchase_timestamp"].notna()]
    people = purchased.groupby("customer_unique_id")["order_id"].nunique()
    late_count = int(d["is_late"].fillna(False).sum())
    eligible_count = int(d["late_delivery_eligible"].sum())
    reviewed = d.loc[d["has_review"]]
    delivered_count = len(d)
    baseline = {
        "scope": "Full extract; delivered purchase cohorts; no date or segment filter",
        "purchase_min": str(orders["order_purchase_timestamp"].min()),
        "purchase_max": str(orders["order_purchase_timestamp"].max()),
        "delivered_orders": delivered_count, "delivered_gmv_brl": str(Decimal(source_gmv) / 100),
        "aov_brl": float(Decimal(source_gmv) / 100 / delivered_count) if delivered_count else None,
        "delivered_orders_with_incomplete_item_values": int((~d["merchandise_value_complete"]).sum()),
        "delivered_orders_missing_purchase_date": int(d["order_purchase_timestamp"].isna().sum()),
        "late_deliveries": late_count, "late_delivery_eligible_orders": eligible_count,
        "late_delivery_excluded_orders": delivered_count - eligible_count,
        "late_delivery_coverage_pct": rate(eligible_count, delivered_count),
        "late_delivery_rate_pct": rate(late_count, eligible_count),
        "average_delivery_days": float(d["delivery_days"].mean()) if d["delivery_days"].notna().any() else None,
        "delivery_duration_eligible_orders": int(d["delivery_days"].notna().sum()),
        "average_order_review_score": float(reviewed["order_review_score"].mean()) if len(reviewed) else None,
        "reviewed_delivered_orders": len(reviewed), "unreviewed_delivered_orders": delivered_count - len(reviewed),
        "review_coverage_pct": rate(len(reviewed), delivered_count),
        "low_rating_share_pct": rate(reviewed["order_review_score"].le(2).sum(), len(reviewed)),
        "purchasing_customers": len(people), "repeat_customers": int(people.ge(2).sum()),
        "repeat_customer_rate_pct": rate(people.ge(2).sum(), len(people)),
        "delivered_orders_without_customer_identity": int(d["customer_unique_id"].isna().sum()),
    }
    coverage = {}
    for name in ["order_items", "order_payments", "order_reviews"]:
        counts = tables[name].groupby("order_id").size()
        coverage[name] = {"orders_without_records": int((~orders["order_id"].isin(counts.index)).sum()),
                          "orders_with_multiple_records": int(counts.gt(1).sum())}
    exceptions = pd.DataFrame(issues, columns=["table", "source_record_number", "column", "value", "reason"])
    issue_counts = exceptions.groupby(["table", "column", "reason"]).size().reset_index(name="rows").to_dict("records") if len(exceptions) else []
    check("Raw source hashes unchanged", all(sha256(raw / p) == h for p, h in hashes.items()), {"files": len(hashes)})
    if any(not c["passed"] for c in checks):
        raise ValueError("Acceptance checks failed; outputs not published: " + json.dumps(checks))
    report = {"generated_at_utc": datetime.now(timezone.utc).isoformat(), "pandas_version": pd.__version__,
              "raw_sha256": hashes, "profiles": profiles, "issues": issue_counts,
              "checks": checks, "order_child_coverage": coverage, "baseline": baseline,
              "missing_product_categories": int(products["product_category_name"].isna().sum()),
              "untranslated_product_categories": int(products["category_translation_missing"].sum()),
              "closed_deals_matching_sellers": int(tables["closed_deals"]["seller_id"].isin(tables["sellers"]["seller_id"]).sum())}

    output.mkdir(parents=True, exist_ok=True)
    reports.mkdir(parents=True, exist_ok=True)
    # Stage all outputs before replacing any published files. Raw files are read-only inputs.
    with TemporaryDirectory(prefix="commerceiq_clean_", dir=output.parent) as temp:
        stage = Path(temp)
        for name, frame in {**tables, "order_analytics": fact, "item_analytics": item_fact}.items():
            frame.to_csv(stage / f"{name}.csv", index=False, date_format="%Y-%m-%d %H:%M:%S")
        exceptions.to_csv(stage / "quality_issues.csv", index=False)
        (stage / "audit.json").write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf-8")
        (stage / "audit.md").write_text(markdown_report(report), encoding="utf-8")
        for path in stage.iterdir():
            target = reports if path.name in {"quality_issues.csv", "audit.json", "audit.md"} else output
            path.replace(target / path.name)
    print(f"Published {len(tables) + 2} processed tables to {output}", flush=True)
    print(f"All {len(checks)} acceptance checks passed. Report: {reports / 'audit.md'}", flush=True)
    return report


def markdown_report(report):
    b = report["baseline"]
    lines = ["# CommerceIQ: data audit and cleaning report", "", f"Generated (UTC): {report['generated_at_utc']}", "",
             "## 1. Source inventory", "", "| Table | Source rows | Clean rows | Missing fields |", "| --- | ---: | ---: | --- |"]
    for name, p in report["profiles"].items():
        missing = "; ".join(f"{k}: {v:,}" for k, v in p["missing_before_type_conversion"].items() if v) or "None"
        lines.append(f"| {name} | {p['source_rows']:,} | {p['clean_rows']:,} | {missing} |")
    lines += ["", "## 2. Cleaning decisions", "",
              "- Raw files are unchanged; SHA-256 hashes are stored in audit.json.",
              "- Blank fields become null; structured whitespace is trimmed. Nonblank review text is preserved.",
              "- IDs and ZIP prefixes stay text; ZIP prefixes are padded to five digits.",
              "- Exact duplicate geolocation rows are removed only from processed data. Multiple coordinates per ZIP remain.",
              "- Invalid dates/numbers become null and are listed in quality_issues.csv. Missing values are never filled with zero.",
              "- Chronology problems are flagged, not silently repaired. Late-delivery eligibility follows the Step 1 rules and excludes estimates dated before purchase.",
              "- Delivery-before-carrier anomalies are visible separately; they do not change purchase-to-delivery eligibility when that interval is valid.",
              "- Products retain missing source categories; category_display uses Unknown for missing or untranslated names.",
              "- Product name/description length spelling is corrected in processed column names.",
              "- Money is also stored as exact integer cents. Use cents columns for sums and reconciliation.",
              "- Reviews are averaged per order before joining; items and payments are aggregated independently.",
              "- No order, item, customer, seller, review, payment, or marketing row is dropped.",
              "- source_record_number is a 1-based CSV data-record position, not a physical line number (reviews may contain newlines).", "",
              "## 3. Flagged values and chronology", "", "| Table | Column | Reason | Rows |", "| --- | --- | --- | ---: |"]
    for issue in report["issues"]:
        lines.append(f"| {issue['table']} | {issue['column']} | {issue['reason']} | {issue['rows']:,} |")
    if not report["issues"]:
        lines.append("| All | All | No flagged values | 0 |")
    lines += ["", "## 4. Child-table coverage (all order statuses)", "",
              "| Table | Orders without records | Orders with multiple records |", "| --- | ---: | ---: |"]
    for name, values in report["order_child_coverage"].items():
        lines.append(f"| {name} | {values['orders_without_records']:,} | {values['orders_with_multiple_records']:,} |")
    lines += ["", "## 5. Full-extract baseline and KPI coverage", "",
              "These are historical purchase-cohort outcomes, not a current-period dashboard. Boundary months are partial; no monthly growth claim is made.", "",
              "| Measure | Value |", "| --- | ---: |"]
    for name, value in b.items():
        if isinstance(value, float):
            value = f"{value:,.4f}"
        lines.append(f"| {name} | {value} |")
    lines += ["", f"Missing product categories: {report['missing_product_categories']:,}. Products with a category but no English translation: {report['untranslated_product_categories']:,}.",
              f"Closed deals matching marketplace sellers: {report['closed_deals_matching_sellers']:,}. Marketing remains separate from order facts.", "",
              "## 6. Acceptance checks", ""]
    for c in report["checks"]:
        lines.append(f"- {'PASS' if c['passed'] else 'FAIL'}: {c['name']} — {json.dumps(c['details'])}")
    lines += ["", "## 7. Interpretation and next step", "",
              "Missing review comments are optional text, not invalid review scores. Missing delivery dates depend on status; do not delete all incomplete orders.",
              "Distinct category/seller order counts do not add to total orders. Order-level delivery/review outcomes cannot isolate responsibility in multi-seller orders.",
              "No marketing spend, marketplace commission, verified refunds, or operating costs are supplied; do not calculate profit or ROI.",
              "Next: load the processed tables into SQL and implement views using the Step 1 KPI contract. audit.json contains the full machine-readable profile and source hashes.", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-dir", type=Path, default=PROJECT)
    args = parser.parse_args()
    execute(args.project_dir.resolve())
