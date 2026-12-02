#!/usr/bin/env python3
"""
Merge clear duplicate customer records in psd_customer_master.

Strategy (per dedup group = same company+address+city):
  - canonical = highest lifetime_spend, then transaction_count, then Merge source
  - fold non-empty field values from dupes into canonical (fill gaps)
  - keep max(lifetime_spend) and max(transaction_count)
  - mark dupes via merged_into -> canonical square_customer_id (reversible soft-merge)
"""
import sqlite3
from collections import defaultdict
from datetime import datetime, timezone

DB = "/root/.openclaw/workspace/data/depot_chaos/unified.db"

# text columns to fold (fill canonical gap from dupe)
TEXT_COLS = [
    "reference_id","first_name","last_name","nickname","company_name","email","phone",
    "street1","street2","city","state","postal_code","birthday","memo","creation_source",
    "first_visit","last_visit","email_subscription_status","fax","contact_status",
    "second_contact","second_contact_phone","billing_email","other_email","system_type",
    "workstation","cloud_services","rhq","rhq_online","warranty_date",
    "credit_card_provider","merchant","pos_software","machine","version","license_number",
    "receipt_printer","cash_drawer","remote_kitchen_printer","scale","scale_model",
    "scanner","emv_device","last_supply_date","product1","product2","product3",
    "ribbon1","ribbon2","label_other","other_product","freight","tax_pct",
    "tax_district","warranty","blocked_online",
]
NUM_MAX_COLS = ["lifetime_spend", "transaction_count", "num_terminals"]

def main():
    con = sqlite3.connect(DB)
    cur = con.cursor()

    # add merge tracking columns if missing
    cols = [r[1] for r in cur.execute("PRAGMA table_info(psd_customer_master)")]
    if "merged_into" not in cols:
        cur.execute("ALTER TABLE psd_customer_master ADD COLUMN merged_into TEXT")
    if "merged_at" not in cols:
        cur.execute("ALTER TABLE psd_customer_master ADD COLUMN merged_at TEXT")
    con.commit()

    rows = list(cur.execute("SELECT * FROM psd_customer_master WHERE is_placeholder=0"))
    colnames = [d[0] for d in cur.description]
    idx = {c: i for i, c in enumerate(colnames)}

    groups = defaultdict(list)
    for r in rows:
        if r[idx["dedup_group_size"]] and r[idx["dedup_group_size"]] > 1:
            groups[r[idx["dedup_key"]]].append(r)

    def score(r):
        return (r[idx["lifetime_spend"]] or 0, r[idx["transaction_count"]] or 0,
                1 if r[idx["creation_source"]] == "Merge" else 0)

    merged_count = 0
    now = datetime.now(timezone.utc).isoformat()

    for dk, grp in groups.items():
        grp_sorted = sorted(grp, key=score, reverse=True)
        canon = grp_sorted[0]
        canon_id = canon[idx["id"]]
        canon_sqid = canon[idx["square_customer_id"]]
        canon_dict = dict(zip(colnames, canon))

        for dupe in grp_sorted[1:]:
            dupe_id = dupe[idx["id"]]
            dupe_sqid = dupe[idx["square_customer_id"]]
            dupe_dict = dict(zip(colnames, dupe))
            updates = {}

            # fold text gaps
            for c in TEXT_COLS:
                cv = canon_dict.get(c); dv = dupe_dict.get(c)
                if (cv is None or str(cv).strip() == "") and dv is not None and str(dv).strip() != "":
                    updates[c] = dv

            # max numeric
            for c in NUM_MAX_COLS:
                cv = canon_dict.get(c); dv = dupe_dict.get(c)
                if dv is not None and (cv is None or dv > cv):
                    updates[c] = dv

            if updates:
                setclause = ", ".join(f"{k}=?" for k in updates)
                cur.execute(f"UPDATE psd_customer_master SET {setclause} WHERE id=?",
                            list(updates.values()) + [canon_id])

            # mark dupe merged
            cur.execute("UPDATE psd_customer_master SET merged_into=?, merged_at=? WHERE id=?",
                        (canon_sqid, now, dupe_id))
            merged_count += 1

    con.commit()
    remaining = cur.execute("SELECT COUNT(*) FROM psd_customer_master WHERE is_placeholder=0 AND merged_into IS NULL").fetchone()[0]
    merged = cur.execute("SELECT COUNT(*) FROM psd_customer_master WHERE merged_into IS NOT NULL").fetchone()[0]
    print(f"MERGED {merged_count} duplicate rows")
    print(f"  remaining canonical (unmerged, non-placeholder): {remaining}")
    print(f"  rows marked merged_into: {merged}")
    con.close()

if __name__ == "__main__":
    main()
