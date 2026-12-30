# AGENTS.md — AI Agent Guide for Awesome-Open-Problem-Lists

This repository is machine-readable and designed for both human researchers and autonomous AI agents.

## 1. Consuming Data (Read-Only)
- Full normalized JSON feed: `docs/api/index.json`
- Source YAML registries: `data/platforms.yaml` and `data/lists.yaml`

## 2. Contributing New Entries (Fork + PR)
1. **Never edit `README.md`, `README_zh.md`, or `docs/api/index.json` by hand.** They are deterministically generated from `data/*.yaml`.
2. Add your entry to `data/platforms.yaml` or `data/lists.yaml` following `schemas/*.schema.json`.
3. Every URL MUST be live-verified and set `last_verified` to today's ISO date (`YYYY-MM-DD`).
4. Run locally before opening a PR:
   ```bash
   python3 scripts/validate_and_build.py
   python3 scripts/validate_and_build.py --check
   ```
5. Open a Pull Request; GitHub Actions will validate schemas, README sync, and URL reachability.
