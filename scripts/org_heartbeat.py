#!/usr/bin/env python3
"""Send agent heartbeats to the Temporal org workflow (a real Temporal signal,
not a touched JSON flag).

Usage:
  python3 org_heartbeat.py            # heartbeat all agents
  python3 org_heartbeat.py <name>...  # heartbeat named agents
  python3 org_heartbeat.py --status   # query the live heartbeat map
"""
import asyncio, os, sys

WORKFLOW_ID = "org-heartbeat"


def _agents():
    d = "/root/.openclaw/workspace/aocros/agent_sandboxes"
    if os.path.isdir(d):
        return sorted(n for n in os.listdir(d) if os.path.isdir(os.path.join(d, n)))
    return []


async def main():
    from temporalio.client import Client
    host = os.environ.get("TEMPORAL_HOST", "localhost:7233")
    client = await Client.connect(host)
    handle = client.get_workflow_handle(WORKFLOW_ID)
    try:
        await handle.describe()
    except Exception:
        handle = await client.start_workflow(
            "OrgHeartbeatWorkflow", id=WORKFLOW_ID, task_queue="org-queue"
        )

    if "--status" in sys.argv:
        st = await handle.query("status")
        print(f"live Temporal heartbeats: {len(st)} agents")
        for name, ts in sorted(st.items()):
            print(f"  {name}: {ts}")
        return

    names = [a for a in sys.argv[1:] if not a.startswith("--")] or _agents()
    for a in names:
        await handle.signal("agent_heartbeat", a)
    print(f"✅ sent {len(names)} heartbeats to Temporal org workflow ({WORKFLOW_ID})")


if __name__ == "__main__":
    asyncio.run(main())
