#!/usr/bin/env python3
"""Validate YAML registries against JSON Schema and deterministically generate README.md, README_zh.md, and docs/api/index.json."""

import argparse
import json
import sys
from pathlib import Path
import yaml

try:
    import jsonschema
    HAS_JSONSCHEMA = True
except ImportError:
    HAS_JSONSCHEMA = False

ROOT = Path(__file__).resolve().parent.parent
PLATFORMS_YAML = ROOT / "data/platforms.yaml"
LISTS_YAML = ROOT / "data/lists.yaml"
PLATFORMS_SCHEMA = ROOT / "schemas/platforms.schema.json"
LISTS_SCHEMA = ROOT / "schemas/lists.schema.json"

CAT_LABELS_EN = {
    "ai-agent-native": "1.1 AI-Agent Native & Git-Native Solving Platforms",
    "formal-verification-hub": "1.2 Formal Verification Hubs & Proof-Assistant MCP Tooling",
    "benchmark-and-record": "1.3 Computational Record-Breaking & Scientific Benchmarks",
    "crowdsourced-and-bounty": "1.4 Crowdsourced, Bounty & Forecasting Platforms",
}

CAT_LABELS_ZH = {
    "ai-agent-native": "1.1 AI-Agent 原生与 Git 原生求解平台（2025–2026）",
    "formal-verification-hub": "1.2 形式化验证协作中心与证明助手 MCP 工具链",
    "benchmark-and-record": "1.3 计算纪录刷新与科研基准评测平台",
    "crowdsourced-and-bounty": "1.4 众包协作、悬赏竞赛与预测平台",
}

DISC_LABELS_EN = {
    "meta": "2.1 Cross-Disciplinary Meta-Lists & Gap Maps",
    "mathematics": "2.2 Mathematics & Statistics",
    "computer-science": "2.3 Computer Science, AI & Information Theory",
    "physics-astronomy": "2.4 Physics, Astronomy & Cosmology",
    "bio-med-chem": "2.5 Biology, Medicine, Neuroscience & Chemistry",
    "earth-engineering": "2.6 Earth Sciences, Climate, Ecology & Engineering",
    "social-humanities": "2.7 Economics, Social Sciences, Philosophy, Linguistics & Governance",
}

DISC_LABELS_ZH = {
    "meta": "2.1 跨学科总目录、研究空白地图与元清单",
    "mathematics": "2.2 数学与统计学",
    "computer-science": "2.3 计算机科学、人工智能与信息论",
    "physics-astronomy": "2.4 物理学、天文学与宇宙学",
    "bio-med-chem": "2.5 生物学、医学、神经科学与化学",
    "earth-engineering": "2.6 地球科学、气候、生态与工程学",
    "social-humanities": "2.7 经济学、社会科学、哲学、语言学与治理",
}


def validate_entries(entries, schema_path, label):
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    if HAS_JSONSCHEMA:
        jsonschema.validate(instance=entries, schema=schema)
    seen_ids = set()
    seen_urls = set()
    for item in entries:
        if item["id"] in seen_ids:
            raise ValueError(f"[{label}] Duplicate id: {item['id']}")
        seen_ids.add(item["id"])
        if not item["url"].startswith(("http://", "https://")):
            raise ValueError(f"[{label}] Invalid URL for {item['id']}: {item['url']}")
        if item["url"] in seen_urls:
            raise ValueError(f"[{label}] Duplicate URL: {item['url']}")
        seen_urls.add(item["url"])


def fmt_agent_access(acc):
    parts = []
    if acc.get("protocols"):
        parts.append("Protocols: " + ", ".join(f"`{p}`" for p in acc["protocols"]))
    if acc.get("mcp"):
        parts.append("MCP: " + acc["mcp"])
    if acc.get("cli"):
        parts.append("CLI: `" + acc["cli"] + "`")
    if acc.get("api"):
        parts.append("API: " + acc["api"])
    if acc.get("workflow"):
        parts.append("Workflow: " + acc["workflow"])
    return "<br>".join(parts)


