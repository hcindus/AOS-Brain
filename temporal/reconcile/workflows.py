"""Reconciliation workflow — link shipments ↔ orders ↔ tracking, flag orphans."""
from datetime import timedelta
from temporalio import workflow

from activities import reconcile, notify, status_summary


@workflow.defn
class ReconcileWorkflow:
    @workflow.run
    async def run(self) -> dict:
        summary = await workflow.execute_activity(
            reconcile, start_to_close_timeout=timedelta(seconds=30),
        )
        status = await workflow.execute_activity(
            status_summary, start_to_close_timeout=timedelta(seconds=20),
        )
        msg = await workflow.execute_activity(
            notify, summary, start_to_close_timeout=timedelta(seconds=15),
        )
        return {"summary": summary, "status": status, "notify": msg}
