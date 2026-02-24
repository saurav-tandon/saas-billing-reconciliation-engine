import pandas as pd
import os

# =====================
# HELPERS
# =====================

def classify_doc_type(source):
    s = str(source).lower()
    if "receivable invoice" in s:
        return "invoice"
    elif "receivable credit note" in s:
        return "credit_note"
    return None


def classify_entity_from_contact(contact):
    c = str(contact).lower()
    mention_keywords = [
        "systeme", "mention", "stadthaus", "mess", "verlag", "institut"
    ]
    if any(k in c for k in mention_keywords):
        return "Mention"
    return None


def resolve_invoice_entity(df):
    accounts = (
        df["Account"]
        .dropna()
        .astype(str)
        .str.strip()
        .str.lower()
        .tolist()
    )

    if any(a.startswith("mention") for a in accounts):
        return "Mention"
    if any(a.startswith("ventes") for a in accounts):
        return "Agorapulse"

    contacts = df["Contact"].dropna().astype(str).tolist()
    for c in contacts:
        if classify_entity_from_contact(c):
            return "Mention"

    return "Agorapulse"


# ---------- AMOUNT RESOLVERS (FINAL & CORRECT) ----------

def resolve_cb_invoice_amount(row):
    """
    Chargebee INVOICE:
    value = Payments + Amount Due
    zero-value only if both are 0
    """
    payments = pd.to_numeric(row.get("Payments"), errors="coerce")
    amount_due = pd.to_numeric(row.get("Amount Due"), errors="coerce")

    payments = 0 if pd.isna(payments) else payments
    amount_due = 0 if pd.isna(amount_due) else amount_due

    return payments + amount_due


def resolve_cb_credit_note_amount(row):
    """
    Chargebee CREDIT NOTE:
    value = Total
    """
    total = pd.to_numeric(row.get("Total"), errors="coerce")
    return 0 if pd.isna(total) else total


# =====================
# ENGINE
# =====================

