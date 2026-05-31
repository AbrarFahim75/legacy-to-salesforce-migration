# Legacy System → Salesforce Data Migration Simulator

A hands-on simulation of migrating B2B customer data from a messy legacy system
into a Salesforce-style data model — focused on **data quality, validation,
deduplication, and reconciliation**. Built to practice the real-world workflow of
a CRM data migration project.

> **What this demonstrates:** profiling dirty data, standardizing inconsistent
> values, validating and flagging bad records, deduplicating on a business key,
> mapping legacy fields to Salesforce objects, and reconciling before/after
> counts so nothing is silently lost.

## The scenario

A (simulated) legacy system exports ~440 customer records. Like real legacy data,
it's messy: 27 different spellings for 6 countries, broken email addresses, five
different phone formats, mixed revenue notation (`4509k` vs `366317`), four date
formats, duplicates, and missing values. The goal is to produce a clean,
Salesforce-ready file and **prove** the migration is complete and accounted-for.

## Pipeline (ETL)

```
legacy_customers_raw.csv   →   profile   →   clean + map + dedupe   →   cleaned_accounts.csv
   (Extract)                  (validate.py)     (clean_and_transform.py)      (Load via Data Loader)
```

## Results (this run)

| Metric | Before | After |
|---|---|---|
| Records | 440 | 399 loaded (+ 41 duplicates removed) |
| Country spellings | 27 | 6 (standardized, ISO codes added) |
| Invalid emails | 43 | 0 (blanked + flagged) |
| Phone formats | 5+ | 1 |
| Date formats | 4 | 1 (ISO 8601) |

Full breakdown in [`docs/reconciliation_report.md`](docs/reconciliation_report.md).

## Repository structure

```
legacy-to-salesforce-migration/
├── README.md
├── requirements.txt
├── data/
│   ├── legacy_customers_raw.csv     # messy source (generated)
│   ├── field_mapping.csv            # legacy field → Salesforce field
│   ├── cleaned_accounts.csv         # Salesforce-ready output
│   └── rejected_rows.csv            # records needing manual review
├── scripts/
│   ├── generate_legacy_data.py      # creates the messy source data
│   ├── validate.py                  # profiles data quality issues
│   └── clean_and_transform.py       # the core cleaning + mapping + dedup
├── docs/
│   ├── data_issue_log.csv           # issue → root cause → action → owner
│   └── reconciliation_report.md     # before/after counts, sign-off doc
└── dashboards/
    └── data_quality_dashboard.md    # spec for a Power BI quality dashboard
```

## How to run

```bash
pip install -r requirements.txt

python scripts/generate_legacy_data.py                  # 1. create messy data
python scripts/validate.py data/legacy_customers_raw.csv # 2. see the problems
python scripts/clean_and_transform.py                   # 3. clean + map + dedupe
python scripts/validate.py data/cleaned_accounts.csv     # 4. prove it's fixed
```

## Loading into Salesforce (optional, recommended)

1. Sign up for a free [Salesforce Developer Org](https://developer.salesforce.com/signup).
2. Download **Salesforce Data Loader** (free, official).
3. Use Data Loader to **Insert** `data/cleaned_accounts.csv` into the Account
   (and Contact) objects, matching columns to fields per `data/field_mapping.csv`.
4. Run a report in Salesforce (e.g. *Accounts missing a phone number*) to confirm
   the data landed correctly — this is the validation step done inside the CRM.

## Key concepts demonstrated

- **Data profiling** — measuring completeness, validity, consistency before acting
- **Standardization** — reference-map lookups for inconsistent categorical values
- **Validation** — format checks (email) with flag-don't-drop handling
- **Deduplication** — business-key matching with a survivorship rule
- **Field mapping** — translating a legacy schema to a target CRM schema
- **Reconciliation** — balancing source vs. loaded vs. deduped vs. rejected

## Tech

Python · pandas · Salesforce Developer Org · Data Loader · (Power BI for dashboard)

---

*Built as a learning project to practice CRM data migration and data quality work.*
