"""Register the Mylsixs email intake Temporal Schedule (runs every 60s).

Usage: python3 schedule.py   (idempotent — upserts the schedule)
"""
import asyncio, os
from datetime import timedelta
from temporalio.client import (
    Client, Schedule, ScheduleActionStartWorkflow, ScheduleSpec, ScheduleIntervalSpec,
)

SCHEDULE_ID = "mylsixs-email-intake"


async def main():
    host = os.environ.get("TEMPORAL_HOST", "localhost:7233")
    client = await Client.connect(host)

    schedule = Schedule(
        action=ScheduleActionStartWorkflow(
            "EmailIntakeWorkflow", id=f"{SCHEDULE_ID}-wf", task_queue="mail-queue",
        ),
        spec=ScheduleSpec(intervals=[ScheduleIntervalSpec(every=timedelta(seconds=60))]),
    )
    await client.create_schedule(SCHEDULE_ID, schedule, trigger_immediately=False)
    print(f"✅ Mylsixs email intake schedule '{SCHEDULE_ID}' registered (every 60s).")


if __name__ == "__main__":
    asyncio.run(main())
