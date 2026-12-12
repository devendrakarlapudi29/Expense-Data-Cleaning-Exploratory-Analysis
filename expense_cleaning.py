"""
Expense Data Cleaning & Exploratory Analysis
--------------------------------------------
Cleans a college club's raw expense CSV (handling text-formatted amounts,
duplicate transaction IDs, and missing amounts), computes category-wise totals,
and exports the cleaned table and a labelled bar chart.
"""

from pathlib import Path
from typing import Dict, Iterable, Tuple

import matplotlib.pyplot as plt
import pandas as pd

ALLOWED_CATEGORIES = ("Supplies", "Events", "Travel")


def load_expenses(filepath: Path) -> pd.DataFrame:
    """Load raw expense records from a CSV file without modifying the source."""
    return pd.read_csv(filepath, dtype={"transaction_id": str, "category": str, "amount": str})


def parse_amount_series(series: pd.Series) -> Tuple[pd.Series, int]:
    """Convert raw amount values (including text like 'INR 350.00') to numeric floats."""
    raw_str = series.astype(str).where(series.notna(), other="")
    text_formatted_count = int(
        raw_str.str.contains(r"[A-Za-z$,]", regex=True).sum()
    )
    cleaned_str = (
        raw_str.str.replace(r"(?i)\bINR\b", "", regex=True)
        .str.replace(r"[,$]", "", regex=True)
        .str.strip()
    )
    numeric = pd.to_numeric(cleaned_str, errors="coerce")
    return numeric, text_formatted_count


def clean_expenses(
    df: pd.DataFrame,
    allowed_categories: Iterable[str] = ALLOWED_CATEGORIES,
    deduplicate: bool = True,
) -> Tuple[pd.DataFrame, Dict]:
    """
    Validate, clean, and impute a raw expense DataFrame.

    Policy:
    - Reject empty tables or tables where all amounts are missing/non-numeric.
    - Flag any categories outside `allowed_categories` for treasurer review.
    - Deduplicate strictly by `transaction_id` (keeping first occurrence) so valid
      repeated expenses with distinct IDs are preserved.
    - Impute missing amounts using the median of non-missing amounts within the
      same category (falling back to overall median if a category has no valid
      amounts) and mark them with `is_imputed = True`.
    """
    if df.empty:
        raise ValueError("Input dataset is empty; cannot compute expense totals.")

    required_cols = {"transaction_id", "category", "amount"}
    missing_cols = required_cols - set(df.columns)
    if missing_cols:
        raise ValueError(f"Missing required columns: {sorted(missing_cols)}")

    working = df.copy()
    raw_rows = len(working)

    working["category"] = working["category"].astype(str).str.strip()
    working["transaction_id"] = working["transaction_id"].astype(str).str.strip()

    numeric_amounts, text_formatted_count = parse_amount_series(working["amount"])
    working["amount"] = numeric_amounts

    if working["amount"].isna().all():
        raise ValueError(
            "All values in 'amount' are missing or non-numeric; imputation is not possible."
        )

    unexpected_categories = sorted(
        set(working["category"].dropna().unique()) - set(allowed_categories)
    )

    duplicates_removed = 0
    if deduplicate:
        before_dedup = len(working)
        working = working.drop_duplicates(subset=["transaction_id"], keep="first").copy()
        duplicates_removed = before_dedup - len(working)

    missing_amounts_found = int(working["amount"].isna().sum())
    working["is_imputed"] = working["amount"].isna()

    if missing_amounts_found > 0:
        global_median = float(working["amount"].median())
        category_medians = working.groupby("category")["amount"].transform("median")
        working["amount"] = working["amount"].fillna(category_medians).fillna(global_median)

    working["amount"] = working["amount"].round(2)

    summary = {
        "raw_rows": raw_rows,
        "clean_rows": len(working),
        "duplicates_removed": duplicates_removed,
        "text_amounts_parsed": text_formatted_count,
        "missing_amounts_imputed": missing_amounts_found,
        "unexpected_categories": unexpected_categories,
    }
    return working.reset_index(drop=True), summary


def summarize_by_category(cleaned_df: pd.DataFrame) -> pd.DataFrame:
    """Compute count, total, and mean expense by category using groupby."""
    totals = (
        cleaned_df.groupby("category", as_index=False)["amount"]
        .agg(transaction_count="count", total_inr="sum", mean_inr="mean")
        .sort_values("total_inr", ascending=False)
        .reset_index(drop=True)
    )
    totals["total_inr"] = totals["total_inr"].round(2)
    totals["mean_inr"] = totals["mean_inr"].round(2)
    return totals


def plot_category_totals(totals_df: pd.DataFrame, output_path: Path) -> None:
    """Create and save a labelled bar chart of category-wise expense totals."""
    fig, ax = plt.subplots(figsize=(8, 5), dpi=150)
    colors = ["#2563EB", "#0EA5E9", "#14B8A6", "#64748B"]
    bar_colors = [colors[i % len(colors)] for i in range(len(totals_df))]

    bars = ax.bar(
        totals_df["category"],
        totals_df["total_inr"],
        color=bar_colors,
        width=0.55,
        edgecolor="#1E293B",
        linewidth=0.7,
    )

    ax.set_title(
        "College Club Expense Totals by Category (Cleaned)",
        fontsize=13,
        fontweight="bold",
        pad=14,
    )
    ax.set_xlabel("Expense Category", fontsize=11, labelpad=8)
    ax.set_ylabel("Total Expense (INR)", fontsize=11, labelpad=8)
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    ax.set_axisbelow(True)

    max_val = float(totals_df["total_inr"].max()) if not totals_df.empty else 0.0
    ax.set_ylim(0, max_val * 1.18 if max_val > 0 else 10)

    for bar, val in zip(bars, totals_df["total_inr"]):
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            bar.get_height() + (max_val * 0.025),
            f"INR {val:,.2f}",
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
            color="#0F172A",
        )

    fig.text(
        0.5,
        0.01,
        "Note: Includes 1 category-median imputed estimate (is_imputed=True); not a verified accounting receipt.",
        ha="center",
        fontsize=8.5,
        color="#475569",
    )
    plt.tight_layout(rect=[0, 0.04, 1, 1])
    fig.savefig(output_path)
    plt.close(fig)


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    raw_path = base_dir / "expenses.csv"
    clean_path = base_dir / "clean.csv"
    chart_path = base_dir / "category_totals.png"

    raw_df = load_expenses(raw_path)
    cleaned_df, summary = clean_expenses(raw_df)
    cleaned_df.to_csv(clean_path, index=False)

    totals_df = summarize_by_category(cleaned_df)
    plot_category_totals(totals_df, chart_path)

    print("=== Expense Cleaning Summary ===")
    for key, value in summary.items():
        print(f"- {key}: {value}")
    if summary["unexpected_categories"]:
        print(
            f"WARNING: Unexpected categories detected: {summary['unexpected_categories']}"
        )

    print("\n=== Category Totals (INR) ===")
    print(totals_df.to_string(index=False))
    print(f"\nSaved cleaned data to: {clean_path.name}")
    print(f"Saved bar chart to: {chart_path.name}")


if __name__ == "__main__":
    main()
