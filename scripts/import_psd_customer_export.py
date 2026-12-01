#!/usr/bin/env python3
"""
Import PSD customer master export (Square CRM) into DepotChaos.

Source: export-20261201-234925---*.csv (61-col Square customer export)
Target: data/depot_chaos/unified.db -> psd_customer_master (new rich table)

Preserves the full customer-of-record dataset (POS equipment, products, tax,
contacts, lifetime spend). Square Customer ID is the natural unique key.

Also computes dedup keys and placeholder flags so a separate review pass can
surface merge candidates WITHOUT auto-merging (merge is a human decision).
"""
import csv, json, re, sqlite3, sys
from datetime import datetime, timezone
from collections import defaultdict

DB = "/root/.openclaw/workspace/data/depot_chaos/unified.db"
CSV = "/root/.openclaw/media/inbound/export-20261201-234925---a97132d5-9919-4b89-8ca5-6b3123d226e6.csv"

csv.field_size_limit(10**9)

def norm(s):
    return re.sub(r"\s+", " ", (s or "").strip())

def dedup_key(r):
    return "|".join([
        norm(r["Company Name"]).lower(),
        norm(r["Street Address 1"]).lower(),
        norm(r["City"]).lower(),
        norm(r["State"]).lower(),
    ])

def money(v):
    if not v:
        return None
    v = v.replace("$", "").replace(",", "").strip()
    try:
        return float(v)
    except ValueError:
        return None

def to_int(v):
    if not v:
        return None
    try:
        return int(str(v).strip())
    except ValueError:
        return None

