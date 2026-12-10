"""Packaged invoice processing tool for the SWYNEX Task 04 exercise."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import date
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Iterable

REQUIRED = ("invoice_id", "date", "customer_code", "quantity", "unit_price", "tax_rate")
OUTPUT_FIELDS = (*REQUIRED, "subtotal", "tax_amount", "invoice_total", "status")
CENT = Decimal("0.01")


@dataclass
class ProcessResult:
    accepted: list[dict]
    rejected: list[dict]
    input_count: int


def money(value: Decimal) -> str:
    return format(value.quantize(CENT, rounding=ROUND_HALF_UP), ".2f")


def process_rows(rows: Iterable[dict]) -> ProcessResult:
    """Validate rows; accept the first occurrence of each invoice_id only."""
    accepted: list[dict] = []
    rejected: list[dict] = []
    seen: set[str] = set()
    count = 0
    for line_no, source in enumerate(rows, start=2):
        count += 1
        row = {key: (source.get(key) or "").strip() for key in REQUIRED}
        invoice_id = row["invoice_id"]
        reason = ""
        if any(not row[k] for k in REQUIRED):
            reason = "missing or blank required field"
        elif invoice_id in seen:
            reason = "duplicate invoice_id"
        else:
            try:
                date.fromisoformat(row["date"])
                quantity = int(row["quantity"])
                unit_price = Decimal(row["unit_price"])
                tax_rate = Decimal(row["tax_rate"])
                if quantity <= 0:
                    reason = "quantity must be a positive integer"
                elif not unit_price.is_finite() or unit_price < 0:
                    reason = "unit_price must be finite and non-negative"
                elif not tax_rate.is_finite() or not (Decimal("0") <= tax_rate <= Decimal("100")):
                    reason = "tax_rate must be between 0 and 100"
            except (ValueError, InvalidOperation):
                reason = "date or numeric field has an invalid value"
        if reason:
            rejected.append({
                "line_number": line_no,
                "invoice_id": invoice_id,
                "reason": reason,
                "source_row": json.dumps(source, ensure_ascii=False, sort_keys=True),
            })
            continue
        seen.add(invoice_id)
        subtotal = (Decimal(quantity) * unit_price).quantize(CENT, rounding=ROUND_HALF_UP)
        tax_amount = (subtotal * tax_rate / Decimal("100")).quantize(CENT, rounding=ROUND_HALF_UP)
        invoice_total = (subtotal + tax_amount).quantize(CENT, rounding=ROUND_HALF_UP)
        accepted.append({
            **row,
            "subtotal": money(subtotal),
            "tax_amount": money(tax_amount),
            "invoice_total": money(invoice_total),
            "status": "accepted",
        })
    return ProcessResult(accepted, rejected, count)


def read_csv(path: Path) -> list[dict]:
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {path}")
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError("Input CSV must contain a header row")
        missing = [field for field in REQUIRED if field not in reader.fieldnames]
        if missing:
            raise ValueError("Missing required columns: " + ", ".join(missing))
        return list(reader)


def write_csv(path: Path, fields: tuple[str, ...] | list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def run(input_path: Path, output_path: Path, errors_path: Path) -> ProcessResult:
    result = process_rows(read_csv(input_path))
    write_csv(output_path, OUTPUT_FIELDS, result.accepted)
    write_csv(errors_path, ("line_number", "invoice_id", "reason", "source_row"), result.rejected)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="invoice-tool",
        description="Validate invoice CSV rows, calculate totals and report duplicate/invalid rows.",
    )
    parser.add_argument("input", type=Path, help="Path to input invoice CSV")
    parser.add_argument("-o", "--output", type=Path, default=Path("validated-invoices.csv"))
    parser.add_argument("-e", "--errors", type=Path, default=Path("rejected-invoices.csv"))
    args = parser.parse_args(argv)
    try:
        result = run(args.input, args.output, args.errors)
    except (FileNotFoundError, ValueError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Input rows: {result.input_count}")
    print(f"Accepted rows: {len(result.accepted)}")
    print(f"Rejected rows: {len(result.rejected)}")
    print(f"Output: {args.output}")
    print(f"Rejected-row report: {args.errors}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
