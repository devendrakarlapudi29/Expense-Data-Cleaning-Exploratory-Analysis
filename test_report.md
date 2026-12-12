# Test Report — Expense Data Cleaning

Generated automatically by running `python3 test_expenses.py`.

| Case ID | Input | Expected Behavior | Actual Behavior | Result |
| :--- | :--- | :--- | :--- | :--- |
| TC-01 | expenses.csv (14 rows: 1 duplicate ID, 1 missing amount, 1 text amount, 2 valid equal-amount IDs) | 13 cleaned rows; Supplies total = 1600.00 INR; TXN-1002 & TXN-1009 both retained | 13 cleaned rows; Supplies total = 1600.00 INR; valid repeats retained = True | PASS |
| TC-02 | Controlled variation: expenses.csv with deduplicate=True vs. deduplicate=False | Events total drops from 4200.00 INR (double-imported TXN-1003) to 3000.00 INR | Events total with deduplicate=True: 3000.00 INR; with deduplicate=False: 4200.00 INR | PASS |
| TC-03 | Empty DataFrame (0 rows, valid column headers) | Raise ValueError with clear message instead of returning 0 totals | Raised ValueError: Input dataset is empty; cannot compute expense totals. | PASS |
| TC-04 | 2-row DataFrame where every amount is None or empty string | Raise ValueError stating imputation is impossible instead of 0.00 totals | Raised ValueError: All values in 'amount' are missing or non-numeric; imputation is not possible. | PASS |
| TC-05 | 2-row DataFrame with an unexpected category ('Misc') | Flag unexpected_categories=['Misc'] for treasurer review while preserving rows | unexpected_categories=['Misc']; rows=2 | PASS |

**Summary:** 5/5 test cases passed.
