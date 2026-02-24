# SaaS Billing Reconciliation Engine (Python)

## Overview

This project is a production-style reconciliation engine built in Python
to automate invoice and credit note validation between:

-   Accounting exports (Xero-style data)
-   Subscription billing exports (Chargebee-style data)

The goal is to eliminate manual reconciliation work and reduce month-end
financial risk by automatically identifying mismatches and exceptions.

------------------------------------------------------------------------

## Business Problem

Finance and Revenue Operations teams often reconcile:

-   Subscription billing invoices (Chargebee)
-   Accounting system records (Xero)

Manual reconciliation is:

-   Time-consuming
-   Error-prone
-   Difficult to audit
-   Risky during month-end close

This engine reduces reconciliation effort to structured exception review
only.

------------------------------------------------------------------------

## Core Capabilities

✔ Bidirectional reconciliation (Chargebee → Xero and Xero → Chargebee)\
✔ Invoice and credit note classification\
✔ Multi-entity handling (Agorapulse / Mention structure example)\
✔ Zero-value document filtering\
✔ Discount filtering logic\
✔ Exception detection and structured reporting\
✔ Automated CSV output reports\
✔ Logging and run metadata tracking\
✔ Alert stubs ready for Slack / Email / n8n integration

------------------------------------------------------------------------

## Tech Stack

-   Python 3.13
-   Pandas
-   CSV & Excel ingestion
-   Modular architecture
-   Structured logging

------------------------------------------------------------------------

## Project Structure

reconciliation-engine-public/ │ ├── main.py ├── reconciliation_engine.py
├── xero_export.xlsx ├── cb_ap_invoices.csv ├── cb_ap_credit_notes.csv
├── cb_mention_invoices.csv ├── cb_mention_credit_notes.csv │ ├──
config/ ├── logs/ (generated at runtime) ├── outputs/ (generated at
runtime) └── README.md

------------------------------------------------------------------------

## How It Works

1.  Loads Xero export (Excel)
2.  Classifies document type (invoice / credit note)
3.  Resolves entity from account & contact logic
4.  Filters zero-value and non-impact invoices
5.  Loads Chargebee exports (per entity)
6.  Performs bidirectional ID comparison
7.  Generates:
    -   Missing invoices report
    -   Excluded zero-value report
    -   Reconciliation summary
    -   Run metadata log

------------------------------------------------------------------------

## How To Run

1.  Install dependencies

pip install pandas openpyxl

2.  Place required input files in project root:

-   xero_export.xlsx
-   cb_ap_invoices.csv
-   cb_ap_credit_notes.csv
-   cb_mention_invoices.csv
-   cb_mention_credit_notes.csv

3.  Execute:

python main.py

------------------------------------------------------------------------

## Output Files

After successful execution, the following files are generated inside
/outputs:

-   missing_invoices.csv
-   excluded_zero_value.csv
-   reconciliation_summary.csv
-   run_metadata.csv

Logs are written to:

-   logs/reconciliation.log

------------------------------------------------------------------------

## Sample Execution Output

Run completed with status: success

------------------------------------------------------------------------

## Architecture Notes

-   Core reconciliation logic separated from orchestration layer
-   Designed for future API integration
-   Alert framework ready for production monitoring tools
-   Easily extendable for additional entities or billing platforms

------------------------------------------------------------------------

## Portfolio Positioning

This project demonstrates practical automation skills for:

-   SaaS Revenue Operations
-   Finance Controls
-   Subscription Billing
-   Month-end reconciliation automation

It reflects real-world financial complexity including:

-   Multi-entity accounting
-   Credit note handling
-   Discount edge cases
-   Zero-value exclusion rules
-   Structured audit reporting

------------------------------------------------------------------------

## Future Enhancements

-   Direct API integration (Xero / Chargebee)
-   Slack alert integration
-   Scheduled execution (n8n / cron)
-   Dashboard layer (Power BI / Streamlit)
-   Database-backed storage
