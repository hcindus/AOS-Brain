#!/usr/bin/env python3
"""
Sync canonical PSD customers -> DepotChaos leads table (is_customer=1).

For each canonical customer in psd_customer_master (merged_into IS NULL,
is_placeholder=0), upsert into `leads`. Maps rich POS/equipment data into
enrichment_data JSON. Uses a normalized (business_name, city, state) match to
mark existing scraped leads as customers rather than duplicating.
"""
import sqlite3, json, re
from datetime import datetime, timezone

DB = "/root/.openclaw/workspace/data/depot_chaos/unified.db"

def norm(s):
    return re.sub(r"\s+", " ", (s or "").strip().lower())

def spend_tier(spend):
    if not spend or spend <= 0:
        return "Tier 3"
    if spend >= 5000:
        return "Tier 1"
    if spend >= 1000:
        return "Tier 2"
    return "Tier 3"

def main():
    con = sqlite3.connect(DB)
    cur = con.cursor()

    # Load existing leads name+city+state (normalized) -> id
    existing = {}
    for lid, bn, city, st in cur.execute(
        "SELECT id, business_name, city, state FROM leads WHERE deleted=0"):
        existing[norm(bn) + "|" + norm(city) + "|" + norm(st)] = lid

    cust = list(cur.execute("""
        SELECT * FROM psd_customer_master
        WHERE merged_into IS NULL AND is_placeholder=0
    """))
    colnames = [d[0] for d in cur.description]
    idx = {c: i for i, c in enumerate(colnames)}

    inserted = 0
    updated = 0
    skipped = 0
    now = datetime.now(timezone.utc).isoformat()

    for r in cust:
        d = dict(zip(colnames, r))
        name = (d["company_name"] or "").strip()
        if not name:
            skipped += 1
            continue
        city = d["city"] or ""
        state = d["state"] or ""
        key = norm(name) + "|" + norm(city) + "|" + norm(state)

        first = (d["first_name"] or "").strip()
        last = (d["last_name"] or "").strip()
        contact_name = " ".join(x for x in [first, last] if x).strip() or None

        spend = d["lifetime_spend"]
        tier = spend_tier(spend)

        enrichment = {
            "square_customer_id": d["square_customer_id"],
            "lifetime_spend": spend,
            "transaction_count": d["transaction_count"],
            "system_type": d["system_type"],
            "pos_software": d["pos_software"],
            "machine": d["machine"],
            "workstation": d["workstation"],
            "num_terminals": d["num_terminals"],
            "merchant": d["merchant"],
            "license_number": d["license_number"],
            "emv_device": d["emv_device"],
            "scanner": d["scanner"],
            "scale_model": d["scale_model"],
            "receipt_printer": d["receipt_printer"],
            "cash_drawer": d["cash_drawer"],
            "remote_kitchen_printer": d["remote_kitchen_printer"],
            "products": [d["product1"], d["product2"], d["product3"]],
            "ribbons": [d["ribbon1"], d["ribbon2"]],
            "label_other": d["label_other"],
            "other_product": d["other_product"],
            "tax_pct": d["tax_pct"],
            "tax_district": d["tax_district"],
            "last_supply_date": d["last_supply_date"],
            "warranty_date": d["warranty_date"],
            "contact_status": d["contact_status"],
            "second_contact": d["second_contact"],
            "second_contact_phone": d["second_contact_phone"],
            "billing_email": d["billing_email"],
            "other_email": d["other_email"],
            "creation_source": d["creation_source"],
            "first_visit": d["first_visit"],
            "last_visit": d["last_visit"],
        }

        pos = d["system_type"] or d["pos_software"] or None

        common = dict(
            business_name=name, city=city or None, state=state or None,
            zip=d["postal_code"] or None, phone=d["phone"] or None,
            email=d["email"] or None, contact_name=contact_name,
            pos_system=pos, status="customer", tier=tier, source="square_crm_export",
            is_customer=1, customer_since=d["first_visit"] or None,
            notes=d["contact_status"] or None,
            enrichment_data=json.dumps(enrichment, ensure_ascii=False),
        )

        lead_id = existing.get(key)
        if lead_id is not None:
            # update existing lead -> mark customer
            cur.execute("""
                UPDATE leads SET business_name=?, city=?, state=?, zip=?, phone=?,
                    email=?, contact_name=?, pos_system=?, status='customer', tier=?,
                    source='square_crm_export', is_customer=1, customer_since=?,
                    notes=?, enrichment_data=?, created_at=COALESCE(created_at,?)
                WHERE id=?
            """, (name, city or None, state or None, d["postal_code"] or None,
                  d["phone"] or None, d["email"] or None, contact_name, pos, tier,
                  d["first_visit"] or None, d["contact_status"] or None,
                  common["enrichment_data"], now, lead_id))
            updated += 1
        else:
            cur.execute("""
                INSERT OR IGNORE INTO leads (
                    business_name, city, state, zip, phone, email, contact_name,
                    pos_system, status, tier, source, is_customer, customer_since,
                    notes, enrichment_data, created_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, (name, city or None, state or None, d["postal_code"] or None,
                  d["phone"] or None, d["email"] or None, contact_name, pos,
                  "customer", tier, "square_crm_export", 1,
                  d["first_visit"] or None, d["contact_status"] or None,
                  common["enrichment_data"], now))
            inserted += 1

    con.commit()
    total_cust = cur.execute("SELECT COUNT(*) FROM leads WHERE is_customer=1").fetchone()[0]
    print(f"SYNC COMPLETE")
    print(f"  inserted new customer leads: {inserted}")
    print(f"  updated existing leads->customer: {updated}")
    print(f"  skipped (no name): {skipped}")
    print(f"  total is_customer=1 in leads: {total_cust}")
    con.close()

if __name__ == "__main__":
    main()
