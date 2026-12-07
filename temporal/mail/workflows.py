"""Mylsixs email intake workflow — one run = fetch + classify + route all new mail."""
from datetime import timedelta
from temporalio import workflow

from activities import fetch_new_emails, classify_and_route


@workflow.defn
class EmailIntakeWorkflow:
    @workflow.run
    async def run(self) -> dict:
        emails = await workflow.execute_activity(
            fetch_new_emails, start_to_close_timeout=timedelta(seconds=60),
        )
        routed = {"miles": 0, "captain": 0, "discard": 0, "total": len(emails)}
        for e in emails:
            r = await workflow.execute_activity(
                classify_and_route, e, start_to_close_timeout=timedelta(seconds=30),
            )
            dest = r.get("destination", "discard")
            routed[dest] = routed.get(dest, 0) + 1
        return routed
