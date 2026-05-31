# Reconciliation Report — Legacy → Salesforce Migration

**Purpose:** Prove the migration is accounted-for: every legacy record was either
loaded, intentionally deduplicated, or set aside for manual review. Nothing was
silently lost. This is the document a data owner signs off on.

## Record counts

| Stage | Count | Explanation |
|---|---|---|
| Legacy source rows | 440 | Raw export from the (simulated) legacy system |
| Duplicates removed | 41 | Same company + contact, kept first occurrence |
| Rejected for manual review | 0 | Missing a required field (none in this run) |
| **Clean rows loaded to Salesforce** | **399** | 440 − 41 − 0 = 399 ✓ |

**Reconciliation check:** 399 (loaded) + 41 (deduped) + 0 (rejected) = 440 (source). **Balanced.**

## Data quality improvements (before → after)

| Issue | Before | After |
|---|---|---|
| Distinct country spellings | 27 | 6 (standardized + ISO code added) |
| Invalid email formats | 43 | 0 (blanked + flagged in `Email_Issue`) |
| Phone format variants | 5+ | 1 normalized format |
| Revenue formats (`4509k`, blank, raw) | 3 | 1 integer format |
| Date formats | 4 | 1 (ISO `YYYY-MM-DD`) |

## Canonical country list after cleaning
Denmark, France, Germany, Italy, Netherlands, United Kingdom

## How to reproduce
```bash
python scripts/generate_legacy_data.py     # create messy source
python scripts/validate.py data/legacy_customers_raw.csv   # profile problems
python scripts/clean_and_transform.py       # clean + map + dedupe
python scripts/validate.py data/cleaned_accounts.csv       # prove it's fixed
```
