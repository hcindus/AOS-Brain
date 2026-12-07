"""Management cadence Temporal Worker (Jordan + Patricia rhythm)."""
import asyncio, os
from concurrent.futures import ThreadPoolExecutor
from temporalio.client import Client
from temporalio.worker import Worker

from workflows import CadenceWorkflow
from activities import daily_standup, monthly_review, quarterly_review, annual_planning


async def main():
    host = os.environ.get("TEMPORAL_HOST", "localhost:7233")
    client = await Client.connect(host)
    worker = Worker(
        client,
        task_queue="cadence-queue",
        workflows=[CadenceWorkflow],
        activities=[daily_standup, monthly_review, quarterly_review, annual_planning],
        activity_executor=ThreadPoolExecutor(max_workers=4),
    )
    print("🗓️ Cadence worker running (cadence-queue).")
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
