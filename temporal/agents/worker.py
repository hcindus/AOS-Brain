"""Agent work Temporal Worker — the reusable "show up → work → clock out" loop."""
import asyncio, os
from concurrent.futures import ThreadPoolExecutor
from temporalio.client import Client
from temporalio.worker import Worker

from workflows import AgentWorkWorkflow
from activities import show_up, get_tasks, work_task, clock_out


async def main():
    host = os.environ.get("TEMPORAL_HOST", "localhost:7233")
    client = await Client.connect(host)
    worker = Worker(
        client,
        task_queue="agents-queue",
        workflows=[AgentWorkWorkflow],
        activities=[show_up, get_tasks, work_task, clock_out],
        activity_executor=ThreadPoolExecutor(max_workers=16),
    )
    print("🤖 Agent-work worker running (agents-queue).")
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