def main():
    con = sqlite3.connect(DB)
    cur = con.cursor()

    # Precompute dedup groups across the whole file first
    rows = []
    with open(CSV, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            rows.append(row)

    key_count = defaultdict(int)
    for r in rows:
        key_count[dedup_key(r)] += 1

    # Create rich table
    cur.execute("DROP TABLE IF EXISTS psd_customer_master")
    cur.execute("""
        CREATE TABLE psd_customer_master (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            square_customer_id TEXT UNIQUE,
            reference_id TEXT,
            first_name TEXT, last_name TEXT, nickname TEXT,
            company_name TEXT, email TEXT, phone TEXT,
            street1 TEXT, street2 TEXT, city TEXT, state TEXT, postal_code TEXT,
            birthday TEXT, memo TEXT,
            creation_source TEXT, first_visit TEXT, last_visit TEXT,
            transaction_count INTEGER, lifetime_spend REAL,
            email_subscription_status TEXT, fax TEXT,
            contact_status TEXT, second_contact TEXT, second_contact_phone TEXT,
            billing_email TEXT, other_email TEXT,
            system_type TEXT, workstation TEXT, num_terminals INTEGER,
            cloud_services TEXT, rhq TEXT, rhq_online TEXT,
            warranty_date TEXT, credit_card_provider TEXT, merchant TEXT,
            pos_software TEXT, machine TEXT, version TEXT, license_number TEXT,
            receipt_printer TEXT, cash_drawer TEXT, remote_kitchen_printer TEXT,
            scale TEXT, scale_model TEXT, scanner TEXT, emv_device TEXT,
            last_supply_date TEXT,
            product1 TEXT, product2 TEXT, product3 TEXT,
            ribbon1 TEXT, ribbon2 TEXT, label_other TEXT, other_product TEXT,
            freight TEXT, tax_pct TEXT, tax_district TEXT, warranty TEXT,
            blocked_online TEXT,
            dedup_key TEXT, dedup_group_size INTEGER,
            is_placeholder INTEGER DEFAULT 0,
            raw_json TEXT,
            imported_at TEXT
        )
    """)

    inserted = 0
    for r in rows:
        dk = dedup_key(r)
        grp = key_count[dk]
        company = norm(r["Company Name"])
        fn = norm(r["First Name"]); ln = norm(r["Last Name"])
        is_placeholder = 1 if (
            company.lower() in ("zzzzzz", "test", "sample", "n/a", "")
            and not fn and not ln
        ) else 0
        # also flag zzzzz regardless
        if company.lower().startswith("zzz"):
            is_placeholder = 1

        raw = json.dumps({k: (v or "") for k, v in r.items()}, ensure_ascii=False)

        cur.execute("""
            INSERT OR REPLACE INTO psd_customer_master (
                square_customer_id, reference_id, first_name, last_name, nickname,
                company_name, email, phone, street1, street2, city, state, postal_code,
                birthday, memo, creation_source, first_visit, last_visit,
                transaction_count, lifetime_spend, email_subscription_status, fax,
                contact_status, second_contact, second_contact_phone,
                billing_email, other_email, system_type, workstation, num_terminals,
                cloud_services, rhq, rhq_online, warranty_date, credit_card_provider,
                merchant, pos_software, machine, version, license_number,
                receipt_printer, cash_drawer, remote_kitchen_printer, scale, scale_model,
                scanner, emv_device, last_supply_date, product1, product2, product3,
                ribbon1, ribbon2, label_other, other_product, freight, tax_pct,
                tax_district, warranty, blocked_online, dedup_key, dedup_group_size,
                is_placeholder, raw_json, imported_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,
                ?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            r["Square Customer ID"] or None, r["Reference ID"], fn, ln, r["Nickname"],
            company, r["Email Address"], r["Phone Number"], r["Street Address 1"],
            r["Street Address 2"], r["City"], r["State"], r["Postal Code"],
            r["Birthday"], r["Memo"], r["Creation Source"], r["First Visit"],
            r["Last Visit"], to_int(r["Transaction Count"]),
            money(r["Lifetime Spend"]), r["Email Subscription Status"], r["Fax"],
            r["Corona Status"], r["Second Contact"], r["Second Contact Phone"],
            r["Billing Email"], r["Other Email"], r["System"], r["Workstation"],
            to_int(r["# of Terminals"]), r["Cloud Services"], r["RHQ"], r["RHQ Online"],
            r["Warranty Date"], r["Credit Card Provider"], r["Merchant"],
            r["POS Software"], r["Machine"], r["Version"], r["License #"],
            r["Receipt Printer"], r["Cash Drawer"], r["Remote Kitchen Printer"],
            r["Scale"], r["Scale Model"], r["Scanner"], r["EMV Device"],
            r["Last Suppy Date"], r["Product #1"], r["Product #2"], r["Product #3"],
            r["Ribbon #1"], r["Ribbon #2"], r["Label / Other"], r["Other Product"],
            r["Freight"], r["Tax %"], r["Tax District"], r["Warranty"],
            r["Blocked from online booking"], dk, grp, is_placeholder, raw,
            datetime.now(timezone.utc).isoformat(),
        ))
        inserted += 1

    con.commit()

    # Indexes
    cur.execute("CREATE INDEX IF NOT EXISTS idx_pcm_company ON psd_customer_master(company_name)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_pcm_city ON psd_customer_master(city)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_pcm_dedup ON psd_customer_master(dedup_key)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_pcm_phone ON psd_customer_master(phone)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_pcm_email ON psd_customer_master(email)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_pcm_system ON psd_customer_master(system_type)")
    con.commit()

    # Report
    total = cur.execute("SELECT COUNT(*) FROM psd_customer_master").fetchone()[0]
    placeholders = cur.execute("SELECT COUNT(*) FROM psd_customer_master WHERE is_placeholder=1").fetchone()[0]
    dup_groups = cur.execute("SELECT COUNT(*) FROM (SELECT dedup_key FROM psd_customer_master WHERE dedup_group_size>1 GROUP BY dedup_key)").fetchone()[0]
    dup_rows = cur.execute("SELECT COUNT(*) FROM psd_customer_master WHERE dedup_group_size>1").fetchone()[0]
    with_spend = cur.execute("SELECT COUNT(*) FROM psd_customer_master WHERE lifetime_spend IS NOT NULL AND lifetime_spend>0").fetchone()[0]

    print(f"IMPORT COMPLETE")
    print(f"  total rows:        {total}")
    print(f"  placeholders:      {placeholders}")
    print(f"  dedup groups (>1): {dup_groups}  (rows involved: {dup_rows})")
    print(f"  with lifetime spend: {with_spend}")
    con.close()

if __name__ == "__main__":
    main()
