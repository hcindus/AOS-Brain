#!/usr/bin/env python3
"""Agent swarm activator — wake/rest agents and reflect their true state on the board.

States:
  active      = "at post" (connected + idle-ready) → green
  working     = mid-task → amber
  dormant     = "at rest" (resting by design) → neutral
  needs_help  = problem agent → red "NEEDS HELP"

Usage:
  python3 agent_swarm.py wake [names...]   # wake named agents (or all)
  python3 agent_swarm.py rest [names...]   # rest named agents (or all)
  python3 agent_swarm.py help <name>       # flag an agent NEEDS HELP
  python3 agent_swarm.py status            # show swarm state
"""
import json, os, sys
from datetime import datetime, timezone
from collections import Counter

BASE = "/root/.openclaw/workspace"
SANDBOXES = f"{BASE}/aocros/agent_sandboxes"
STATUS = f"{BASE}/data/agent_status.json"


def agents():
    if os.path.isdir(SANDBOXES):
        return sorted(n for n in os.listdir(SANDBOXES) if os.path.isdir(os.path.join(SANDBOXES, n)))
    return []


def load_status():
    try:
        return json.load(open(STATUS))
    except Exception:
        return {}


def save_status(st):
    json.dump(st, open(STATUS, "w"), indent=2)


def _touch(a):
    hb = os.path.join(SANDBOXES, a, ".heartbeat_trigger")
    try:
        open(hb, "a").close()
        os.utime(hb, None)
    except Exception:
        pass


def wake(names):
    st = load_status()
    targets = names or agents()
    now = datetime.now(timezone.utc).isoformat()
    for a in targets:
        st.setdefault(a, {})
        st[a]["state"] = "active"
        st[a]["dormant_reason"] = ""
        st[a]["last_activity"] = now
        _touch(a)
    save_status(st)
    print(f"✅ woke {len(targets)} agents → active (at post)")


def rest(names):
    st = load_status()
    targets = names or agents()
    for a in targets:
        st.setdefault(a, {})
        st[a]["state"] = "dormant"
        st[a]["dormant_reason"] = "at rest"
        st[a]["current_task"] = ""
    save_status(st)
    print(f"😴 rested {len(targets)} agents → dormant (at rest)")


def needs_help(name, reason="needs attention"):
    st = load_status()
    st.setdefault(name, {})
    st[name]["state"] = "needs_help"
    st[name]["dormant_reason"] = f"NEEDS HELP — {reason}"
    st[name]["current_task"] = "NEEDS HELP"
    save_status(st)
    print(f"🔴 flagged {name} → NEEDS HELP ({reason})")


def status():
    st = load_status()
    c = Counter(s.get("state", "offline") for s in st.values())
    print("swarm:", dict(c), f"({len(st)} agents)")
    for a in agents():
        s = st.get(a, {})
        if s.get("state") == "needs_help":
            print(f"  🔴 {a}: {s.get('dormant_reason','NEEDS HELP')}")
    offline = [a for a in agents() if st.get(a, {}).get("state") == "offline"]
    if offline:
        print(f"  ⚪ {len(offline)} still 'offline' (never activated): {', '.join(offline[:8])}{'...' if len(offline)>8 else ''}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    args = sys.argv[2:]
    if cmd == "wake":
        wake(args)
    elif cmd == "rest":
        rest(args)
    elif cmd == "help":
        needs_help(args[0], args[1] if len(args) > 1 else "needs attention")
    else:
        status()
