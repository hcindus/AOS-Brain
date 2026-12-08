"""Mylsixs email intake workflow — one run = fetch + classify + route all new mail.

Order emails → auto-processed (parse → invoice). Shipment notifications → ticket +
tracking. Every inbound email is transcribed to the wiki log."""
from datetime import timedelta
from temporalio import workflow

from activities import (fetch_new_emails, classify_and_route, process_order,
                        process_shipment, transcribe_to_wiki, mark_processed)


@workflow.defn
class EmailIntakeWorkflow:
    @workflow.run
    async def run(self) -> dict:
        emails = await workflow.execute_activity(
            fetch_new_emails, start_to_close_timeout=timedelta(seconds=60),
        )
        routed = {"miles": 0, "captain": 0, "discard": 0, "total": len(emails),
                  "orders": 0, "shipments": 0}
        for e in emails:
            r = await workflow.execute_activity(
                classify_and_route, e, start_to_close_timeout=timedelta(seconds=30),
            )
            dest = r.get("destination", "discard")
            cat = r.get("category", "")
            routed[dest] = routed.get(dest, 0) + 1

            if dest == "miles":
                if cat == "order":
                    await workflow.execute_activity(
                        process_order, e, start_to_close_timeout=timedelta(seconds=30))
                    routed["orders"] += 1
                elif cat == "shipment":
                    await workflow.execute_activity(
                        process_shipment, e, start_to_close_timeout=timedelta(seconds=30))
                    routed["shipments"] += 1
                # transcribe order/question/shipment/vendor/unknown to the wiki log
                await workflow.execute_activity(
                    transcribe_to_wiki, e, start_to_close_timeout=timedelta(seconds=15))
            # mark 'seen' only AFTER successful processing (so failed runs retry cleanly)
            if dest != "discard":
                await workflow.execute_activity(
                    mark_processed, e, start_to_close_timeout=timedelta(seconds=15))
        return routed
