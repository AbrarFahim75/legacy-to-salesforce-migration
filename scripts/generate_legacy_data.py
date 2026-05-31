"""
generate_legacy_data.py
------------------------
Creates a realistic "messy legacy system export" of B2B customer data.

WHY THIS EXISTS:
Real legacy systems produce dirty data. Before we can practice CLEANING and
MIGRATING data into Salesforce, we need data that has the same problems you'll
see at work: duplicates, missing values, inconsistent country names, bad email
formats, inconsistent phone formats, stray whitespace, and inconsistent casing.

This deliberately injects those problems so the cleaning notebook has something
real to fix. Run this once to (re)generate data/legacy_customers_raw.csv.

Usage:
    python scripts/generate_legacy_data.py
"""

import csv
import random
from pathlib import Path

random.seed(42)  # reproducible "mess" so your results are consistent every run

# ---- Building blocks for fake-but-realistic B2B account data ----------------

COMPANY_STEMS = [
    "Nordwind", "Hanseatic", "Elbe", "Baltic", "Rheinmetall Parts", "Siemens Kuehl",
    "Bosch Cooling", "Vestas Components", "MAN Marine", "ThyssenKrupp Drives",
    "Wartsila Service", "Grundfos Pumps", "Wilo Systems", "KSB Engineering",
    "Festo Automation", "SEW Motors", "Lenze Drives", "ABB Hamburg", "Schaeffler North",
    "Continental Cold", "Liebherr Marine", "Jungheinrich Logistik", "Still GmbH",
    "Aurubis Metals", "Beiersdorf Plant", "Airbus Hangar", "Lufthansa Technik Parts",
]
COMPANY_SUFFIXES = ["GmbH", "AG", "GmbH & Co. KG", "SE", "Ltd", "B.V.", "A/S", "S.r.l."]

FIRST_NAMES = ["Anna", "Lukas", "Mara", "Jonas", "Sofia", "Felix", "Lena", "Max",
               "Emma", "Paul", "Mia", "Tim", "Lara", "Finn", "Nora", "Jan"]
LAST_NAMES = ["Schmidt", "Mueller", "Weber", "Fischer", "Becker", "Hoffmann",
              "Wagner", "Schulz", "Koch", "Richter", "Klein", "Wolf", "Neumann"]

# Country stored INCONSISTENTLY on purpose -- a classic migration headache.
# Same country, many spellings. Your cleaning step must standardize these.
COUNTRY_VARIANTS = [
    ["Germany", "germany", "DE", "Deutschland", "GERMANY", " Germany "],
    ["Denmark", "DK", "Danmark", "denmark"],
    ["Netherlands", "NL", "Holland", "The Netherlands", "netherlands"],
    ["Italy", "IT", "Italia", "italy"],
    ["United Kingdom", "UK", "U.K.", "Great Britain", "England"],
    ["France", "FR", "france", "FRANCE"],
]

INDUSTRIES = ["Manufacturing", "manufacturing", "Marine", "Energy", "energy",
              "Automotive", "Logistics", "", "Refrigeration", "HVAC"]


def messy_email(first, last, company_stem):
    """Generate an email, sometimes broken on purpose."""
    domain = company_stem.lower().split()[0].replace(".", "") + ".com"
    base = f"{first.lower()}.{last.lower()}@{domain}"
    roll = random.random()
    if roll < 0.08:
        return ""                       # missing email
    if roll < 0.14:
        return base.replace("@", "")    # missing @ -> invalid
    if roll < 0.18:
        return base.replace(".com", "") # missing TLD -> invalid
    if roll < 0.22:
        return f"  {base}  "            # stray whitespace
    if roll < 0.26:
        return base.upper()             # inconsistent casing
    return base


def messy_phone():
    """Phone numbers in many formats -- realistic and annoying."""
    n = f"{random.randint(100,999)}{random.randint(1000000,9999999)}"
    fmt = random.random()
    if fmt < 0.10:
        return ""                                   # missing
    if fmt < 0.35:
        return f"+49 {n[:3]} {n[3:]}"               # +country spaced
    if fmt < 0.55:
        return f"0{n}"                              # leading zero, no spaces
    if fmt < 0.70:
        return f"+49-{n[:3]}-{n[3:]}"               # dashes
    if fmt < 0.85:
        return f"({n[:3]}) {n[3:]}"                 # parentheses
    return n                                        # raw digits


def make_company_name(stem):
    suffix = random.choice(COMPANY_SUFFIXES)
    name = f"{stem} {suffix}"
    roll = random.random()
    if roll < 0.10:
        name = f"  {name} "        # stray whitespace
    elif roll < 0.18:
        name = name.upper()        # inconsistent casing
    elif roll < 0.24:
        name = name.lower()
    return name


def build_rows(n_base=400):
    rows = []
    legacy_id = 1000
    for _ in range(n_base):
        stem = random.choice(COMPANY_STEMS)
        country_group = random.choice(COUNTRY_VARIANTS)
        country = random.choice(country_group)
        first = random.choice(FIRST_NAMES)
        last = random.choice(LAST_NAMES)
        legacy_id += 1

        row = {
            "legacy_id": f"CUST-{legacy_id}",
            "company_name": make_company_name(stem),
            "contact_first_name": first,
            "contact_last_name": last,
            "email": messy_email(first, last, stem),
            "phone": messy_phone(),
            "country": country,
            "industry": random.choice(INDUSTRIES),
            "annual_revenue_eur": random.choice(
                ["", str(random.randint(50000, 50000000)),
                 f"{random.randint(50,5000)}k"]   # mixed formats: blank, number, "500k"
            ),
            "created_date": random.choice(
                ["2021-03-14", "14/03/2021", "2021.03.14", "", "March 14 2021"]
            ),  # inconsistent date formats -- another classic problem
        }
        rows.append(row)

    # ---- Inject DUPLICATES on purpose -----------------------------------
    # Migration teams spend huge effort on dedup. Create ~40 near-duplicates:
    # same company+contact but a different legacy_id and slightly different data.
    for _ in range(40):
        original = random.choice(rows[:n_base])
        dup = dict(original)
        legacy_id += 1
        dup["legacy_id"] = f"CUST-{legacy_id}"
        # tweak something so it's a "fuzzy" duplicate, not identical
        if random.random() < 0.5:
            dup["email"] = (dup["email"] or "").upper()
        else:
            dup["phone"] = messy_phone()
        rows.append(dup)

    random.shuffle(rows)
    return rows


def main():
    out = Path(__file__).resolve().parents[1] / "data" / "legacy_customers_raw.csv"
    rows = build_rows()
    fieldnames = list(rows[0].keys())
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} messy rows to {out}")


if __name__ == "__main__":
    main()
