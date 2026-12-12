"""
Independent Test Suite for Expense Data Cleaning
------------------------------------------------
Tests normal operation, manual category-total verification, controlled variation
(with vs. without deduplication), and boundary/failure cases, then writes the
observed results to test_report.md.
"""

from pathlib import Path
import pandas as pd

from expense_cleaning import clean_expenses, load_expenses, summarize_by_category


def run_tests() -> list[dict]:
    base_dir = Path(__file__).resolve().parent
    results = []

    # TC-01: Normal case — row count comparison & manual Supplies total check
    raw_df = load_expenses(base_dir / "expenses.csv")
    cleaned_df, summary = clean_expenses(raw_df)
    totals_df = summarize_by_category(cleaned_df)
    supplies_actual = float(
        totals_df.loc[totals_df["category"] == "Supplies", "total_inr"].iloc[0]
    )
    supplies_expected_manual = 450.00 + 150.00 + 600.00 + 150.00 + 250.00  # 1600.00
    valid_repeat_retained = {"TXN-1002", "TXN-1009"}.issubset(
        set(cleaned_df["transaction_id"])
    )
    tc01_pass = (
        summary["raw_rows"] == 14
        and summary["clean_rows"] == 13
        and abs(supplies_actual - supplies_expected_manual) < 1e-6
        and valid_repeat_retained
    )
    results.append(
        {
            "id": "TC-01",
            "input": "expenses.csv (14 rows: 1 duplicate ID, 1 missing amount, 1 text amount, 2 valid equal-amount IDs)",
            "expected": "13 cleaned rows; Supplies total = 1600.00 INR; TXN-1002 & TXN-1009 both retained",
            "actual": (
                f"{summary['clean_rows']} cleaned rows; Supplies total = {supplies_actual:.2f} INR; "
                f"valid repeats retained = {valid_repeat_retained}"
            ),
            "result": "PASS" if tc01_pass else "FAIL",
        }
    )

    # TC-02: Controlled variation — deduplication enabled vs. disabled
    no_dedup_df, _ = clean_expenses(raw_df, deduplicate=False)
    no_dedup_totals = summarize_by_category(no_dedup_df)
    events_with_dedup = float(
        totals_df.loc[totals_df["category"] == "Events", "total_inr"].iloc[0]
    )
    events_without_dedup = float(
        no_dedup_totals.loc[no_dedup_totals["category"] == "Events", "total_inr"].iloc[0]
    )
    tc02_pass = (
        abs(events_with_dedup - 3000.00) < 1e-6
        and abs(events_without_dedup - 4200.00) < 1e-6
    )
    results.append(
        {
            "id": "TC-02",
            "input": "Controlled variation: expenses.csv with deduplicate=True vs. deduplicate=False",
            "expected": "Events total drops from 4200.00 INR (double-imported TXN-1003) to 3000.00 INR",
            "actual": (
                f"Events total with deduplicate=True: {events_with_dedup:.2f} INR; "
                f"with deduplicate=False: {events_without_dedup:.2f} INR"
            ),
            "result": "PASS" if tc02_pass else "FAIL",
        }
    )

    # TC-03: Boundary case — empty table
    empty_df = pd.DataFrame(columns=["transaction_id", "date", "category", "description", "amount"])
    try:
        clean_expenses(empty_df)
        tc03_actual = "Returned without error"
        tc03_pass = False
    except ValueError as exc:
        tc03_actual = f"Raised ValueError: {exc}"
        tc03_pass = "empty" in str(exc).lower()
    results.append(
        {
            "id": "TC-03",
            "input": "Empty DataFrame (0 rows, valid column headers)",
            "expected": "Raise ValueError with clear message instead of returning 0 totals",
            "actual": tc03_actual,
            "result": "PASS" if tc03_pass else "FAIL",
        }
    )

    # TC-04: Boundary case — all-missing amount column
    all_missing_df = pd.DataFrame(
        [
            {"transaction_id": "TXN-2001", "category": "Supplies", "amount": None},
            {"transaction_id": "TXN-2002", "category": "Events", "amount": ""},
        ]
    )
    try:
        clean_expenses(all_missing_df)
        tc04_actual = "Returned without error"
        tc04_pass = False
    except ValueError as exc:
        tc04_actual = f"Raised ValueError: {exc}"
        tc04_pass = "missing" in str(exc).lower()
    results.append(
        {
            "id": "TC-04",
            "input": "2-row DataFrame where every amount is None or empty string",
            "expected": "Raise ValueError stating imputation is impossible instead of 0.00 totals",
            "actual": tc04_actual,
            "result": "PASS" if tc04_pass else "FAIL",
        }
    )

    # TC-05: Boundary case — unexpected category
    unexpected_df = pd.DataFrame(
        [
            {"transaction_id": "TXN-3001", "category": "Supplies", "amount": "200.00"},
            {"transaction_id": "TXN-3002", "category": "Misc", "amount": "125.00"},
        ]
    )
    cleaned_unexp, unexp_summary = clean_expenses(unexpected_df)
    tc05_pass = unexp_summary["unexpected_categories"] == ["Misc"] and len(cleaned_unexp) == 2
    results.append(
        {
            "id": "TC-05",
            "input": "2-row DataFrame with an unexpected category ('Misc')",
            "expected": "Flag unexpected_categories=['Misc'] for treasurer review while preserving rows",
            "actual": (
                f"unexpected_categories={unexp_summary['unexpected_categories']}; "
                f"rows={len(cleaned_unexp)}"
            ),
            "result": "PASS" if tc05_pass else "FAIL",
        }
    )

    return results


def write_test_report(results: list[dict], output_path: Path) -> None:
    lines = [
        "# Test Report — Expense Data Cleaning",
        "",
        "Generated automatically by running `python3 test_expenses.py`.",
        "",
        "| Case ID | Input | Expected Behavior | Actual Behavior | Result |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for r in results:
        lines.append(
            f"| {r['id']} | {r['input']} | {r['expected']} | {r['actual']} | {r['result']} |"
        )

    passed = sum(1 for r in results if r["result"] == "PASS")
    lines.extend(
        [
            "",
            f"**Summary:** {passed}/{len(results)} test cases passed.",
        ]
    )
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    test_results = run_tests()
    report_path = Path(__file__).resolve().parent / "test_report.md"
    write_test_report(test_results, report_path)
    for item in test_results:
        print(f"[{item['result']}] {item['id']}: {item['actual']}")
    print(f"\nSaved test report to: {report_path.name}")
