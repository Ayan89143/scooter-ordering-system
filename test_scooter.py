"""Run with python -m unittest -v. Tests never touch real orders."""
import io
import sqlite3
import unittest
from contextlib import closing, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import scooter
from pricing import calculate, money, percentage


class PricingTests(unittest.TestCase):
    def test_one_private_kick_scooter(self):
        self.assertEqual(calculate("Private", [1, 0, 0]), {
            "Goods": 19999, "Delivery": 1000, "Discount": 0,
            "Handling": 0, "VAT": 4200, "Total": 25199,
        })

    def test_no_discount_at_20(self):
        for kind in ("UK charity", "Private"):
            with self.subTest(kind=kind):
                self.assertEqual(calculate(kind, [20, 0, 0])["Discount"], 0)

    def test_charity_discount_at_21(self):
        amounts = calculate("UK charity", [21, 0, 0])
        self.assertEqual(amounts["Discount"], -44098)
        self.assertEqual(amounts["Total"], 396881)

    def test_private_discount_before_vat(self):
        amounts = calculate("Private", [21, 0, 0])
        self.assertEqual(amounts["VAT"], 79376)
        self.assertEqual(amounts["Total"], 476257)

    def test_mixed_order_combines_quantities(self):
        amounts = calculate("UK charity", [10, 10, 1])
        self.assertEqual(amounts["Delivery"], 21200)
        self.assertEqual(amounts["Goods"], 800079)
        self.assertEqual(amounts["Discount"], -82128)

    def test_uk_company_pays_vat_without_bulk_discount(self):
        self.assertEqual(calculate("UK company", [21, 0, 0])["Total"], 529175)

    def test_overseas_handling_includes_delivery(self):
        amounts = calculate("Overseas company", [0, 0, 1])
        self.assertEqual(amounts["Handling"], 10130)
        self.assertEqual(amounts["Total"], 111429)

    def test_invalid_baskets(self):
        for counts in ([0, 0, 0], [-1, 1, 0], [0.5, 0, 0], [1, 2],
                       [10000, 0, 0], [True, 0, 0], ["1", 0, 0]):
            with self.subTest(counts=counts), self.assertRaises(ValueError):
                calculate("Private", counts)

    def test_unknown_customer(self):
        with self.assertRaises(ValueError):
            calculate("Other", [1, 0, 0])

    def test_half_penny_rounds_up(self):
        self.assertEqual(percentage(5, 10), 1)
        self.assertEqual(percentage(4, 10), 0)

    def test_currency(self):
        self.assertEqual(money(-100099), "-£1,000.99")
        self.assertEqual(money(1), "£0.01")


class OrderTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        scooter.initialise(self.db)

    def test_phone_requires_eleven_digits(self):
        self.assertTrue(scooter.valid_phone("00000000000"))
        self.assertFalse(scooter.valid_phone("0000000000a"))
        self.assertFalse(scooter.valid_phone("00000"))

    def test_names(self):
        self.assertTrue(scooter.valid_name("Sam O'Neil-Jones"))
        self.assertFalse(scooter.valid_name("Sam123"))

    def test_sales_grouped_by_customer_type(self):
        for kind in ("Private", "UK charity", "Private"):
            scooter.save(self.db, "Demo", kind, [1, 0, 0])
        self.assertEqual(scooter.sales(self.db), [
            ("Private", 2, 2, 50398), ("UK charity", 1, 1, 20999),
        ])

    def test_missing_receipt(self):
        with TemporaryDirectory() as folder, self.assertRaises(ValueError):
            scooter.export_receipt(self.db, 99, Path(folder))

    def test_cancel_after_invalid_inputs(self):
        answers = ["", "1", "-2", "hello", "0", "0", "0", "1", "0", "0", "n"]
        with patch("builtins.input", side_effect=answers), redirect_stdout(io.StringIO()):
            self.assertIsNone(scooter.new_order(self.db))
        self.assertEqual(scooter.sales(self.db), [])

    def test_save_restart_and_reprint(self):
        with TemporaryDirectory() as folder, patch.object(scooter, "DATA", Path(folder)):
            with patch("builtins.input", side_effect=["1", "", "1", "1", "0", "0", "y", "4"]):
                with redirect_stdout(io.StringIO()):
                    scooter.main()
            path = Path(folder) / "order-1.txt"
            original = path.read_text(encoding="utf-8")
            self.assertIn("£251.99", original)
            path.unlink()
            with patch("builtins.input", side_effect=["2", "1", "3", "4"]):
                output = io.StringIO()
                with redirect_stdout(output):
                    scooter.main()
            self.assertIn("All orders", output.getvalue())
            self.assertEqual(original, path.read_text(encoding="utf-8"))
            with closing(sqlite3.connect(Path(folder) / "orders.db")) as db:
                self.assertEqual(scooter.sales(db), [("Private", 1, 1, 25199)])


if __name__ == "__main__":
    unittest.main()
