"""Mylsixs Mail Clerk Temporal Worker — runs the email intake workflow."""
import asyncio, os
from concurrent.futures import ThreadPoolExecutor
from temporalio.client import Client
from temporalio.worker import Worker

from workflows import EmailIntakeWorkflow
from activities import (fetch_new_emails, classify_and_route, process_order,
                        process_shipment, transcribe_to_wiki, mark_processed)


async def main():
    host = os.environ.get("TEMPORAL_HOST", "localhost:7233")
    print(f"🔌 Mylsixs connecting to Temporal at {host}...")
    client = await Client.connect(host)
    print("✅ Connected")
    worker = Worker(
        client,
        task_queue="mail-queue",
        workflows=[EmailIntakeWorkflow],
        activities=[fetch_new_emails, classify_and_route, process_order,
                    process_shipment, transcribe_to_wiki, mark_processed],
        activity_executor=ThreadPoolExecutor(max_workers=8),  # sync activities (IMAP/HTTP)
    )
    print("📧 Mylsixs mail worker running (mail-queue).")
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
