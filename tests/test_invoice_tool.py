import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from invoice_tool.core import REQUIRED, run

BASE = Path(__file__).resolve().parents[1]


def write_input(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=REQUIRED)
        writer.writeheader()
        writer.writerows(rows)


def row(invoice_id="TEST-001", quantity="2", unit_price="10.00", tax_rate="5"):
    return {
        "invoice_id": invoice_id,
        "date": "2026-01-01",
        "customer_code": "SYNTHETIC-CUSTOMER",
        "quantity": quantity,
        "unit_price": unit_price,
        "tax_rate": tax_rate,
    }


class InvoiceToolTests(unittest.TestCase):
    def test_normal_supplied_task03_input(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "out.csv"
            errors = Path(temp) / "errors.csv"
            result = run(BASE / "input-invoices.csv", output, errors)
            self.assertEqual(result.input_count, 160)
            self.assertEqual(len(result.accepted), 160)
            self.assertEqual(len(result.rejected), 0)
            self.assertTrue(output.exists())
            self.assertEqual(result.accepted[0]["invoice_total"], "925.75")

    def test_empty_header_only_input(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "empty.csv"
            write_input(source, [])
            result = run(source, Path(temp) / "out.csv", Path(temp) / "errors.csv")
            self.assertEqual(result.input_count, 0)
            self.assertEqual(result.accepted, [])
            self.assertEqual(result.rejected, [])

    def test_duplicate_invoice_id_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "duplicates.csv"
            write_input(source, [row(), row()])
            result = run(source, Path(temp) / "out.csv", Path(temp) / "errors.csv")
            self.assertEqual(len(result.accepted), 1)
            self.assertEqual(len(result.rejected), 1)
            self.assertEqual(result.rejected[0]["reason"], "duplicate invoice_id")

    def test_non_positive_quantity_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "invalid.csv"
            write_input(source, [row(quantity="0")])
            result = run(source, Path(temp) / "out.csv", Path(temp) / "errors.csv")
            self.assertEqual(len(result.accepted), 0)
            self.assertEqual(len(result.rejected), 1)
            self.assertIn("positive integer", result.rejected[0]["reason"])


    def test_invalid_date_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "invalid-date.csv"
            bad = row()
            bad["date"] = "not-a-date"
            write_input(source, [bad])
            result = run(source, Path(temp) / "out.csv", Path(temp) / "errors.csv")
            self.assertEqual(len(result.accepted), 0)
            self.assertEqual(len(result.rejected), 1)
            self.assertIn("date", result.rejected[0]["reason"])

    def test_cli_help(self):
        completed = subprocess.run(
            [sys.executable, "-m", "invoice_tool", "--help"],
            cwd=BASE, capture_output=True, text=True
        )
        self.assertEqual(completed.returncode, 0)
        self.assertIn("Validate invoice CSV rows", completed.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
