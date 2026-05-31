"""
validate.py
-----------
Reusable data-quality checks. This mirrors the FIRST thing you do in a real
migration job: PROFILE the data to understand what's wrong before fixing it.

WHY THIS MATTERS FOR YOUR JOB:
At Danfoss you'll "analyze datasets to identify data quality issues such as
missing, inconsistent, or incorrect information." This script does exactly that
in a repeatable way. Run it on the raw file (to find problems) and again on the
cleaned file (to prove they're fixed). That before/after comparison IS the job.

Usage:
    python scripts/validate.py data/legacy_customers_raw.csv
    python scripts/validate.py data/cleaned_accounts.csv
"""

import re
import sys
from pathlib import Path

import pandas as pd

# A simple email pattern. Real validation can be stricter, but this catches the
# obvious "missing @" / "missing domain" problems we injected.
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

REQUIRED_FIELDS = ["company_name", "contact_last_name", "country"]


def profile(df: pd.DataFrame) -> None:
    print("=" * 60)
    print(f"ROWS: {len(df)}   COLUMNS: {len(df.columns)}")
    print("=" * 60)

    # 1) Missing values per column -- the most common data quality issue.
    print("\n[1] MISSING / BLANK VALUES PER COLUMN")
    for col in df.columns:
        blank = df[col].isna().sum() + (df[col].astype(str).str.strip() == "").sum()
        pct = 100 * blank / len(df)
        flag = "  <-- check" if pct > 0 else ""
        print(f"   {col:22} {blank:4} blank ({pct:5.1f}%){flag}")

    # 2) Required fields completely empty -- these records can't migrate as-is.
    print("\n[2] RECORDS MISSING A REQUIRED FIELD")
    mask = pd.Series(False, index=df.index)
    for col in REQUIRED_FIELDS:
        if col in df.columns:
            mask |= (df[col].isna()) | (df[col].astype(str).str.strip() == "")
    print(f"   {mask.sum()} records missing at least one required field "
          f"({', '.join(REQUIRED_FIELDS)})")

    # 3) Invalid emails -- format problems.
    if "email" in df.columns:
        e = df["email"].astype(str).str.strip()
        has_email = e.str.strip() != ""
        invalid = has_email & ~e.str.match(EMAIL_RE)
        print(f"\n[3] INVALID EMAIL FORMAT: {invalid.sum()} "
              f"(of {has_email.sum()} non-blank emails)")

    # 4) Inconsistent country values -- shows WHY standardization is needed.
    if "country" in df.columns:
        distinct = sorted(df["country"].astype(str).str.strip().unique())
        print(f"\n[4] DISTINCT COUNTRY VALUES: {len(distinct)}")
        print("   ", distinct)

    # 5) Duplicate detection -- by a "business key" of company + contact.
    print("\n[5] POTENTIAL DUPLICATES (same company + contact name)")
    if {"company_name", "contact_first_name", "contact_last_name"} <= set(df.columns):
        key = (df["company_name"].astype(str).str.strip().str.lower()
               + "|" + df["contact_first_name"].astype(str).str.strip().str.lower()
               + "|" + df["contact_last_name"].astype(str).str.strip().str.lower())
        dup_count = key.duplicated(keep=False).sum()
        print(f"   {dup_count} rows are part of a duplicate group")

    print("\nDone profiling.\n")


def main():
    if len(sys.argv) < 2:
        print("Usage: python scripts/validate.py <path-to-csv>")
        sys.exit(1)
    path = Path(sys.argv[1])
    df = pd.read_csv(path, dtype=str).fillna("")
    print(f"\nProfiling: {path}")
    profile(df)


if __name__ == "__main__":
    main()
