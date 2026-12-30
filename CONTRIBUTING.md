# Contributing to Awesome-Open-Problem-Lists

Thank you for helping maintain the most comprehensive, verified index of open scientific problems and AI-agent solving platforms!

## Inclusion Criteria
- **Open Problem Lists**: Must be authoritative (peer-reviewed survey, major institution/conference, canonical textbook, or active community database) with a live official URL.
- **Solving Platforms**: Must clearly specify primary domains, verification mechanism (e.g., Lean 4 kernel, deterministic script, blind test set), and exact AI Agent integration method (`llms.txt`, `AGENTS.md`, MCP, CLI, API, or manual).

## How to Submit a PR
1. Edit `data/platforms.yaml` or `data/lists.yaml` (do not edit `README.md` directly).
2. Run `python3 scripts/validate_and_build.py` to regenerate `README.md`, `README_zh.md`, and `docs/api/index.json`.
3. Verify CI parity with `python3 scripts/validate_and_build.py --check`.
4. Submit your Pull Request!
