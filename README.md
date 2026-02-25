# SaaS Billing Reconciliation Engine (Python)

## Overview

This project is a production-style reconciliation engine built in Python
to automate invoice and credit note validation between:

-   Accounting system exports (Excel format)
-   Subscription billing exports (CSV format)

The engine performs bidirectional reconciliation and generates
structured exception reports, reducing manual reconciliation effort and
improving financial control reliability.

------------------------------------------------------------------------

## Business Problem

Finance and Revenue Operations teams frequently reconcile:

-   Subscription billing data
-   Accounting system records

Manual reconciliation is:

-   Time-consuming
-   Error-prone
-   Difficult to audit
-   Risky during month-end close

This engine reduces reconciliation effort to structured exception review
only.

------------------------------------------------------------------------

## Core Capabilities

-   Bidirectional reconciliation (Billing → Accounting and Accounting →
    Billing)
-   Invoice and credit note classification
-   Multi-entity handling (Entity_A / Entity_B example structure)
-   Zero-value document filtering
-   Discount filtering logic
-   Exception detection with structured reporting
-   Automated CSV output reports
-   Structured logging
-   Run metadata tracking
-   Alert framework stubs (ready for Slack / Email / workflow tools)

------------------------------------------------------------------------

## Tech Stack

-   Python 3.13
-   Pandas
-   Excel ingestion (openpyxl)
-   Modular architecture
-   Structured logging

------------------------------------------------------------------------

## Project Structure

reconciliation-engine-public/

-   main.py
-   reconciliation_engine.py
-   xero_export.xlsx
-   cb_entity_a\_invoices.csv
-   cb_entity_a\_credit_notes.csv
-   cb_entity_b\_invoices.csv
-   cb_entity_b\_credit_notes.csv

Generated at runtime:

-   logs/
-   outputs/

------------------------------------------------------------------------

## How It Works

1.  Loads accounting export (Excel).
2.  Classifies document type (invoice / credit note).
3.  Resolves entity from Account and Contact logic.
4.  Filters zero-value and non-impact documents.
5.  Loads billing exports per entity.
6.  Performs bidirectional invoice ID comparison.
7.  Generates:
    -   Missing invoices report
    -   Excluded zero-value report
    -   Reconciliation summary
    -   Run metadata log

------------------------------------------------------------------------

## How To Run

1.  Install dependencies:

    pip install -r requirements.txt

2.  Ensure required input files exist in project root:

    -   xero_export.xlsx
    -   cb_entity_a\_invoices.csv
    -   cb_entity_a\_credit_notes.csv
    -   cb_entity_b\_invoices.csv
    -   cb_entity_b\_credit_notes.csv

3.  Execute:

    python main.py

------------------------------------------------------------------------

## Output Files

After successful execution, the following files are generated in the
`outputs` directory:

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
-   Structured output enables dashboard integration

------------------------------------------------------------------------

## Portfolio Positioning

This project demonstrates automation capability in:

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

-   Direct API integration (accounting / billing platforms)
-   Slack alert integration
-   Scheduled execution (cron / workflow automation tools)
-   Dashboard layer (Streamlit / BI integration)
-   Database-backed storage
-   Automated exception summaries
