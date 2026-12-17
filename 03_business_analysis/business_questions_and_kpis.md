# CommerceIQ: business questions and KPI definitions

Status: initial analytical specification for Step 1. Targets have not been set.

## 1. Decision and scope

Help marketplace management understand historical sales, customer purchasing,
seller performance, delivery reliability, and satisfaction so they can prioritize
investigation and operational improvements.

The source contains historical Olist transactions, not a live operational feed.
Analysis describes the supplied extract. It does not establish current performance,
causation, profit, commission revenue, marketing ROI, or customer lifetime value.

## 2. Business questions

| ID | Business question | Measures | Decision supported |
| --- | --- | --- | --- |
| BQ1 | How do delivered sales and order volume change over time? | Delivered merchandise value, delivered orders, average order value, monthly change | Investigate changes in volume versus basket value |
| BQ2 | Which categories and customer states contribute most to sales? | Delivered merchandise value, sales share, distinct delivered orders | Prioritize category and regional analysis |
| BQ3 | Where is delivery reliability weakest? | Late-delivery rate, average delivery days, eligible order count | Investigate affected regions and seller-associated orders |
| BQ4 | How does reported satisfaction vary with delivery performance? | Average review score, low-rating share, reviewed-order count and coverage | Identify service issues for further investigation |
| BQ5 | How often do observed customers purchase more than once? | Repeat-customer rate, distinct purchasing customers | Assess observed repeat purchasing |
| BQ6 | Which sellers combine meaningful sales with weak service outcomes? | Seller merchandise value, order count, associated late-delivery rate and review score | Prioritize seller support and investigation |

## 3. Shared measurement rules

- Currency: BRL (Brazilian real). Keep source monetary precision; round display
  values to two decimal places. Do not sum rounded intermediate values.
- Default period: filter by `order_purchase_timestamp`, using an inclusive start
  and exclusive end. Results describe purchase cohorts and their recorded outcomes,
  not deliveries occurring during the selected period.
- Delivered scope: `order_status = 'delivered'`. Other statuses remain available
  for quality checks and a separate status breakdown.
- Customer identity: `customer_unique_id` represents the observed person;
  `customer_id` links an order to its customer record.
- A zero denominator produces an unavailable metric, never a fabricated zero.
- Show denominators for rates and averages and report missing-data exclusions.
- No performance targets are supported by the brief. Establish descriptive
  baselines first; agree targets separately rather than inventing thresholds.
- Compare complete calendar months by default. Flag partial boundary months and
  periods with limited coverage. No rows alone cannot distinguish zero activity
  from missing source coverage.

## 4. Primary dashboard KPIs

### KPI 1: delivered merchandise value (GMV)

Question: what is the recorded item value of delivered orders?

Formula: sum `order_items.price` for items belonging to delivered orders in the
selected purchase cohort. Use item grain, keyed by `(order_id, order_item_id)`.

Example: delivered item prices of R$100, R$50, and R$200 produce GMV of R$350.

Meaning: measures merchandise transaction value. Freight is excluded. This is not
marketplace revenue or profit and is not adjusted for unobserved refunds/returns.
Delivered orders without items contribute no known item value; report their count
and label value-based metrics incomplete if any exist.

### KPI 2: delivered orders

Question: how many orders in the selected purchase cohort have delivered status?

Formula: count distinct `order_id` in the orders table with delivered status.
Count orders even when a child table such as payments or reviews has no match.

Example: three items split across two delivered orders represent two orders.

Meaning: measures order volume, independently of item count.

### KPI 3: average order value (AOV)

Question: what is the average merchandise value per delivered order?

Formula: delivered merchandise value / delivered orders, using identical filters.

Example: R$350 GMV / 2 delivered orders = R$175 per order.

Meaning: helps separate basket-value changes from order-volume changes. Missing
item records make the result incomplete; show their count rather than silently
dropping affected orders from the denominator.

### KPI 4: late-delivery rate

Question: what proportion of measurable delivered orders arrived after the
promised calendar date?

Eligibility: delivered orders with valid actual and estimated delivery timestamps
and no known delivery-before-purchase anomaly. Exclude and count invalid records.

Late flag: `DATE(order_delivered_customer_date) >
DATE(order_estimated_delivery_date)`. Same-day delivery counts as on time, even
when the estimate is stored at midnight and actual arrival is later that day.