def run_reconciliation(config=None):

    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

    XERO_FILE = os.path.join(BASE_DIR, "xero_export.xlsx")

    CB_FILES = {
        "Agorapulse": {
            "invoice": os.path.join(BASE_DIR, "cb_ap_invoices.csv"),
            "credit_note": os.path.join(BASE_DIR, "cb_ap_credit_notes.csv"),
        },
        "Mention": {
            "invoice": os.path.join(BASE_DIR, "cb_mention_invoices.csv"),
            "credit_note": os.path.join(BASE_DIR, "cb_mention_credit_notes.csv"),
        },
    }

    ACCOUNT_COL = "Account"
    ACCOUNT_CODE_COL = "Account Code"

    # ---------------------
    # LOAD & PREP XERO
    # ---------------------

    xero = pd.read_excel(XERO_FILE)
    xero["Invoice Number"] = xero["Invoice Number"].astype(str)
    xero["doc_type"] = xero["Source"].apply(classify_doc_type)

    invoice_entities = (
        xero.groupby("Invoice Number", group_keys=False)
        .apply(resolve_invoice_entity, include_groups=False)
    )

    xero["entity"] = xero["Invoice Number"].map(invoice_entities)

    xero = xero[
        xero["doc_type"].isin(["invoice", "credit_note"]) &
        xero["entity"].isin(["Agorapulse", "Mention"])
    ]

    # ---------------------
    # DISCARD ZERO / NO-IMPACT XERO DOCS
    # ---------------------

    xero["Invoice Total (Source)"] = pd.to_numeric(
        xero["Invoice Total (Source)"], errors="coerce"
    ).fillna(0)

    invoice_row_count = xero.groupby("Invoice Number").size()
    xero["row_count"] = xero["Invoice Number"].map(invoice_row_count)

    discard_mask = (
        (xero["Invoice Total (Source)"] == 0) |
        (
            (xero["row_count"] == 1) &
            (xero[ACCOUNT_COL].isna() | (xero[ACCOUNT_COL].astype(str).str.strip() == "")) &
            (xero[ACCOUNT_CODE_COL].isna() | (xero[ACCOUNT_CODE_COL].astype(str).str.strip() == ""))
        )
    )

    discarded = xero[discard_mask].copy()
    xero = xero[~discard_mask].copy()

    discarded_ids = set(discarded["Invoice Number"].astype(str))

    excluded_invoices = [
        {
            "entity": r["entity"],
            "source": "Xero",
            "invoice_id": r["Invoice Number"],
            "invoice_date": r.get("Invoice Date"),
            "currency": r.get("Currency"),
            "amount": r.get("Invoice Total (Source)", 0),
            "exclusion_reason": "zero_value_invoice",
        }
        for _, r in discarded.iterrows()
    ]

    # ---------------------
    # BIDIRECTIONAL RECONCILIATION
    # ---------------------

    missing_invoices = []
    matched_count = 0

    for entity, docs in CB_FILES.items():
        for doc_type, cb_file in docs.items():

            cb = pd.read_csv(cb_file)

            id_col = "Invoice Number" if doc_type == "invoice" else "Credit Note Number"
            cb[id_col] = cb[id_col].astype(str)

            if "Discount %" in cb.columns:
                cb["Discount %"] = pd.to_numeric(
                    cb["Discount %"], errors="coerce"
                ).fillna(0)
                cb = cb[cb["Discount %"] < 100]

            cb = cb[~cb[id_col].isin(discarded_ids)]

            xero_subset = xero[
                (xero["entity"] == entity) &
                (xero["doc_type"] == doc_type)
            ]

            cb_ids = set(cb[id_col])
            xero_ids = set(xero_subset["Invoice Number"])

            # ---- CB → Xero (missing in Xero)
            for _, r in cb[cb[id_col].isin(cb_ids - xero_ids)].iterrows():

                if doc_type == "invoice":
                    amount = resolve_cb_invoice_amount(r)
                else:
                    amount = resolve_cb_credit_note_amount(r)

                if amount == 0:
                    excluded_invoices.append({
                        "entity": entity,
                        "source": "Chargebee",
                        "invoice_id": r[id_col],
                        "invoice_date": (
                            r.get("Invoice Date")
                            if doc_type == "invoice"
                            else r.get("Credit Note Date") or r.get("Date")
                        ),
                        "currency": r.get("Currency"),
                        "amount": amount,
                        "exclusion_reason": "zero_value_invoice",
                    })
                    continue

                customer_name = (
                    r.get("Customer Name")
                    or r.get("Customer Company")
                    or r.get("Customer")
                )

                if doc_type == "invoice":
                    invoice_date = r.get("Invoice Date")
                    due_date = r.get("Due Date")
                else:
                    invoice_date = r.get("Credit Note Date") or r.get("Date")
                    due_date = None

                missing_invoices.append({
                    "entity": entity,
                    "source": "Chargebee",
                    "invoice_id": r[id_col],
                    "customer_name": customer_name,
                    "invoice_date": invoice_date,
                    "due_date": due_date,
                    "currency": r.get("Currency"),
                    "amount": amount,
                    "aging_bucket": "0-30",
                    "reason": "missing_in_xero",
                    "notes": "",
                })

            # ---- Xero → CB (missing in Chargebee)
            for _, r in xero_subset[
                xero_subset["Invoice Number"].isin(xero_ids - cb_ids)
            ].iterrows():

                amount = r.get("Invoice Total (Source)", 0)

                if amount == 0:
                    excluded_invoices.append({
                        "entity": entity,
                        "source": "Xero",
                        "invoice_id": r["Invoice Number"],
                        "invoice_date": r.get("Invoice Date"),
                        "currency": r.get("Currency"),
                        "amount": amount,
                        "exclusion_reason": "zero_value_invoice",
                    })
                    continue

                missing_invoices.append({
                    "entity": entity,
                    "source": "Xero",
                    "invoice_id": r["Invoice Number"],
                    "customer_name": r.get("Contact"),
                    "invoice_date": r.get("Invoice Date"),
                    "due_date": None,
                    "currency": r.get("Currency"),
                    "amount": amount,
                    "aging_bucket": "0-30",
                    "reason": "missing_in_cb",
                    "notes": "",
                })

            matched_count += len(cb_ids & xero_ids)

    return {
        "matched_count": matched_count,
        "missing_count": len(missing_invoices),
        "zero_value_excluded_count": len(excluded_invoices),
        "missing_invoices": missing_invoices,
        "excluded_invoices": excluded_invoices,
    }
