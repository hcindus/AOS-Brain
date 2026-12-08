"""Scraper activities — run the lead scraper, then enrich new leads with the
geo + email accelerator (resolve_city + search_email), and save/close."""
import json
import os
import subprocess
import sqlite3
import sys
from datetime import datetime, timezone

BASE = "/root/.openclaw/workspace"
LIVE_DB = f"{BASE}/data/depot_chaos/unified.db"

from temporalio import activity

# reuse the enrichment helpers from the agents module (avoid name collision)
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("agent_activities", f"{BASE}/temporal/agents/activities.py")
_agent_activities = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_agent_activities)
resolve_city = _agent_activities.resolve_city
search_email = _agent_activities.search_email
save_enrichment = _agent_activities.save_enrichment


@activity.defn
def run_scraper() -> str:
    """Run the daily lead scraper (wrapper: scraper + yelp enrichment)."""
    try:
        r = subprocess.run(["bash", f"{BASE}/scripts/daily_lead_scraper_wrapper.sh"],
                           capture_output=True, text=True, timeout=900)
        return (r.stdout or r.stderr or "scraper ran")[-300:]
    except Exception as e:
        return f"scraper error: {type(e).__name__}"


@activity.defn
def enrich_new_leads(batch: int = 10) -> str:
    """Enrich flagged leads (missing email) with the geo + email accelerator."""
    con = sqlite3.connect(LIVE_DB, timeout=30)
    con.row_factory = sqlite3.Row
    rows = con.execute(
        "SELECT id, business_name, city, state, zip, phone FROM leads "
        "WHERE enrichment_status='needs_enrichment' AND (email IS NULL OR email='') "
        "AND deleted=0 LIMIT ?", (batch,)).fetchall()
    con.close()

    enriched = 0
    for r in rows:
        city = r["city"] or resolve_city({"zip": r["zip"], "phone": r["phone"]})
        res = search_email(r["business_name"], city, r["state"] or "")
        emails = res.get("emails") or []
        if emails:
            ig = (res.get("instagram") or [""])[0]
            tt = (res.get("tiktok") or [""])[0]
            save_enrichment(r["id"], emails[0], ig, tt)
            enriched += 1
    return f"enriched {enriched}/{len(rows)} leads (email+social saved, transactions closed)"
