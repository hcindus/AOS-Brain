"""Scraper workflow — scrape new leads, then enrich them with the accelerator."""
from datetime import timedelta
from temporalio import workflow

from activities import run_scraper, enrich_new_leads


@workflow.defn
class ScraperWorkflow:
    @workflow.run
    async def run(self) -> dict:
        scraped = await workflow.execute_activity(
            run_scraper, start_to_close_timeout=timedelta(minutes=20),
        )
        enriched = await workflow.execute_activity(
            enrich_new_leads, 10, start_to_close_timeout=timedelta(minutes=5),
        )
        return {"scraped": scraped[:120], "enrichment": enriched}
