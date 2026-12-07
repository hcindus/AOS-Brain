"""Management cadence workflow — one run = one cadence beat (daily/monthly/quarterly/annual)."""
from datetime import timedelta
from temporalio import workflow

from activities import daily_standup, monthly_review, quarterly_review, annual_planning


@workflow.defn
class CadenceWorkflow:
    @workflow.run
    async def run(self, beat: str) -> str:
        if beat == "daily":
            return await workflow.execute_activity(daily_standup, start_to_close_timeout=timedelta(seconds=30))
        if beat == "monthly":
            return await workflow.execute_activity(monthly_review, start_to_close_timeout=timedelta(seconds=30))
        if beat == "quarterly":
            return await workflow.execute_activity(quarterly_review, start_to_close_timeout=timedelta(seconds=30))
        return await workflow.execute_activity(annual_planning, start_to_close_timeout=timedelta(seconds=30))
