"""Register the scraper schedule (daily at 06:00 UTC)."""
import asyncio, os
from temporalio.client import (
    Client, Schedule, ScheduleActionStartWorkflow, ScheduleSpec, ScheduleCalendarSpec, ScheduleRange,
)


async def main():
    host = os.environ.get("TEMPORAL_HOST", "localhost:7233")
    client = await Client.connect(host)
    sched = Schedule(
        action=ScheduleActionStartWorkflow(
            "ScraperWorkflow", id="scraper-daily-wf", task_queue="scraper-queue",
        ),
        spec=ScheduleSpec(calendars=[ScheduleCalendarSpec(
            hour=[ScheduleRange(6)], minute=[ScheduleRange(0)],
        )]),
    )
    await client.create_schedule("scraper-daily", sched, trigger_immediately=False)
    print("✅ Scraper schedule registered (daily 06:00 UTC).")


if __name__ == "__main__":
    asyncio.run(main())
