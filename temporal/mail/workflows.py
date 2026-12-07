"""Mylsixs email intake workflow — one run = fetch + classify + route all new mail.
Order emails are additionally auto-processed (parse → internal-only invoice)."""
from datetime import timedelta
from temporalio import workflow

from activities import fetch_new_emails, classify_and_route, process_order


@workflow.defn
class EmailIntakeWorkflow:
    @workflow.run
    async def run(self) -> dict:
        emails = await workflow.execute_activity(
            fetch_new_emails, start_to_close_timeout=timedelta(seconds=60),
        )
        routed = {"miles": 0, "captain": 0, "discard": 0, "total": len(emails), "orders": 0}
        for e in emails:
            r = await workflow.execute_activity(
                classify_and_route, e, start_to_close_timeout=timedelta(seconds=30),
            )
            dest = r.get("destination", "discard")
            routed[dest] = routed.get(dest, 0) + 1
            # Orders → the desk processes them (internal-only invoice).
            if dest == "miles" and r.get("category") == "order":
                await workflow.execute_activity(
                    process_order, e, start_to_close_timeout=timedelta(seconds=30),
                )
                routed["orders"] = routed.get("orders", 0) + 1
        return routed

