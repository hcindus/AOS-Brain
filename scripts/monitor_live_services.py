#!/usr/bin/env python3
"""Live-services watchdog — checks the PSD live stack + board. Exits 1 on fault."""
import subprocess, sys, urllib.request

SERVICES = ["agent-status-api", "psd-paymaster", "agent-work-worker",
            "mylsixs-mail-worker", "mylsixs-cadence-worker"]
BOARD = "http://127.0.0.1:8904/api/agent-status"

problems = []
for s in SERVICES:
    r = subprocess.run(["systemctl", "is-active", s], capture_output=True, text=True)
    if r.stdout.strip() != "active":
        problems.append(f"{s}={r.stdout.strip() or 'inactive'}")
try:
    urllib.request.urlopen(BOARD, timeout=10)
except Exception as e:
    problems.append(f"board={type(e).__name__}")

if problems:
    print("FAULTS: " + "; ".join(problems))
    sys.exit(1)
print("ALL_OK")
