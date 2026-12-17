"""Temporal org worker — registers the OrgHeartbeatWorkflow on the org-queue."""
import asyncio, os
from temporalio.client import Client
from temporalio.worker import Worker

from workflows import OrgHeartbeatWorkflow


async def main():
    host = os.environ.get("TEMPORAL_HOST", "localhost:7233")
    client = await Client.connect(host)
    worker = Worker(
        client,
        task_queue="org-queue",
        workflows=[OrgHeartbeatWorkflow],
    )
    print(f"🧭 Org heartbeat worker running (org-queue @ {host}).")
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
