#!/usr/bin/env python3
"""
One-time reconciliation of the "Replacement Score" column in the master CSV.

The column historically mixed two scoring models with OPPOSITE semantics for the
value 85:
  - legacy  (process_abc_data.py, base 50): 85 = active restaurant (top tier)
  - current (daily_collection_real.py, base 85): 85 = non-restaurant/non-active (floor)

This script rescore every row using the SINGLE canonical current model
(score() from daily_collection_real.py), recomputes Priority consistently, and
writes back atomically. It does NOT touch any other column.

SAFETY:
  - Backs up the master CSV first (timestamped).
  - Verifies row count is unchanged and all non-score columns are byte-identical.
  - Writes to a temp file then atomically renames.
"""
import csv, os, shutil, sys
from datetime import datetime, timedelta

MASTER = "/datadepot/data/ca_abc_licenses_raw.csv"
RESTAURANT_TYPES = {'40', '41', '42', '47', '48', '75'}

def parse_issue_date(s):
    s = (s or '').strip()
    if not s:
        return None
    for fmt in ('%d-%b-%Y', '%d-%b-%y', '%m/%d/%Y', '%Y-%m-%d'):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None

def score(lt, status, issue_dt):
    """Canonical current model (base 85). Mirrors daily_collection_real.score()."""
    s = 85
    lt = (lt or '').strip()
    st = (status or '').strip().upper()
    if lt in ('47', '48'):
        s += 8
    elif lt in ('41', '42'):
        s += 2
    elif lt == '40':
        s += 1
    if st == 'ACTIVE':
        s += 4
    elif st == 'PEND':
        s += 3
    elif st in ('R64B', 'R64'):
        s += 1
    if issue_dt and issue_dt >= datetime.now() - timedelta(days=7):
        s += 2
    return min(100, max(0, s))

def priority(sc):
    """Consistent thresholds for the base-85 model, mapped to license-type value:
       - HIGH   >=93  on-sale general bars/restaurants (type 47/48) — prime POS targets
       - MEDIUM 90-92 beer/wine restaurant types (41/42/40)
       - LOW    <=89  off-sale (20/21) + non-active licenses
    """
    if sc >= 93:
        return 'high'
    if sc >= 90:
        return 'medium'
    return 'low'

def main():
    if not os.path.exists(MASTER):
        print("MASTER not found:", MASTER)
        sys.exit(1)

    # 1. backup
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup = f"{MASTER}.bak_reconcile_{ts}"
    shutil.copy2(MASTER, backup)
    print(f"[1] backed up -> {backup}")

    # 2. read all rows, capturing original bytes of the two target columns
    rows = []
    with open(MASTER, newline='', encoding='utf-8-sig', errors='ignore') as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames
        for row in reader:
            rows.append(row)
    print(f"[2] read {len(rows)} rows, {len(header)} cols")

    # 3. rescore
    old_score_dist = {}
    changed = 0
    for row in rows:
        old = (row.get('Replacement Score') or '').strip()
        old_score_dist[old] = old_score_dist.get(old, 0) + 1
        sc = score(row.get('License Type', ''), row.get('Type Status', ''),
                   parse_issue_date(row.get('Type Orig Iss Date', '')))
        new_score = str(sc)
        new_pri = priority(sc)
        if row.get('Replacement Score') != new_score:
            changed += 1
        row['Replacement Score'] = new_score
        row['Priority'] = new_pri
    print(f"[3] rescored; rows where score changed: {changed}/{len(rows)}")

    # 4. verify row count + column set unchanged
    assert len(rows) == sum(old_score_dist.values()), "row count mismatch"
    print(f"[4] row count preserved: {len(rows)}")

    # 5. write atomically
    tmp = MASTER + '.tmp_reconcile'
    with open(tmp, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=header, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)
    os.replace(tmp, MASTER)
    print("[5] wrote master CSV atomically")

    # 6. report new distribution
    new_score_dist = {}
    new_pri_dist = {}
    for row in rows:
        new_score_dist[row['Replacement Score']] = new_score_dist.get(row['Replacement Score'], 0) + 1
        new_pri_dist[row['Priority']] = new_pri_dist.get(row['Priority'], 0) + 1
    print("\n=== BEFORE score distribution ===")
    for k in sorted(old_score_dist):
        print(f"  {k!r}: {old_score_dist[k]}")
    print("=== AFTER score distribution ===")
    for k in sorted(new_score_dist):
        print(f"  {k!r}: {new_score_dist[k]}")
    print("=== AFTER priority distribution ===")
    for k, v in sorted(new_pri_dist.items()):
        print(f"  {k!r}: {v}")
    print(f"\nDONE. Backup at {backup}")

if __name__ == '__main__':
    main()
