# SWYNEX Task 04 — Package and Test Tool

## Objective
Package the invoice CSV processing tool as an installable Python project, provide command-line instructions, and demonstrate automated tests for empty input and duplicate invoice records.

## Source files and workflow
- `practice-data.csv` — unchanged supplied fictional practice dataset (160 rows, six source fields).
- `data-dictionary.csv` — supplied field definitions and units.
- `input-invoices.csv` — working input copied from Task 03's preceding-task working output, as directed by the Task 04 learning guide.
- `task03-customer-summary-reference.csv` — prior task's customer summary reference, retained for traceability.
- `invoice_tool/` — packaged Python application and CLI entry point.
- `validated-invoices.csv` — accepted and calculated invoice rows.
- `rejected-invoices.csv` — rejected rows with line number and reason.
- `tests/` — repeatable automated tests.
- `synthetic-tests/` — clearly labelled synthetic empty, duplicate and invalid-quantity inputs.
- `validation-results.csv`, `cli-run.log`, and `test-results.log` — validation evidence.

## Install and run

Python 3.10 or newer is required. The runtime uses only the Python standard library.

Install the local package (editable mode):
```bash
python -m pip install -e .
```

Run the CLI:
```bash
invoice-tool input-invoices.csv
```

Or run without installing the console command:
```bash
python -m invoice_tool input-invoices.csv
```

Choose explicit output paths:
```bash
python -m invoice_tool input-invoices.csv --output validated-invoices.csv --errors rejected-invoices.csv
```

Run tests:
```bash
python -m unittest discover -s tests -v
```

CLI help:
```bash
invoice-tool --help
```

## Tool behavior
- Requires the six source fields: `invoice_id`, `date`, `customer_code`, `quantity`, `unit_price`, and `tax_rate`.
- Validates required values, ISO dates, positive integer quantity, finite non-negative unit price, and tax rate from 0 through 100.
- Accepts only the first valid occurrence of each `invoice_id`; later occurrences are rejected as duplicates.
- Calculates subtotal, tax amount, and invoice total using `Decimal`, rounded to two decimal places with `ROUND_HALF_UP`.
- Writes accepted rows to `validated-invoices.csv` and rejected rows with a reason to `rejected-invoices.csv`.
- An empty CSV containing the required header is a valid empty dataset. A missing file or missing required columns is an error.

## Assumptions and decisions
1. Task 04 begins from the preceding Task 03 output (`input-invoices.csv`), while the original supplied practice input is preserved unchanged.
2. `invoice_id` is the duplicate key. The first valid occurrence is retained; later valid occurrences with the same identifier are rejected.
3. A row is not marked as seen until it passes validation; an invalid row does not block a later valid row with that ID.
4. Dates must be ISO `YYYY-MM-DD`.
5. Quantity must be an integer greater than zero.
6. Unit price must be finite and non-negative; tax rate must be finite and between 0 and 100 inclusive.
7. Required values are not imputed. Invalid records are written to the rejected-row report.
8. Monetary amounts are calculated with `Decimal`; no currency symbol is assumed because the supplied source does not specify a currency.
9. The tool is a local demonstration package, not a production accounting application.

## Validation results
Six automated tests pass:
- Normal supplied input: 160 accepted, 0 rejected.
- Empty header-only input: 0 accepted, 0 rejected.
- Duplicate invoice ID: first accepted, second rejected.
- Zero quantity: rejected.
- Invalid date: rejected.
- CLI help: command-line usage displayed successfully.

See `validation-results.csv`, `test-results.log`, and `cli-run.log` for expected/observed evidence.

## Limitations
This package has no database, GUI, authentication, cloud deployment, tax-law validation, currency-specific rounding policy, or production monitoring. It processes one CSV at a time. Duplicate detection is limited to invoice IDs in that single input file. Synthetic edge-case files are test fixtures only and are not part of the supplied practice dataset.
