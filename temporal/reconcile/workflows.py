"""Reconciliation workflow — link shipments ↔ orders ↔ tracking, flag orphans."""
from datetime import timedelta
from temporalio import workflow

from activities import reconcile, notify


@workflow.defn
class ReconcileWorkflow:
    @workflow.run
    async def run(self) -> dict:
        summary = await workflow.execute_activity(
            reconcile, start_to_close_timeout=timedelta(seconds=30),
        )
        msg = await workflow.execute_activity(
            notify, summary, start_to_close_timeout=timedelta(seconds=15),
        )
        return {"summary": summary, "notify": msg}
