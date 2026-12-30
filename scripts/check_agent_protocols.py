#!/usr/bin/env python3
"""Scheduled CI script: probe AI-Agent protocol endpoints (llms.txt, AGENTS.md, math.txt) for drift or 404s."""

import sys
import urllib.request
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
PLATFORMS = yaml.safe_load((ROOT / "data/platforms.yaml").read_text(encoding="utf-8"))

HEADERS = {"User-Agent": "Awesome-Open-Problem-Lists-CI/1.0 (+https://github.com)"}

failures = []
checked = 0

for p in PLATFORMS:
    for proto_url in p.get("agent_access", {}).get("protocols", []):
        if "<" in proto_url or ">" in proto_url:
            continue
        checked += 1
        req = urllib.request.Request(proto_url, headers=HEADERS, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                if resp.status >= 400:
                    failures.append(f"{p['id']}: HTTP {resp.status} -> {proto_url}")
        except Exception as exc:
            failures.append(f"{p['id']}: {exc} -> {proto_url}")

print(f"Checked {checked} agent protocol endpoints.")
if failures:
    print("Protocol drift / unreachable endpoints detected:", file=sys.stderr)
    for f in failures:
        print(" -", f, file=sys.stderr)
    sys.exit(1)
print("All protocol endpoints reachable.")
