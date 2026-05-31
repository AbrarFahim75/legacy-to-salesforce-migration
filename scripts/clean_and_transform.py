"""
clean_and_transform.py
----------------------
The CORE of the migration: take the messy legacy export and produce a clean,
Salesforce-ready CSV mapped to Salesforce Account/Contact field names.

WHY THIS IS THE HEART OF THE PROJECT:
This is the "T" (Transform) in ETL. In a real migration you:
  1. Standardize messy values (countries, casing, whitespace)
  2. Fix or flag bad data (invalid emails, mixed number/date formats)
  3. Deduplicate
  4. Map legacy columns -> target (Salesforce) field names
  5. Output a file that can be loaded with Data Loader

Each step below has a comment explaining the real-world reason. Read it, run it,
then try changing a rule to see what happens -- that's how you learn it.

Usage:
    python scripts/clean_and_transform.py
Outputs:
    data/cleaned_accounts.csv      (ready to load into Salesforce)
    data/rejected_rows.csv         (records that need manual review)
"""

import re
from pathlib import Path

import pandas as pd

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ROOT = Path(__file__).resolve().parents[1]

# Map every messy country spelling to one canonical value + ISO code.
# In a real project this lookup might be a shared reference table the business owns.
COUNTRY_MAP = {
    "germany": ("Germany", "DE"), "de": ("Germany", "DE"),
    "deutschland": ("Germany", "DE"),
    "denmark": ("Denmark", "DK"), "dk": ("Denmark", "DK"), "danmark": ("Denmark", "DK"),
    "netherlands": ("Netherlands", "NL"), "nl": ("Netherlands", "NL"),
    "holland": ("Netherlands", "NL"), "the netherlands": ("Netherlands", "NL"),
    "italy": ("Italy", "IT"), "it": ("Italy", "IT"), "italia": ("Italy", "IT"),
    "united kingdom": ("United Kingdom", "GB"), "uk": ("United Kingdom", "GB"),
    "u.k.": ("United Kingdom", "GB"), "great britain": ("United Kingdom", "GB"),
    "england": ("United Kingdom", "GB"),
    "france": ("France", "FR"), "fr": ("France", "FR"),
}


def clean_text(s: str) -> str:
    """Trim whitespace and collapse weird casing for company/industry names."""
    s = (s or "").strip()
    s = re.sub(r"\s+", " ", s)            # collapse multiple spaces
    # Title-case ONLY if the string is all-upper or all-lower (i.e. clearly wrong).
    if s and (s.isupper() or s.islower()):
        s = s.title()
    return s


def standardize_country(s: str):
    key = (s or "").strip().lower()
    return COUNTRY_MAP.get(key, ((s or "").strip().title(), ""))


def normalize_phone(s: str) -> str:
    """Reduce all phone formats to digits, keep a leading + for country code."""
    s = (s or "").strip()
    if not s:
        return ""
    has_plus = s.startswith("+")
    digits = re.sub(r"\D", "", s)
    return ("+" + digits) if has_plus else digits


def normalize_revenue(s: str) -> str:
    """Turn '4509k' / '366317' / '' into a plain integer string of euros."""
    s = (s or "").strip().lower()
    if not s:
        return ""
    if s.endswith("k"):
        try:
            return str(int(float(s[:-1]) * 1000))
        except ValueError:
            return ""
    digits = re.sub(r"\D", "", s)
    return digits


def normalize_date(s: str) -> str:
    """Coerce mixed date formats to ISO (YYYY-MM-DD); blank if unparseable."""
    s = (s or "").strip()
    if not s:
        return ""
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y.%m.%d", "%B %d %Y"):
        try:
            return pd.to_datetime(s, format=fmt).strftime("%Y-%m-%d")
        except (ValueError, TypeError):
            continue
    return ""


def main():
    raw = pd.read_csv(ROOT / "data" / "legacy_customers_raw.csv", dtype=str).fillna("")

    # --- Step 1: clean individual fields --------------------------------
    df = pd.DataFrame()
    df["Legacy_Id__c"] = raw["legacy_id"].str.strip()           # keep for traceability
    df["Account_Name"] = raw["company_name"].apply(clean_text)
    df["Contact_FirstName"] = raw["contact_first_name"].str.strip().str.title()
    df["Contact_LastName"] = raw["contact_last_name"].str.strip().str.title()
    df["Contact_Email"] = raw["email"].str.strip().str.lower()
    df["Phone"] = raw["phone"].apply(normalize_phone)
    countries = raw["country"].apply(standardize_country)
    df["BillingCountry"] = countries.apply(lambda t: t[0])
    df["BillingCountryCode"] = countries.apply(lambda t: t[1])
    df["Industry"] = raw["industry"].apply(clean_text)
    df["AnnualRevenue"] = raw["annual_revenue_eur"].apply(normalize_revenue)
    df["Created_Date__c"] = raw["created_date"].apply(normalize_date)

    # --- Step 2: flag invalid emails (don't silently drop them) ----------
    # Business rule decision: blank out clearly-invalid emails so they don't
    # pollute Salesforce, but record WHY in a flag column for the issue log.
    valid = df["Contact_Email"].str.match(EMAIL_RE) | (df["Contact_Email"] == "")
    df["Email_Issue"] = (~valid).map({True: "INVALID_FORMAT", False: ""})
    df.loc[~valid, "Contact_Email"] = ""   # clear invalid emails

    # --- Step 3: deduplicate on a business key ---------------------------
    # Keep the FIRST occurrence of each company+contact combo. Real projects
    # use survivorship rules (keep most-complete record); first-wins is a fine
    # starting point and easy to explain.
    df["_dupe_key"] = (df["Account_Name"].str.lower() + "|"
                       + df["Contact_FirstName"].str.lower() + "|"
                       + df["Contact_LastName"].str.lower())
    before = len(df)
    df = df.drop_duplicates(subset="_dupe_key", keep="first").copy()
    removed = before - len(df)
    df = df.drop(columns="_dupe_key")

    # --- Step 4: split into clean vs. needs-review -----------------------
    # A record that can't be loaded cleanly should be SET ASIDE, not forced in.
    # Here: missing required Account_Name or LastName -> rejected for manual fix.
    needs_review = (df["Account_Name"].str.strip() == "") | \
                   (df["Contact_LastName"].str.strip() == "")
    rejected = df[needs_review].copy()
    clean = df[~needs_review].copy()

    # --- Step 5: write outputs -------------------------------------------
    clean.to_csv(ROOT / "data" / "cleaned_accounts.csv", index=False)
    rejected.to_csv(ROOT / "data" / "rejected_rows.csv", index=False)

    print(f"Input rows:           {before}")
    print(f"Duplicates removed:   {removed}")
    print(f"Rejected (review):    {len(rejected)}")
    print(f"Clean rows written:   {len(clean)}")
    print(f"Invalid emails fixed: {(df['Email_Issue'] == 'INVALID_FORMAT').sum()}")
    print("\nWrote data/cleaned_accounts.csv and data/rejected_rows.csv")


if __name__ == "__main__":
    main()
