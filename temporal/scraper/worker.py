"""Scraper Temporal Worker — runs the scrape + enrich workflow."""
import asyncio, os
from concurrent.futures import ThreadPoolExecutor
from temporalio.client import Client
from temporalio.worker import Worker

from workflows import ScraperWorkflow
from activities import run_scraper, enrich_new_leads


async def main():
    host = os.environ.get("TEMPORAL_HOST", "localhost:7233")
    client = await Client.connect(host)
    worker = Worker(
        client,
        task_queue="scraper-queue",
        workflows=[ScraperWorkflow],
        activities=[run_scraper, enrich_new_leads],
        activity_executor=ThreadPoolExecutor(max_workers=4),
    )
    print("🕷️ Scraper worker running (scraper-queue).")
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
