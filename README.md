# Commercial Analytics Data Mart

[![SQL](https://img.shields.io/badge/SQL-Snowflake-29B5E8)](sql/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB)](python/)
[![Data](https://img.shields.io/badge/Data-100%25%20Synthetic-2E8B57)](data/)

An end-to-end portfolio project that connects Salesforce-style opportunity data
with SAP-style orders and invoices. It demonstrates dimensional modeling,
cross-system key mapping, deterministic deduplication, KPI governance, and
reconciliation controls for global commercial reporting.

> All companies, people, values, identifiers, and transactions are synthetic.
> No employer data, code, schemas, or proprietary KPI definitions are used.

## Business problem

Commercial teams often view CRM pipeline and ERP actuals separately. This model
creates a governed analytical layer for answering:

- How much open pipeline, closed-won value, order intake, revenue, and backlog do we have?
- How do results compare by month, region, business area, and product group?
- Which closed-won opportunities can be reconciled to a purchase order?
- Where are customer, product, or CRM-to-ERP mappings incomplete?

## Architecture

```mermaid
flowchart LR
    CRM["CRM opportunities"] --> RAW["Raw layer"]
    ERP["ERP orders & invoices"] --> RAW
    RAW --> CORE["Dimensions & facts"]
    CORE --> MART["Monthly KPI mart"]
    MART --> BI["Tableau / Power BI"]
    CORE --> QA["Validation checks"]
```

## Analytical contract

| Object | Grain | Business key |
|---|---|---|
| `DIM_CUSTOMER` | One current customer | `CUSTOMER_KEY` |
| `DIM_PRODUCT` | One current product | `PRODUCT_KEY` |
| `FACT_OPPORTUNITY` | One latest opportunity | `OPPORTUNITY_ID` |
| `FACT_ORDER_ITEM` | One ERP order item | `ORDER_ID`, `ORDER_ITEM_ID` |
| `FACT_INVOICE_ITEM` | One invoice item | `INVOICE_ID`, `INVOICE_ITEM_ID` |
| `MART_COMMERCIAL_KPI_MONTHLY` | One KPI per month/region/product slice | dimension keys + `KPI_NAME` |

The final mart is deliberately long-form. CRM and ERP measures are aggregated
independently and then combined with `UNION ALL`; this prevents many-to-many
fanout from multiplying money values.

## Repository structure

```text
commercial-analytics-data-mart/
├── data/                    # Deterministic synthetic CSV files
├── docs/                    # Data dictionary and KPI definitions
├── output/                  # Recruiter-friendly sample KPI output
├── python/
│   ├── generate_sample_data.py
│   └── build_local_preview.py
├── sql/snowflake/
│   ├── 00_setup.sql
│   ├── 01_load_sample_data.sql
│   ├── 02_build_mart.sql
│   └── 03_validation.sql
└── tests/test_data_quality.py
```

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python python/generate_sample_data.py
python python/build_local_preview.py
python -m unittest discover -s tests -v
```

The local preview writes `output/commercial_kpi_monthly.csv` and prints control
totals. For Snowflake, run the numbered SQL scripts in order and upload the CSVs
to `@RAW.SAMPLE_DATA_STAGE` before executing `01_load_sample_data.sql`.

## KPI definitions

| KPI | Date basis | Definition |
|---|---|---|
| Open Pipeline | Snapshot close month | Open opportunity amount |
| Closed Won | Opportunity close month | Latest closed-won opportunity amount |
| Order Intake | ERP order month | Net order-item value |
| Revenue | Invoice month | Net invoice-item value |
| Backlog | ERP order month | Ordered value minus invoiced value, floored at zero |

Detailed field and KPI documentation is in [docs/data_dictionary.md](docs/data_dictionary.md).

## Quality controls

- Latest CRM snapshot selected with deterministic `ROW_NUMBER()` ordering
- Dimension uniqueness checked before fact enrichment
- Unmatched customer and product mappings reported explicitly
- Opportunity-to-order linkage is optional and never filters CRM population
- Order and invoice measures reconciled before and after enrichment
- Final mart key uniqueness and null requirements tested

## Portfolio notes

This project mirrors the structure of an enterprise analytics product while
remaining small enough to review quickly. It is intended for code review and
technical discussion, not production deployment without environment-specific
security, orchestration, and CI/CD controls.

