# Power BI Data Quality Dashboard — Spec

Build this in Power BI Desktop (free) using `data/cleaned_accounts.csv` (and
optionally `data/legacy_customers_raw.csv` for before/after comparison). This is
exactly the kind of "data quality report/dashboard" the Danfoss role asks for.

## Data sources
- `cleaned_accounts.csv` (main)
- `data_issue_log.csv` (for the issue-type breakdown)

## Suggested visuals

1. **KPI cards (top row)**
   - Total records loaded
   - Duplicates removed
   - Invalid emails fixed
   - Overall completeness % (avg across key fields)

2. **Field completeness bar chart**
   - One bar per field (Email, Phone, Industry, AnnualRevenue, Created_Date)
   - Value = % non-blank. Instantly shows which fields are weakest.

3. **Records by country (map or bar)**
   - Using `BillingCountry` / `BillingCountryCode`
   - Demonstrates the standardization worked (6 clean countries)

4. **Issues by type (from data_issue_log.csv)**
   - Bar chart of issue_type counts — communicates the work done to stakeholders

5. **Before vs. after country spellings**
   - Card or simple visual: 27 → 6. A great "impact" story.

## Steps in Power BI
1. Get Data → Text/CSV → load `cleaned_accounts.csv`.
2. In Power Query, set column types; add a calculated column for each field like
   `Email_Filled = if [Contact_Email] <> "" then 1 else 0`.
3. Create measures, e.g. `Email Completeness % = AVERAGE(Email_Filled) * 100`.
4. Build the visuals above; add slicers for Country and Industry.
5. Export a screenshot into the repo and link it from the README.

## Tip
Keep it simple and business-readable. The goal isn't a fancy dashboard — it's a
clear one a non-technical data owner can glance at and understand the data's health.
