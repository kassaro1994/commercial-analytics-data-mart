"""Generate deterministic, entirely synthetic CRM and ERP sample data."""
from pathlib import Path
import random
import pandas as pd
import numpy as np

SEED = 20260721
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def code(prefix: str, n: int, width: int = 4) -> str:
    return f"{prefix}{n:0{width}d}"


def main() -> None:
    random.seed(SEED)
    rng = np.random.default_rng(SEED)
    DATA.mkdir(exist_ok=True)

    regions = ["DACH", "Southern Europe", "Nordics", "North America"]
    countries = {"DACH": ["DE", "CH", "AT"], "Southern Europe": ["ES", "IT", "FR"],
                 "Nordics": ["SE", "DK", "NO"], "North America": ["US", "CA"]}
    customers = []
    for i in range(1, 61):
        region = regions[(i - 1) % len(regions)]
        customers.append({"CUSTOMER_ID": code("C", i), "ACCOUNT_ID": code("A", i),
                          "CUSTOMER_NAME": f"Synthetic Life Sciences {i:02d}",
                          "REGION": region, "COUNTRY_CODE": random.choice(countries[region]),
                          "SEGMENT": random.choice(["Enterprise", "Mid-Market", "Growth"]),
                          "IS_ACTIVE": True})
    pd.DataFrame(customers).to_csv(DATA / "customers.csv", index=False)

    products = []
    hierarchy = [("Bioprocess", "Filtration"), ("Bioprocess", "Fluid Management"),
                 ("Lab Products", "Instruments"), ("Lab Products", "Consumables")]
    for i in range(1, 31):
        ba, pg = hierarchy[(i - 1) % len(hierarchy)]
        products.append({"PRODUCT_ID": code("P", i), "PRODUCT_NAME": f"Synthetic Product {i:02d}",
                         "BUSINESS_AREA": ba, "PRODUCT_GROUP": pg,
                         "LIST_PRICE": round(float(rng.uniform(250, 15000)), 2), "IS_ACTIVE": True})
    products_df = pd.DataFrame(products)
    products_df.to_csv(DATA / "products.csv", index=False)

    start, end = pd.Timestamp("2024-01-01"), pd.Timestamp("2026-06-30")
    stages = ["Prospecting", "Qualification", "Proposal", "Closed Won", "Closed Lost"]
    stage_weights = [0.13, 0.17, 0.18, 0.36, 0.16]
    snapshots = []
    won_opps = []
    for i in range(1, 251):
        created = start + pd.Timedelta(days=int(rng.integers(0, (end - start).days - 120)))
        close = created + pd.Timedelta(days=int(rng.integers(20, 150)))
        stage = random.choices(stages, weights=stage_weights, k=1)[0]
        amount = round(float(rng.uniform(5000, 300000)), 2)
        account_num = int(rng.integers(1, 66))  # 61-65 intentionally unmatched
        opp_id = code("OPP", i, 5)
        po = code("PO", i, 6) if stage == "Closed Won" and rng.random() < 0.78 else ""
        base = {"OPPORTUNITY_ID": opp_id, "ACCOUNT_ID": code("A", account_num),
                "PRIMARY_PRODUCT_ID": code("P", int(rng.integers(1, 31))),
                "OPPORTUNITY_NAME": f"Synthetic Opportunity {i:03d}", "STAGE": stage,
                "AMOUNT": amount, "CURRENCY": "EUR", "CREATED_DATE": created.date(),
                "CLOSE_DATE": close.date(), "PO_NUMBER": po}
        updated = close if stage.startswith("Closed") else created + pd.Timedelta(days=15)
        snapshots.append({**base, "UPDATED_AT": updated, "SNAPSHOT_AT": updated})
        if i % 8 == 0:
            earlier = base.copy()
            earlier["STAGE"] = "Qualification"
            earlier["AMOUNT"] = round(amount * 0.9, 2)
            snapshots.append({**earlier, "UPDATED_AT": updated - pd.Timedelta(days=10),
                              "SNAPSHOT_AT": updated - pd.Timedelta(days=10)})
        if stage == "Closed Won" and po:
            won_opps.append((opp_id, po, base, close))
    pd.DataFrame(snapshots).to_csv(DATA / "opportunity_snapshots.csv", index=False)

    order_headers, order_items, invoice_headers, invoice_items = [], [], [], []
    for j, (_, po, opp, close) in enumerate(won_opps[:75], 1):
        order_id = code("SO", j, 6)
        order_date = close + pd.Timedelta(days=int(rng.integers(1, 30)))
        status = random.choices(["OPEN", "PARTIALLY_INVOICED", "COMPLETED"], [0.2, 0.25, 0.55])[0]
        customer_id = opp["ACCOUNT_ID"].replace("A", "C", 1)
        order_headers.append({"ORDER_ID": order_id, "PO_NUMBER": po, "CUSTOMER_ID": customer_id,
                              "ORDER_DATE": order_date.date(), "ORDER_STATUS": status,
                              "CURRENCY": "EUR"})
        item_count = int(rng.integers(1, 5))
        for item in range(1, item_count + 1):
            product = products_df.iloc[int(rng.integers(0, len(products_df)))]
            qty = int(rng.integers(1, 15)); price = round(float(product.LIST_PRICE * rng.uniform(.72, .98)), 2)
            order_items.append({"ORDER_ID": order_id, "ORDER_ITEM_ID": item * 10,
                                "PRODUCT_ID": product.PRODUCT_ID, "QUANTITY": qty,
                                "NET_UNIT_PRICE": price})
            if status != "OPEN":
                inv_qty = qty if status == "COMPLETED" else max(1, qty // 2)
                inv_id = code("INV", j, 6)
                if not any(x["INVOICE_ID"] == inv_id for x in invoice_headers):
                    invoice_headers.append({"INVOICE_ID": inv_id, "ORDER_ID": order_id,
                                            "INVOICE_DATE": (order_date + pd.Timedelta(days=20)).date(),
                                            "CURRENCY": "EUR"})
                invoice_items.append({"INVOICE_ID": inv_id, "INVOICE_ITEM_ID": item * 10,
                                      "ORDER_ID": order_id, "ORDER_ITEM_ID": item * 10,
                                      "PRODUCT_ID": product.PRODUCT_ID, "QUANTITY": inv_qty,
                                      "NET_UNIT_PRICE": price})
    pd.DataFrame(order_headers).to_csv(DATA / "order_headers.csv", index=False)
    pd.DataFrame(order_items).to_csv(DATA / "order_items.csv", index=False)
    pd.DataFrame(invoice_headers).to_csv(DATA / "invoice_headers.csv", index=False)
    pd.DataFrame(invoice_items).to_csv(DATA / "invoice_items.csv", index=False)
    print(f"Generated synthetic data in {DATA}")


if __name__ == "__main__":
    main()

