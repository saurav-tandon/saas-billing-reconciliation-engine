import csv
import time
from datetime import datetime
import os
import logging
import smtplib
import pandas as pd
from email.message import EmailMessage
from reconciliation_engine import run_reconciliation

# =====================
# PATHS & CONFIG
# =====================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")
LOG_DIR = os.path.join(BASE_DIR, "logs")

RUN_META_FILE = os.path.join(OUTPUT_DIR, "run_metadata.csv")
SUMMARY_FILE = os.path.join(OUTPUT_DIR, "reconciliation_summary.csv")
MISSING_FILE = os.path.join(OUTPUT_DIR, "missing_invoices.csv")
EXCLUDED_FILE = os.path.join(OUTPUT_DIR, "excluded_zero_value.csv")

LOG_FILE = os.path.join(LOG_DIR, "reconciliation.log")

os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

# =====================
# ALERT STUBS (FUTURE)
# =====================

def notify_failure(error_message):
    logging.error(f"ALERT: Reconciliation failed - {error_message}")
    # future: Slack / n8n / PagerDuty

def send_failure_email(error_message):
    """
    Stub only. Not enabled.
    """
    msg = EmailMessage()
    msg["Subject"] = "❌ Reconciliation Automation Failed"
    msg["From"] = "your_email@gmail.com"
    msg["To"] = "your_email@gmail.com"

    msg.set_content(f"""
Reconciliation automation failed.

Error:
{error_message}

Please check logs for details.
""")

    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.starttls()
        # server.login(...)  # intentionally disabled
        server.send_message(msg)

# =====================
# MAIN
# =====================

def main():
    logging.info("========================================")
    logging.info("STARTING XERO–CHARGEBEE RECONCILIATION")
    logging.info("========================================")

    start_time = datetime.now()
    start_ts = time.time()
    run_date = start_time.date().isoformat()

    status = "success"
    errors = ""

    xero_rows_loaded = 0
    chargebee_rows_loaded = 0

    try:
        logging.info(f"Reconciliation run started for {run_date}")
        logging.info("Starting reconciliation engine")

        # ---- CORE ENGINE ----
        results = run_reconciliation(config={})

        matched_count = results["matched_count"]
        missing_count = results["missing_count"]
        zero_value_excluded = results["zero_value_excluded_count"]

        logging.info(
            f"Reconciliation completed | matched={matched_count} "
            f"| missing={missing_count} | zero_excluded={zero_value_excluded}"
        )

        # =====================
        # WRITE missing_invoices.csv
        # =====================

        with open(MISSING_FILE, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "run_date",
                    "entity",
                    "source",
                    "invoice_id",
                    "customer_name",
                    "invoice_date",
                    "due_date",
                    "currency",
                    "amount",
                    "aging_bucket",
                    "reason",
                    "notes",
                ],
            )
            writer.writeheader()

            for row in results["missing_invoices"]:
                row["run_date"] = run_date
                writer.writerow(row)

        logging.info("missing_invoices.csv written")

        # =====================
        # FINALISE missing_invoices.csv
        # (add missing_in + doc_type)
        # =====================

        df_missing = pd.read_csv(MISSING_FILE)

        df_missing["missing_in"] = df_missing["reason"].map({
            "missing_in_xero": "Xero",
            "missing_in_cb": "Chargebee",
        })

        df_missing["doc_type"] = df_missing["invoice_id"].apply(
            lambda x: "credit_note"
            if str(x).upper().startswith("CN")
            else "invoice"
        )

        df_missing.to_csv(MISSING_FILE, index=False)

        # =====================
        # WRITE excluded_zero_value.csv
        # =====================

        with open(EXCLUDED_FILE, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "run_date",
                    "entity",
                    "source",
                    "invoice_id",
                    "invoice_date",
                    "currency",
                    "amount",
                    "exclusion_reason",
                ],
            )
            writer.writeheader()

            for row in results["excluded_invoices"]:
                row["run_date"] = run_date
                writer.writerow(row)

        logging.info("excluded_zero_value.csv written")

        # =====================
        # WRITE reconciliation_summary.csv
        # =====================

        total = matched_count + missing_count
        match_percentage = round(
            (matched_count / total) * 100, 2
        ) if total > 0 else 0

        with open(SUMMARY_FILE, mode="a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                run_date,
                "ALL",
                0,  # total_xero_invoices (future)
                0,  # total_chargebee_invoices (future)
                matched_count,
                missing_count,
                zero_value_excluded,
                match_percentage,
            ])

        logging.info("reconciliation_summary.csv updated")

    except Exception as e:
        status = "failed"
        errors = str(e)
        logging.error(f"Reconciliation failed: {errors}")
        notify_failure(errors)

        try:
            send_failure_email(errors)
        except Exception as alert_error:
            logging.error(
                f"Failed to send failure alert: {alert_error}"
            )

    finally:
        end_time = datetime.now()
        duration_seconds = int(time.time() - start_ts)

        with open(RUN_META_FILE, mode="a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                run_date,
                start_time.strftime("%H:%M:%S"),
                end_time.strftime("%H:%M:%S"),
                duration_seconds,
                status,
                xero_rows_loaded,
                chargebee_rows_loaded,
                errors,
            ])

        logging.info(
            f"Run completed | status={status} | duration={duration_seconds}s"
        )
        logging.info("========================================")
        logging.info("RECONCILIATION RUN FINISHED")
        logging.info("========================================")

        print(f"Run completed with status: {status}")

        import sys
        sys.exit(1 if status == "failed" else 0)


if __name__ == "__main__":
    main()
