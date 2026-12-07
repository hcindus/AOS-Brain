"""Register cadence schedules: daily standup, monthly/quarterly/annual reviews."""
import asyncio, os
from temporalio.client import (
    Client, Schedule, ScheduleActionStartWorkflow, ScheduleSpec,
    ScheduleCalendarSpec, ScheduleRange,
)


async def main():
    host = os.environ.get("TEMPORAL_HOST", "localhost:7233")
    client = await Client.connect(host)

    schedules = {
        "cadence-daily": ("daily", [ScheduleCalendarSpec(hour=[ScheduleRange(9)], minute=[ScheduleRange(0)])]),
        "cadence-monthly": ("monthly", [ScheduleCalendarSpec(day_of_month=[ScheduleRange(1)], hour=[ScheduleRange(9)], minute=[ScheduleRange(0)])]),
        "cadence-quarterly": ("quarterly", [ScheduleCalendarSpec(month=[ScheduleRange(1), ScheduleRange(4), ScheduleRange(7), ScheduleRange(10)], day_of_month=[ScheduleRange(1)], hour=[ScheduleRange(9)], minute=[ScheduleRange(0)])]),
        "cadence-annual": ("annual", [ScheduleCalendarSpec(month=[ScheduleRange(1)], day_of_month=[ScheduleRange(1)], hour=[ScheduleRange(9)], minute=[ScheduleRange(0)])]),
    }

    for sid, (beat, calendars) in schedules.items():
        sched = Schedule(
            action=ScheduleActionStartWorkflow(
                "CadenceWorkflow", args=[beat], id=f"{sid}-wf", task_queue="cadence-queue",
            ),
            spec=ScheduleSpec(calendars=calendars),
        )
        await client.create_schedule(sid, sched, trigger_immediately=False)
        print(f"✅ {sid} (beat={beat}) registered")

    print("Done.")


if __name__ == "__main__":
    asyncio.run(main())
