# Expense Data Cleaning & Exploratory Analysis

## Purpose
This project cleans a fictional college club expense ledger (`expenses.csv`) so the club treasurer can review accurate category-wise totals (`Supplies`, `Events`, `Travel`) before preparing a financial report. Raw expense exports often contain double-imported receipts, missing amounts, and amounts stored as text (for example, `"INR 350.00"`). The pipeline preserves the original raw file, applies documented cleaning rules, exports `clean.csv`, and generates a labelled bar chart (`category_totals.png`).

## Limitations
- **Imputed values are estimates, not verified accounting records:** Missing amounts (such as `TXN-1007`) are filled using the category median and flagged with `is_imputed=True`. An imputed figure must never be treated as a verified receipt or official accounting value.
- **Currency parsing scope:** `parse_amount_series` strips `INR`, `$`, commas, and whitespace. Other currency symbols or written-out words (for example, `"three hundred"`) coerce to `NaN` and trigger imputation.
- **Small fictional dataset:** With 14 raw rows (13 after deduplication), category medians are sensitive to outliers (for example, `Travel` has only 3 non-missing values: 350.00, 800.00, and 1450.00 INR).

## Data Definitions & Cleaning Policy
- **Row representation:** Each row in `expenses.csv` represents a single submitted club expense receipt with five columns: `transaction_id`, `date`, `category`, `description`, and `amount`.
- **Duplicate identification:** Duplicates are detected strictly by `transaction_id` (`drop_duplicates(subset=["transaction_id"], keep="first")`). This removes accidental double-imported receipts (`TXN-1003` appears twice) while preserving valid repeated purchases that share the same amount and description under different IDs (`TXN-1002` and `TXN-1009`, both 150.00 INR for printer paper reams).
- **Missing-value policy:** Missing amounts are imputed using the **median of non-missing amounts within the same category** (falling back to the overall median only if an entire category is missing). Category median was chosen over zero-filling (which understates expected category spend) and mean imputation (which is skewed by single large purchases like train tickets).

## Environment Setup
Install Python 3.10+ and the dependencies listed in `requirements.txt`:

```bash
pip install -r requirements.txt
```

## Execution Order
Run the scripts from the project folder in the following order:

1. **Clean the raw dataset and generate the chart:**
   ```bash
   python expense_cleaning.py
   ```
2. **Run the independent verification and boundary-case tests:**
   ```bash
   python test_expenses.py
   ```

## Output Files & Expected Behavior
Running both commands leaves `expenses.csv` untouched and produces three files in the same directory:
- `clean.csv` — 13 cleaned records with numeric `amount` values and an `is_imputed` boolean column.
- `category_totals.png` — A labelled bar chart showing total spend in `INR` for `Travel` (3,400.00 INR), `Events` (3,000.00 INR), and `Supplies` (1,600.00 INR).
- `test_report.md` — Automated test results covering normal operation, manual `Supplies` total verification, controlled variation (`deduplicate=True` vs. `False`), empty-table handling, all-missing amount handling, and unexpected category flagging.

## Observations & Controlled Variation
- **Duplicate import impact:** Disabling deduplication (`deduplicate=False`) inflates the `Events` total from **3,000.00 INR** to **4,200.00 INR** because `TXN-1003` (1,200.00 INR) is counted twice.
- **Text-formatted amount:** `TXN-1005` (`"INR 350.00"`) is stored as text in `expenses.csv`; stripping currency text converts it cleanly to `350.00` instead of dropping it as `NaN`.
- **Boundary safety:** Empty tables and all-missing `amount` columns raise explicit `ValueError` messages rather than silently outputting `0.00` totals.
