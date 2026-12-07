"""Agent work workflow — "show up → work through tasks → clock out".

Tasks are split through the day: the workflow sleeps between tasks so a multi-task
agent doesn't dump everything at once. Agents don't need to be active simultaneously —
each runs its own workflow when its schedule fires.
"""
from datetime import timedelta
from temporalio import workflow

from activities import show_up, get_tasks, work_task, clock_out

DEFAULT_WINDOW_SECONDS = 24 * 3600  # spread a day's work


@workflow.defn
class AgentWorkWorkflow:
    @workflow.run
    async def run(self, agent: str, window_seconds: int = DEFAULT_WINDOW_SECONDS) -> dict:
        await workflow.execute_activity(show_up, agent, start_to_close_timeout=timedelta(seconds=30))
        tasks = await workflow.execute_activity(get_tasks, agent, start_to_close_timeout=timedelta(seconds=30))
        # split the window across tasks: 2 tasks over 24h → 12h apart
        n = max(1, len(tasks))
        gap = timedelta(seconds=window_seconds // n)
        done = 0
        for i, task in enumerate(tasks):
            if i > 0:
                await workflow.sleep(gap)
            await workflow.execute_activity(work_task, args=[agent, task], start_to_close_timeout=timedelta(seconds=60))
            done += 1
        await workflow.execute_activity(clock_out, agent, start_to_close_timeout=timedelta(seconds=30))
        return {"agent": agent, "tasks": done}
