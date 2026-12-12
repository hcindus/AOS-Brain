#!/usr/bin/env python3
"""enrich_direct_search.py — Direct contact enrichment per Captain's spec.

Pattern: for each business, run two searches and pull contact info straight
out of the result snippets (no website-scrape round-trip needed):
  1.  "{name}" {city} {state} phone   -> phone number
  2.  "{name}" {city} {state} email   -> email address

Free (DuckDuckGo via `ddgs`, no API key). Writes only to the `vendors` table.

Usage:
  python3 scripts/enrich_direct_search.py --limit 10          # pilot
  python3 scripts/enrich_direct_search.py --limit 0 --state CA # full CA pass
"""
import re, sys, time, sqlite3, random, argparse, json

try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS

DB = "/root/.openclaw/workspace/DepotChaos/depot_chaos.db"

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:\+?1[\s.\-]?)?\(?([2-9]\d{2})\)?[\s.\-]?(\d{3})[\s.\-]?(\d{4})")
BAD_EMAIL = re.compile(
    r"(example\.|sentry|wixpress|@2x|\.png|\.jpg|\.jpeg|\.gif|\.webp|\.svg|\.css|\.js$|"
    r"godaddy|squarespace|wix|domain|yourdomain|email@|user@|name@|no-?reply|"
    r"@schema\.org|@w3\.org|@facebook|@instagram|@google|cloudflare|wordpress|"
    r"\.png|\.jpg|\.jpeg|\.webp|\.svg|sentry\.io|\.example)", re.I)


def norm_phone(m):
    return f"({m.group(1)}) {m.group(2)}-{m.group(3)}"


def is_good_email(e):
    if BAD_EMAIL.search(e):
        return False
    if len(e) > 60 or e.count("@") != 1:
        return False
    local, dom = e.split("@")
    if len(local) < 2 or "." not in dom:
        return False
    return True


def search(q, max_results=6):
    try:
        with DDGS() as d:
            return list(d.text(q, max_results=max_results))
    except Exception as e:
        print(f"    [search error] {e}", flush=True)
        return []


def find_phone(name, city, state):
    q = f'"{name}" {city} {state} phone'
    phones = []
    for r in search(q):
        blob = " ".join([r.get("title", ""), r.get("body", "")])
        for m in PHONE_RE.finditer(blob):
            p = norm_phone(m)
            if p not in phones:
                phones.append(p)
        # also mailto / tel hrefs
        href = r.get("href") or r.get("url") or ""
        if href.startswith("tel:"):
            pass
    return phones


def find_email(name, city, state):
    q = f'"{name}" {city} {state} email'
    emails = []
    for r in search(q):
        blob = " ".join([r.get("title", ""), r.get("body", "")])
        for e in EMAIL_RE.findall(blob):
            e = e.strip(".,;:()").lower()
            if is_good_email(e) and e not in emails:
                emails.append(e)
        # mailto hrefs
        href = r.get("href") or r.get("url") or ""
        for m in re.findall(r"mailto:([^\"'?>\s]+)", href, re.I):
            m = m.strip().lower()
            if is_good_email(m) and m not in emails:
                emails.append(m)
    return emails


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=10, help="0 = no limit")
    ap.add_argument("--state", default="CA")
    ap.add_argument("--city", default=None)
    ap.add_argument("--need", default="any", choices=["any", "phone", "email"])
    args = ap.parse_args()

    con = sqlite3.connect(DB, timeout=30)
    con.execute("PRAGMA busy_timeout=30000")

    where = ["data_class='real'"]
    params = []
    if args.need == "phone":
        where.append("(phone IS NULL OR phone='')")
    elif args.need == "email":
        where.append("(email IS NULL OR email='')")
    else:
        where.append("(phone IS NULL OR phone='' OR email IS NULL OR email='')")
    if args.state:
        where.append("state=?")
        params.append(args.state)
    if args.city:
        where.append("city=?")
        params.append(args.city)

    q = f"SELECT id,name,city,state,phone,email FROM vendors WHERE {' AND '.join(where)} ORDER BY city ASC, name ASC"
    if args.limit > 0:
        q += " LIMIT ?"
        params.append(args.limit)
    rows = con.execute(q, params).fetchall()
    print(f"[start] candidates={len(rows)}", flush=True)

    stats = {"processed": 0, "phone": 0, "email": 0, "no_hit": 0}
    for i, (vid, name, city, state, phone, email) in enumerate(rows, 1):
        stats["processed"] += 1
        print(f"[{i}/{len(rows)}] {name} — {city}, {state}", flush=True)

        new_phone, new_email = None, None
        if not phone:
            phones = find_phone(name, city, state)
            if phones:
                new_phone = phones[0]
                stats["phone"] += 1
        if not email:
            emails = find_email(name, city, state)
            if emails:
                new_email = emails[0]
                stats["email"] += 1

        if new_phone or new_email:
            upd, p = [], []
            if new_phone:
                upd.append("phone=?")
                p.append(new_phone)
            if new_email:
                upd.append("email=?")
                p.append(new_email)
            p.append(vid)
            con.execute(f"UPDATE vendors SET {', '.join(upd)} WHERE id=?", p)
            con.commit()
            print(f"    phone={new_phone} email={new_email}", flush=True)
        else:
            stats["no_hit"] += 1
            print("    (no contact found)", flush=True)

        time.sleep(2 + random.random() * 2)

    print("STATS", json.dumps(stats), flush=True)
    con.close()


if __name__ == "__main__":
    main()