Formula: late eligible delivered orders / eligible delivered orders * 100.

Example: 12 late orders / 100 eligible orders = 12%.

Meaning: measures completed-delivery reliability. Orders still in transit are
outside this KPI; this metric does not measure an open overdue backlog. Display
eligible orders, excluded delivered orders, and coverage of delivered orders.

### KPI 5: average order review score

Question: how satisfied are customers who submitted valid reviews of delivered
orders in the selected cohort?

Review policy: retain valid numeric scores from 1 through 5; average these within
each order, then average those order-level scores across reviewed delivered orders.
An order receives one unit of weight even if it has several reviews. An order with
no valid score is unreviewed, not zero-rated. Retain all original review records.

Formula: sum order-level mean scores / reviewed delivered orders.

Example: order A has scores 1 and 3; order B has score 5. The KPI is
((1 + 3) / 2 + 5) / 2 = 3.5 out of 5.

Meaning: describes responding customers and may not represent every customer.
Always show review coverage = reviewed delivered orders / delivered orders * 100.

### KPI 6: repeat-customer rate within selected period

Question: what share of observed purchasing customers placed at least two
delivered orders in the selected purchase period?

Formula: distinct `customer_unique_id` values with at least two delivered orders
in the selected period / distinct `customer_unique_id` values with at least one
delivered order in that period * 100.

Example: 20 repeat purchasers / 200 purchasing customers = 10%.

Meaning: a period-dependent repeat-purchasing measure, not a retention rate or
the share of orders from returning customers. A customer with an earlier purchase
outside the selected period and one inside it does not qualify under this rule.
The extract cannot reveal purchasing history outside its observation window.

## 5. Supporting measures

| Measure | Definition and scope |
| --- | --- |
| Monthly GMV change | `(current month GMV - previous month GMV) / previous month GMV * 100`; delivered purchase cohorts, complete comparable months, unavailable for a zero or missing baseline |
| Average delivery days | Mean elapsed seconds from purchase to actual delivery divided by 86,400; delivered orders with valid nonnegative intervals; report eligible count |
| Low-rating share | Reviewed delivered orders with order-level mean score <= 2 / reviewed delivered orders * 100; uses the same review policy as KPI 5 |
| Category sales share | Delivered item value in category / all delivered item value in the same cohort * 100; retain missing/untranslated categories in an explicit Unknown bucket |
| Seller merchandise value | Sum delivered item prices attributed to each seller; seller order count is distinct orders containing that seller's items |

Category and seller order counts are non-additive: one order can appear under
multiple categories or sellers. Order-level delivery and review outcomes may be
associated with every seller in a multi-seller order; label them as associated
outcomes, not seller-specific parcel performance or proof of seller responsibility.

## 6. Tables and aggregation contract

| Table | Intended grain and use |
| --- | --- |
| orders | One row per order; status, purchase cohort, delivery dates |
| customers | One row per customer_id; observed person identity and customer state |
| order_items | One row per (order_id, order_item_id); merchandise value, seller and product attribution |
| products + category translation | Product/category lookup; validate uniqueness before joining |
| sellers | Seller lookup; keep seller state distinct from customer state |
| order_reviews | Potentially multiple rows per order; aggregate valid scores before joining orders |
| order_payments | Potentially multiple rows per order; sum per order for separate payment analysis, never substitute payment total for GMV |

Aggregate items, payments, and reviews independently before joining to an
order-level analytical table. Preserve an item-level view for category and seller
sales. Use left joins from orders so missing child rows remain visible. Validate
key uniqueness and join counts before calculating metrics. Customer-state filters
refer to the customer location recorded in this extract.

Marketing leads and closed deals are a separate analysis track. Do not join them
directly into the core order facts or interpret seller acquisition as shopper
acquisition. Any future conversion analysis needs an explicit lead cohort,
observation window, and treatment of leads without enough follow-up time.

## 7. Step 2 acceptance criteria

1. Profile every source table: grain, key uniqueness, null counts, value ranges,
   date validity, and reference integrity.
2. Quantify exclusions and coverage for every primary KPI.
3. Reconcile item GMV before and after joining lookup/order tables.
4. Confirm the order-level analytical table preserves one row per order and the
   source order count.
5. Check that category GMV including Unknown and seller GMV each reconcile to
   overall GMV under identical filters.
6. Validate formulas on a small hand-calculated example before building dashboards.
