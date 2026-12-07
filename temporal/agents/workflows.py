"""Agent work workflow — "show up → work through tasks → clock out".

Tasks are split through the day: the workflow sleeps between tasks so a multi-task
agent doesn't dump everything at once. Agents don't need to be active simultaneously —
each runs its own workflow when its schedule fires.
"""
from datetime import timedelta
from temporalio import workflow

from activities import show_up, get_tasks, work_task, clock_out

TASK_GAP = timedelta(hours=2)  # split tasks through the day


@workflow.defn
class AgentWorkWorkflow:
    @workflow.run
    async def run(self, agent: str) -> dict:
        await workflow.execute_activity(show_up, agent, start_to_close_timeout=timedelta(seconds=30))
        tasks = await workflow.execute_activity(get_tasks, agent, start_to_close_timeout=timedelta(seconds=30))
        done = 0
        for i, task in enumerate(tasks):
            if i > 0:
                await workflow.sleep(TASK_GAP)
            await workflow.execute_activity(work_task, (agent, task), start_to_close_timeout=timedelta(seconds=60))
            done += 1
        await workflow.execute_activity(clock_out, agent, start_to_close_timeout=timedelta(seconds=30))
        return {"agent": agent, "tasks": done}
