"""Reconciliation Temporal Worker."""
import asyncio, os
from concurrent.futures import ThreadPoolExecutor
from temporalio.client import Client
from temporalio.worker import Worker

from workflows import ReconcileWorkflow
from activities import reconcile, notify, status_summary


async def main():
    host = os.environ.get("TEMPORAL_HOST", "localhost:7233")
    client = await Client.connect(host)
    worker = Worker(
        client,
        task_queue="reconcile-queue",
        workflows=[ReconcileWorkflow],
        activities=[reconcile, notify, status_summary],
        activity_executor=ThreadPoolExecutor(max_workers=2),
    )
    print("🔁 Reconcile worker running (reconcile-queue).")
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
