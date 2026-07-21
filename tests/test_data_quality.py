import unittest
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


class DataQualityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.customers = pd.read_csv(DATA / "customers.csv")
        cls.products = pd.read_csv(DATA / "products.csv")
        cls.opps = pd.read_csv(DATA / "opportunity_snapshots.csv")
        cls.orders = pd.read_csv(DATA / "order_headers.csv")
        cls.order_items = pd.read_csv(DATA / "order_items.csv")
        cls.invoices = pd.read_csv(DATA / "invoice_headers.csv")
        cls.invoice_items = pd.read_csv(DATA / "invoice_items.csv")

    def test_dimension_keys_are_unique(self):
        self.assertFalse(self.customers.CUSTOMER_ID.duplicated().any())
        self.assertFalse(self.customers.ACCOUNT_ID.duplicated().any())
        self.assertFalse(self.products.PRODUCT_ID.duplicated().any())

    def test_fact_keys_are_unique(self):
        self.assertFalse(self.order_items.duplicated(["ORDER_ID", "ORDER_ITEM_ID"]).any())
        self.assertFalse(self.invoice_items.duplicated(["INVOICE_ID", "INVOICE_ITEM_ID"]).any())

    def test_latest_opportunity_is_unique(self):
        latest = (self.opps.sort_values(["OPPORTUNITY_ID", "UPDATED_AT", "SNAPSHOT_AT"])
                       .drop_duplicates("OPPORTUNITY_ID", keep="last"))
        self.assertEqual(250, len(latest))
        self.assertFalse(latest.OPPORTUNITY_ID.duplicated().any())

    def test_referential_integrity_erp(self):
        self.assertTrue(set(self.order_items.ORDER_ID) <= set(self.orders.ORDER_ID))
        self.assertTrue(set(self.invoice_items.INVOICE_ID) <= set(self.invoices.INVOICE_ID))
        self.assertTrue(set(self.invoice_items.ORDER_ID) <= set(self.orders.ORDER_ID))

    def test_non_negative_money(self):
        self.assertTrue((self.order_items.QUANTITY * self.order_items.NET_UNIT_PRICE >= 0).all())
        self.assertTrue((self.invoice_items.QUANTITY * self.invoice_items.NET_UNIT_PRICE >= 0).all())

    def test_po_numbers_are_unique_in_orders(self):
        populated = self.orders[self.orders.PO_NUMBER.notna() & self.orders.PO_NUMBER.ne("")]
        self.assertFalse(populated.PO_NUMBER.duplicated().any())


if __name__ == "__main__":
    unittest.main()
