"""Register the reconciliation schedule — every 8 hours (00:00 / 08:00 / 16:00 UTC)."""
import asyncio, os
from temporalio.client import (
    Client, Schedule, ScheduleActionStartWorkflow, ScheduleSpec,
    ScheduleCalendarSpec, ScheduleRange,
)


async def main():
    host = os.environ.get("TEMPORAL_HOST", "localhost:7233")
    client = await Client.connect(host)
    sched = Schedule(
        action=ScheduleActionStartWorkflow(
            "ReconcileWorkflow", id="reconcile-wf", task_queue="reconcile-queue",
        ),
        spec=ScheduleSpec(calendars=[ScheduleCalendarSpec(
            hour=[ScheduleRange(0), ScheduleRange(8), ScheduleRange(16)],
            minute=[ScheduleRange(0)],
        )]),
    )
    await client.create_schedule("reconcile-every-8h", sched, trigger_immediately=False)
    print("✅ Reconciliation schedule registered (every 8h: 00:00/08:00/16:00 UTC).")


if __name__ == "__main__":
    asyncio.run(main())
