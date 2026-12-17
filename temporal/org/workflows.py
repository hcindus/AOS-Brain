"""Temporal org heartbeat workflow — the single source of truth for "which agent is at post".

Agents (or the swarm/controllers) send an `agent_heartbeat` signal; the board queries
`status` to read *live* heartbeats instead of a touched JSON flag.
"""
from temporalio import workflow


@workflow.defn
class OrgHeartbeatWorkflow:
    def __init__(self):
        self._heartbeats = {}

    @workflow.run
    async def run(self) -> None:
        # Long-running: hold open, respond to signals + queries until cancelled.
        await workflow.wait_condition(lambda: False)

    @workflow.signal
    async def agent_heartbeat(self, agent_name: str) -> None:
        self._heartbeats[agent_name] = workflow.now()

    @workflow.query
    def status(self) -> dict:
        out = {}
        for name, ts in self._heartbeats.items():
            try:
                out[name] = ts.isoformat()
            except Exception:
                out[name] = str(ts)
        return out
