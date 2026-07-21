# Data dictionary and KPI contract

## Source entities

### CRM opportunity snapshots

`opportunity_snapshots.csv` contains repeated snapshots. `OPPORTUNITY_ID` is the
business key; the latest row is selected by `UPDATED_AT DESC, SNAPSHOT_AT DESC`.
`PO_NUMBER` is populated for a subset of closed-won opportunities and may match
an ERP order.

### ERP transactions

Orders and invoices use header/item structures. Monetary measures live at item
grain. Header values are never joined and summed across items.

## Conformed dimensions

- Customer: reconciles CRM `ACCOUNT_ID` and ERP `CUSTOMER_ID`.
- Product: contains product group and business-area hierarchies.
- Date: calendar attributes from 2024-01-01 through 2027-12-31.

## KPI rules

- **Open Pipeline**: latest opportunities with stage not in `Closed Won` or
  `Closed Lost`; value equals `AMOUNT`.
- **Closed Won**: latest opportunities with stage `Closed Won`; value equals
  `AMOUNT`, dated by `CLOSE_DATE`.
- **Order Intake**: sum of `QUANTITY * NET_UNIT_PRICE` at order-item grain.
- **Revenue**: sum of `QUANTITY * NET_UNIT_PRICE` at invoice-item grain.
- **Backlog**: per order item, ordered net value less linked invoiced net value,
  floored at zero. Cancelled orders are excluded.
- All sample values use EUR; currency conversion is outside this demo's scope.

## Known synthetic edge cases

- Multiple snapshots for selected opportunities test deterministic deduplication.
- A small number of CRM accounts lack an ERP customer mapping.
- Some closed-won opportunities have no PO number or no matching order.
- Open and partially invoiced orders create non-zero backlog.