def render_readme(platforms, lists, lang="en"):
    is_zh = lang == "zh"
    cat_labels = CAT_LABELS_ZH if is_zh else CAT_LABELS_EN
    disc_labels = DISC_LABELS_ZH if is_zh else DISC_LABELS_EN

    lines = []
    status_zh = {"active": "活跃", "historical": "历史经典", "archived": "已封存", "deprecated": "已停用"}
    if is_zh:
        lines.append("# Awesome Open Problem Lists & Agentic Solving Platforms")
        lines.append("")
        lines.append("**语言 / Language**: [English](README.md) | **简体中文** · [机器可读 JSON API](docs/api/index.json) · [AI Agent 接入规范 (`AGENTS.md`)](AGENTS.md) · [贡献指南](CONTRIBUTING.md)")
        lines.append("")
        lines.append(f"> 跨学科开放问题集与 AI Agent 自动化求解平台权威索引（已收录 **{len(platforms)}** 个求解平台与 **{len(lists)}** 个开放问题集；由 `data/*.yaml` 自动生成，请勿直接手改本文件）。")
        lines.append("")
        lines.append("## 第一部分：开放问题求解平台与 AI Agent 接入指南")
    else:
        lines.append("# Awesome Open Problem Lists & Agentic Solving Platforms")
        lines.append("")
        lines.append("**Language**: **English** | [简体中文](README_zh.md) · [Machine-Readable JSON API](docs/api/index.json) · [Agent Guide (`AGENTS.md`)](AGENTS.md) · [Contributing](CONTRIBUTING.md)")
        lines.append("")
        lines.append(f"> Curated, CI-verified index of **{len(platforms)}** open-problem solving platforms (with AI Agent integration protocols) and **{len(lists)}** cross-disciplinary open problem lists. Auto-generated from `data/*.yaml`—edit YAML and run `python3 scripts/validate_and_build.py`.")
        lines.append("")
        lines.append("## Part I: Open-Problem Solving Platforms & AI Agent Integration")

    for cat_key, cat_title in cat_labels.items():
        subset = [p for p in platforms if p["category"] == cat_key]
        if not subset:
            continue
        lines.append("")
        lines.append(f"### {cat_title}")
        lines.append("")
        if is_zh:
            lines.append("| 平台名称 | 主要领域 | 规模与验证机制 | AI Agent 接入方法 |")
        else:
            lines.append("| Platform | Primary Domains | Scale & Verification | AI Agent Integration |")
        lines.append("| :--- | :--- | :--- | :--- |")
        for p in subset:
            name_cell = f"**[{p['name']}]({p['url']})**"
            if p.get("repo") and p["repo"] != p["url"]:
                name_cell += f"<br>[GitHub]({p['repo']})"
            domains = ", ".join(p["domains"])
            verif = f"{p['scale']}<br>*{p['verification']}*"
            access = fmt_agent_access(p["agent_access"])
            lines.append(f"| {name_cell} | {domains} | {verif} | {access} |")

    lines.append("")
    lines.append("## 第二部分：各学科领域开放问题集" if is_zh else "## Part II: Open Problem Lists by Discipline")

    for disc_key, disc_title in disc_labels.items():
        subset = [x for x in lists if x["discipline"] == disc_key]
        if not subset:
            continue
        lines.append("")
        lines.append(f"### {disc_title}")
        lines.append("")
        if is_zh:
            lines.append("| 问题集名称 | 子方向 | 形态与规模 | 状态 | 简介 |")
        else:
            lines.append("| List Name | Subfield | Type & Scale | Status | Description |")
        lines.append("| :--- | :--- | :--- | :--- | :--- |")
        for x in subset:
            name_cell = f"**[{x['name']}]({x['url']})**"
            st = status_zh.get(x["status"], x["status"]) if is_zh else x["status"]
            lines.append(f"| {name_cell} | {x['subfield']} | {x['type']} ({x['scale']}) | `{st}` | {x['description']} |")

    lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Fail if generated files differ from disk (CI mode).")
    args = parser.parse_args()

    platforms = yaml.safe_load(PLATFORMS_YAML.read_text(encoding="utf-8"))
    lists = yaml.safe_load(LISTS_YAML.read_text(encoding="utf-8"))

    validate_entries(platforms, PLATFORMS_SCHEMA, "platforms")
    validate_entries(lists, LISTS_SCHEMA, "lists")

    outputs = {
        ROOT / "README.md": render_readme(platforms, lists, lang="en"),
        ROOT / "README_zh.md": render_readme(platforms, lists, lang="zh"),
        ROOT / "docs/api/index.json": json.dumps(
            {"platforms_count": len(platforms), "lists_count": len(lists), "platforms": platforms, "lists": lists},
            indent=2,
            ensure_ascii=False,
        ) + "\n",
    }

    if args.check:
        mismatches = []
        for path, expected in outputs.items():
            if not path.exists() or path.read_text(encoding="utf-8") != expected:
                mismatches.append(str(path.relative_to(ROOT)))
        if mismatches:
            print("ERROR: Out-of-sync generated files:", ", ".join(mismatches), file=sys.stderr)
            print("Run `python3 scripts/validate_and_build.py` and commit the result.", file=sys.stderr)
            sys.exit(1)
        print(f"OK: Validated {len(platforms)} platforms & {len(lists)} lists; all generated outputs are in sync.")
    else:
        for path, content in outputs.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        print(f"BUILT: {len(platforms)} platforms, {len(lists)} lists -> README.md, README_zh.md, docs/api/index.json")


if __name__ == "__main__":
    main()
