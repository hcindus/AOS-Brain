"""Register a daily agent-work schedule per agent (staggered so they don't all fire at once).

Agents come online on their cadence, resume tasks, go off — not all simultaneously.
"""
import asyncio, os
from temporalio.client import (
    Client, Schedule, ScheduleActionStartWorkflow, ScheduleSpec,
    ScheduleCalendarSpec, ScheduleRange,
)

SANDBOXES = "/root/.openclaw/workspace/aocros/agent_sandboxes"


def _agents():
    names = []
    if os.path.isdir(SANDBOXES):
        for n in sorted(os.listdir(SANDBOXES)):
            if os.path.isdir(os.path.join(SANDBOXES, n)):
                names.append(n)
    return names


async def main():
    host = os.environ.get("TEMPORAL_HOST", "localhost:7233")
    client = await Client.connect(host)

    agents = _agents()
    for i, agent in enumerate(agents):
        # stagger: 2 min apart, wrapping into the next hour
        hour = 9 + (i * 2) // 60
        minute = (i * 2) % 60
        sched = Schedule(
            action=ScheduleActionStartWorkflow(
                "AgentWorkWorkflow", args=[agent], id=f"agent-{agent}-wf",
                task_queue="agents-queue",
            ),
            spec=ScheduleSpec(calendars=[ScheduleCalendarSpec(
                hour=[ScheduleRange(hour)], minute=[ScheduleRange(minute)],
            )]),
        )
        await client.create_schedule(f"agent-{agent}", sched, trigger_immediately=False)

    print(f"✅ Registered {len(agents)} agent schedules (daily, staggered).")


if __name__ == "__main__":
    asyncio.run(main())
