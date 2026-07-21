"""Build a local KPI preview with pandas and print reconciliation controls."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA, OUTPUT = ROOT / "data", ROOT / "output"


def main() -> None:
    opp = pd.read_csv(DATA / "opportunity_snapshots.csv", parse_dates=["CLOSE_DATE", "UPDATED_AT", "SNAPSHOT_AT"])
    cust = pd.read_csv(DATA / "customers.csv")
    prod = pd.read_csv(DATA / "products.csv")
    oh = pd.read_csv(DATA / "order_headers.csv", parse_dates=["ORDER_DATE"])
    oi = pd.read_csv(DATA / "order_items.csv")
    ih = pd.read_csv(DATA / "invoice_headers.csv", parse_dates=["INVOICE_DATE"])
    ii = pd.read_csv(DATA / "invoice_items.csv")

    latest = (opp.sort_values(["OPPORTUNITY_ID", "UPDATED_AT", "SNAPSHOT_AT"])
                 .drop_duplicates("OPPORTUNITY_ID", keep="last"))
    latest = latest.merge(cust[["ACCOUNT_ID", "REGION"]], on="ACCOUNT_ID", how="left")
    latest = latest.merge(prod[["PRODUCT_ID", "BUSINESS_AREA", "PRODUCT_GROUP"]],
                          left_on="PRIMARY_PRODUCT_ID", right_on="PRODUCT_ID", how="left")
    crm = latest.assign(MONTH=latest.CLOSE_DATE.dt.to_period("M").dt.to_timestamp())
    crm["KPI_NAME"] = crm.STAGE.map(lambda x: "CLOSED_WON" if x == "Closed Won" else "OPEN_PIPELINE")
    crm = crm[~crm.STAGE.eq("Closed Lost")]
    crm_kpi = crm.groupby(["MONTH", "REGION", "BUSINESS_AREA", "PRODUCT_GROUP", "KPI_NAME"], dropna=False).agg(
        KPI_VALUE=("AMOUNT", "sum"), RECORD_COUNT=("OPPORTUNITY_ID", "nunique")).reset_index()

    orders = oi.merge(oh, on="ORDER_ID", validate="many_to_one").merge(prod, on="PRODUCT_ID", validate="many_to_one")
    orders = orders.merge(cust[["CUSTOMER_ID", "REGION"]], on="CUSTOMER_ID", how="left", validate="many_to_one")
    orders["KPI_VALUE"] = orders.QUANTITY * orders.NET_UNIT_PRICE
    orders["MONTH"] = orders.ORDER_DATE.dt.to_period("M").dt.to_timestamp()
    order_kpi = orders.groupby(["MONTH", "REGION", "BUSINESS_AREA", "PRODUCT_GROUP"], dropna=False).agg(
        KPI_VALUE=("KPI_VALUE", "sum"), RECORD_COUNT=("ORDER_ID", "nunique")).reset_index()
    order_kpi["KPI_NAME"] = "ORDER_INTAKE"

    invoices = ii.merge(ih[["INVOICE_ID", "INVOICE_DATE"]], on="INVOICE_ID", validate="many_to_one").merge(
        oh[["ORDER_ID", "CUSTOMER_ID"]], on="ORDER_ID", validate="many_to_one").merge(prod, on="PRODUCT_ID", validate="many_to_one")
    invoices = invoices.merge(cust[["CUSTOMER_ID", "REGION"]], on="CUSTOMER_ID", how="left", validate="many_to_one")
    invoices["KPI_VALUE"] = invoices.QUANTITY * invoices.NET_UNIT_PRICE
    invoices["MONTH"] = invoices.INVOICE_DATE.dt.to_period("M").dt.to_timestamp()
    inv_kpi = invoices.groupby(["MONTH", "REGION", "BUSINESS_AREA", "PRODUCT_GROUP"], dropna=False).agg(
        KPI_VALUE=("KPI_VALUE", "sum"), RECORD_COUNT=("INVOICE_ID", "nunique")).reset_index()
    inv_kpi["KPI_NAME"] = "REVENUE"

    invoiced_by_item = (invoices.groupby(["ORDER_ID", "ORDER_ITEM_ID"], as_index=False)
                        .KPI_VALUE.sum().rename(columns={"KPI_VALUE": "INVOICED_VALUE"}))
    backlog = orders.merge(invoiced_by_item, on=["ORDER_ID", "ORDER_ITEM_ID"], how="left", validate="one_to_one")
    backlog["KPI_VALUE"] = (backlog.KPI_VALUE - backlog.INVOICED_VALUE.fillna(0)).clip(lower=0)
    backlog = backlog[backlog.KPI_VALUE > 0]
    backlog_kpi = backlog.groupby(["MONTH", "REGION", "BUSINESS_AREA", "PRODUCT_GROUP"], dropna=False).agg(
        KPI_VALUE=("KPI_VALUE", "sum"), RECORD_COUNT=("ORDER_ID", "nunique")).reset_index()
    backlog_kpi["KPI_NAME"] = "BACKLOG"

    result = pd.concat([crm_kpi, order_kpi, inv_kpi, backlog_kpi], ignore_index=True)
    result = result[["MONTH", "REGION", "BUSINESS_AREA", "PRODUCT_GROUP", "KPI_NAME", "KPI_VALUE", "RECORD_COUNT"]]
    OUTPUT.mkdir(exist_ok=True)
    result.sort_values(["MONTH", "REGION", "BUSINESS_AREA", "PRODUCT_GROUP", "KPI_NAME"]).to_csv(
        OUTPUT / "commercial_kpi_monthly.csv", index=False)
    print(result.groupby("KPI_NAME").KPI_VALUE.sum().round(2).to_string())
    print(f"\nRows written: {len(result):,}")


if __name__ == "__main__":
    main()
