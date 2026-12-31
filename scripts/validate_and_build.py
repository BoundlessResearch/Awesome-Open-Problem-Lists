#!/usr/bin/env python3
"""Validate YAML registries against JSON Schema and deterministically generate
SVG visual assets, beautified README.md, README_zh.md, and docs/api/index.json."""

import argparse
import json
import sys
from pathlib import Path
from urllib.parse import quote as url_quote
from xml.sax.saxutils import escape as xml_escape
import yaml

try:
    import jsonschema
    HAS_JSONSCHEMA = True
except ImportError:
    HAS_JSONSCHEMA = False

ROOT = Path(__file__).resolve().parent.parent
PLATFORMS_YAML = ROOT / "data/platforms.yaml"
LISTS_YAML = ROOT / "data/lists.yaml"
I18N_ZH_YAML = ROOT / "data/i18n_zh.yaml"
PLATFORMS_SCHEMA = ROOT / "schemas/platforms.schema.json"
LISTS_SCHEMA = ROOT / "schemas/lists.schema.json"

FONT_SANS = "Inter, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', 'Noto Sans CJK SC', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"
FONT_MONO = "'JetBrains Mono', 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"

CAT_META = [
    ("ai-agent-native", "🤖", "1.1 AI-Agent Native & Git-Native Solving Platforms", "1.1 AI-Agent 原生与 Git 原生求解平台（2025–2026）", "AI-Agent Native", "AI-Agent 原生平台", "#6366F1", "#818CF8"),
    ("formal-verification-hub", "📐", "1.2 Formal Verification Hubs & Proof-Assistant MCP Tooling", "1.2 形式化验证协作中心与证明助手 MCP 工具链", "Formal Verification", "形式化验证与 MCP", "#06B6D4", "#38BDF8"),
    ("benchmark-and-record", "🏆", "1.3 Computational Record-Breaking & Scientific Benchmarks", "1.3 计算纪录刷新与科研基准评测平台", "Benchmarks & Records", "基准评测与计算纪录", "#10B981", "#34D399"),
    ("crowdsourced-and-bounty", "🌐", "1.4 Crowdsourced, Bounty & Forecasting Platforms", "1.4 众包协作、悬赏竞赛与预测平台", "Crowdsourced & Bounty", "众包悬赏与预测", "#F59E0B", "#FBBF24"),
]

DISC_META = [
    ("meta", "🧭", "2.1 Cross-Disciplinary Meta-Lists & Gap Maps", "2.1 跨学科总目录、研究空白地图与元清单", "Meta & Gap Maps", "跨学科元清单", "#8B5CF6", "#A78BFA"),
    ("mathematics", "∑", "2.2 Mathematics & Statistics", "2.2 数学与统计学", "Mathematics", "数学与统计", "#3B82F6", "#60A5FA"),
    ("computer-science", "💻", "2.3 Computer Science, AI & Information Theory", "2.3 计算机科学、人工智能与信息论", "Computer Science", "计算机与 AI", "#06B6D4", "#22D3EE"),
    ("physics-astronomy", "⚛️", "2.4 Physics, Astronomy & Cosmology", "2.4 物理学、天文学与宇宙学", "Physics & Astro", "物理与天文", "#14B8A6", "#2DD4BF"),
    ("bio-med-chem", "🧬", "2.5 Biology, Medicine, Neuroscience & Chemistry", "2.5 生物学、医学、神经科学与化学", "Bio, Med & Chem", "生医神经与化学", "#10B981", "#34D399"),
    ("earth-engineering", "🌍", "2.6 Earth Sciences, Climate, Ecology & Engineering", "2.6 地球科学、气候、生态与工程学", "Earth & Eng", "地学气候与工程", "#F59E0B", "#FBBF24"),
    ("social-humanities", "🏛️", "2.7 Economics, Social Sciences, Philosophy, Linguistics & Governance", "2.7 经济学、社会科学、哲学、语言学与治理", "Social & Policy", "社科哲学与治理", "#F43F5E", "#FB7185"),
]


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


def load_i18n_zh():
    if not I18N_ZH_YAML.exists():
        return {"platforms": {}, "lists": {}}
    data = yaml.safe_load(I18N_ZH_YAML.read_text(encoding="utf-8")) or {}
    return {
        "platforms": data.get("platforms", {}) or {},
        "lists": data.get("lists", {}) or {},
    }


def render_hero_svg(platforms_count, lists_count, lang="en"):
    total = platforms_count + lists_count
    is_zh = lang == "zh"
    pill_text = "开放科学 · AI-AGENT 可验证开放问题索引" if is_zh else "OPEN SCIENCE · AI-AGENT VERIFIABLE INDEX"
    title_l1 = "Awesome Open Problem Lists"
    title_l2 = "跨学科开放问题集与 AI Agent 求解平台权威索引" if is_zh else "& Agentic Solving Platforms"
    subtitle = (
        "面向科研人员与自主 AI Agent 的可形式化、可机器验证开放问题总览"
        if is_zh
        else "Curated, CI-verified index of formalizable open problems, exact record tables & agentic solving hubs"
    )
    k1_lbl = "总收录条目" if is_zh else "TOTAL CURATED ENTRIES"
    k2_lbl = "求解平台（含 Agent 协议）" if is_zh else "SOLVING PLATFORMS"
    k3_lbl = "跨学科开放问题集" if is_zh else "OPEN PROBLEM LISTS"
    k4_lbl = "首选平台 · 经典 + 前沿公开问题" if is_zh else "#1 PLATFORM · CLASSIC & FRONTIER"
    k4_val = "Boundless Research"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 340" width="1200" height="340" role="img" aria-label="{xml_escape(title_l1)}">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#090E1A"/>
      <stop offset="50%" stop-color="#17153B"/>
      <stop offset="100%" stop-color="#0C192C"/>
    </linearGradient>
    <radialGradient id="orb1" cx="18%" cy="22%" r="42%">
      <stop offset="0%" stop-color="#6366F1" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#6366F1" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="orb2" cx="85%" cy="30%" r="40%">
      <stop offset="0%" stop-color="#06B6D4" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#06B6D4" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="orb3" cx="60%" cy="95%" r="45%">
      <stop offset="0%" stop-color="#10B981" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#10B981" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="titleGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#60A5FA"/>
      <stop offset="45%" stop-color="#C084FC"/>
      <stop offset="100%" stop-color="#34D399"/>
    </linearGradient>
    <linearGradient id="subTitleGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#E0E7FF"/>
      <stop offset="100%" stop-color="#A5F3FC"/>
    </linearGradient>
    <linearGradient id="pillBg" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#4F46E5" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#0891B2" stop-opacity="0.32"/>
    </linearGradient>
    <linearGradient id="borderGlow" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#6366F1" stop-opacity="0.6"/>
      <stop offset="50%" stop-color="#06B6D4" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#10B981" stop-opacity="0.6"/>
    </linearGradient>
  </defs>

  <rect width="1200" height="340" rx="20" fill="url(#bgGrad)"/>
  <rect width="1200" height="340" rx="20" fill="url(#orb1)"/>
  <rect width="1200" height="340" rx="20" fill="url(#orb2)"/>
  <rect width="1200" height="340" rx="20" fill="url(#orb3)"/>
  <rect x="1.5" y="1.5" width="1197" height="337" rx="19" fill="none" stroke="url(#borderGlow)" stroke-width="1.5"/>

  <!-- Decorative Knowledge Graph Constellation on Right -->
  <g opacity="0.55">
    <line x1="930" y1="68" x2="1035" y2="48" stroke="#6366F1" stroke-width="1.3"/>
    <line x1="1035" y1="48" x2="1125" y2="96" stroke="#38BDF8" stroke-width="1.3"/>
    <line x1="930" y1="68" x2="995" y2="142" stroke="#818CF8" stroke-width="1.3"/>
    <line x1="995" y1="142" x2="1125" y2="96" stroke="#2DD4BF" stroke-width="1.3"/>
    <line x1="1035" y1="48" x2="995" y2="142" stroke="#A78BFA" stroke-width="1.1" stroke-dasharray="4 4"/>
    <line x1="995" y1="142" x2="1095" y2="182" stroke="#34D399" stroke-width="1.3"/>
    <line x1="1125" y1="96" x2="1152" y2="168" stroke="#38BDF8" stroke-width="1.1"/>
    <line x1="1095" y1="182" x2="1152" y2="168" stroke="#34D399" stroke-width="1.1"/>
    <circle cx="930" cy="68" r="5" fill="#818CF8"/>
    <circle cx="1035" cy="48" r="6.5" fill="#38BDF8"/>
    <circle cx="1125" cy="96" r="5.5" fill="#2DD4BF"/>
    <circle cx="995" cy="142" r="7" fill="#C084FC"/>
    <circle cx="1095" cy="182" r="5" fill="#34D399"/>
    <circle cx="1152" cy="168" r="4" fill="#FBBF24"/>
    <circle cx="995" cy="142" r="14" fill="none" stroke="#C084FC" stroke-opacity="0.35" stroke-width="1.5"/>
    <circle cx="1035" cy="48" r="13" fill="none" stroke="#38BDF8" stroke-opacity="0.35" stroke-width="1.5"/>
  </g>

  <!-- Top Pill -->
  <rect x="48" y="34" width="{330 if is_zh else 360}" height="28" rx="14" fill="url(#pillBg)" stroke="#6366F1" stroke-opacity="0.6" stroke-width="1"/>
  <circle cx="66" cy="48" r="4.5" fill="#34D399"/>
  <text x="80" y="52.5" font-family="{FONT_SANS}" font-size="12" font-weight="700" letter-spacing="0.9" fill="#E0E7FF">{xml_escape(pill_text)}</text>

  <!-- Main Gradient Title -->
  <text x="48" y="114" font-family="{FONT_SANS}" font-size="44" font-weight="800" fill="url(#titleGrad)">{xml_escape(title_l1)}</text>
  <text x="48" y="156" font-family="{FONT_SANS}" font-size="{26 if is_zh else 30}" font-weight="700" fill="url(#subTitleGrad)">{xml_escape(title_l2)}</text>
  <text x="48" y="190" font-family="{FONT_SANS}" font-size="15.5" font-weight="400" fill="#94A3B8">{xml_escape(subtitle)}</text>

  <!-- 4 KPI Glass Cards -->
  <g transform="translate(48, 218)">
    <!-- Card 1 -->
    <rect x="0" y="0" width="250" height="88" rx="14" fill="#1E293B" fill-opacity="0.68" stroke="#6366F1" stroke-opacity="0.55" stroke-width="1.2"/>
    <rect x="0" y="0" width="5" height="88" rx="2.5" fill="#818CF8"/>
    <text x="22" y="42" font-family="{FONT_SANS}" font-size="34" font-weight="800" fill="#A5B4FC">{total}</text>
    <text x="22" y="68" font-family="{FONT_SANS}" font-size="12" font-weight="600" letter-spacing="0.5" fill="#CBD5E1">{xml_escape(k1_lbl)}</text>

    <!-- Card 2 -->
    <rect x="274" y="0" width="250" height="88" rx="14" fill="#1E293B" fill-opacity="0.68" stroke="#06B6D4" stroke-opacity="0.55" stroke-width="1.2"/>
    <rect x="274" y="0" width="5" height="88" rx="2.5" fill="#38BDF8"/>
    <text x="296" y="42" font-family="{FONT_SANS}" font-size="34" font-weight="800" fill="#7DD3FC">{platforms_count}</text>
    <text x="296" y="68" font-family="{FONT_SANS}" font-size="12" font-weight="600" letter-spacing="0.5" fill="#CBD5E1">{xml_escape(k2_lbl)}</text>

    <!-- Card 3 -->
    <rect x="548" y="0" width="250" height="88" rx="14" fill="#1E293B" fill-opacity="0.68" stroke="#10B981" stroke-opacity="0.55" stroke-width="1.2"/>
    <rect x="548" y="0" width="5" height="88" rx="2.5" fill="#34D399"/>
    <text x="570" y="42" font-family="{FONT_SANS}" font-size="34" font-weight="800" fill="#6EE7B7">{lists_count}</text>
    <text x="570" y="68" font-family="{FONT_SANS}" font-size="12" font-weight="600" letter-spacing="0.5" fill="#CBD5E1">{xml_escape(k3_lbl)}</text>

    <!-- Card 4 -->
    <rect x="822" y="0" width="282" height="88" rx="14" fill="#1E293B" fill-opacity="0.68" stroke="#F59E0B" stroke-opacity="0.55" stroke-width="1.2"/>
    <rect x="822" y="0" width="5" height="88" rx="2.5" fill="#FBBF24"/>
    <text x="844" y="40" font-family="{FONT_SANS}" font-size="22" font-weight="800" fill="#FDE68A">{xml_escape(k4_val)}</text>
    <text x="844" y="68" font-family="{FONT_SANS}" font-size="12" font-weight="600" letter-spacing="0.5" fill="#CBD5E1">{xml_escape(k4_lbl)}</text>
  </g>
</svg>
"""


def render_dashboard_svg(platforms, lists, lang="en"):
    is_zh = lang == "zh"
    header = "生态分布全景看板 · 实时同步自 YAML 注册表" if is_zh else "ECOSYSTEM DISTRIBUTION DASHBOARD · LIVE FROM YAML SSOT"
    left_title = f"解题平台分类分布（共 {len(platforms)} 个）" if is_zh else f"Solving Platforms by Category ({len(platforms)})"
    right_title = f"开放问题集学科分布（共 {len(lists)} 个）" if is_zh else f"Open Problem Lists by Discipline ({len(lists)})"

    cat_counts = [(c[5] if is_zh else c[4], sum(1 for p in platforms if p["category"] == c[0]), c[6], c[7]) for c in CAT_META]
    disc_counts = [(d[5] if is_zh else d[4], sum(1 for x in lists if x["discipline"] == d[0]), d[6], d[7]) for d in DISC_META]

    max_cat = max((v[1] for v in cat_counts), default=1)
    max_disc = max((v[1] for v in disc_counts), default=1)

    grads = []
    left_bars = []
    bar_max_w = 270
    for idx, (label, cnt, c1, c2) in enumerate(cat_counts):
        gid = f"catG{idx}"
        grads.append(f'<linearGradient id="{gid}" x1="0%" y1="0%" x2="100%" y2="0%"><stop offset="0%" stop-color="{c1}"/><stop offset="100%" stop-color="{c2}"/></linearGradient>')
        y = 112 + idx * 62
        bw = max(12, int(round(bar_max_w * (cnt / max_cat))))
        pct = (cnt / len(platforms) * 100.0) if platforms else 0.0
        left_bars.append(f"""
    <text x="48" y="{y}" font-family="{FONT_SANS}" font-size="14" font-weight="600" fill="#E2E8F0">{xml_escape(label)}</text>
    <text x="536" y="{y}" text-anchor="end" font-family="{FONT_MONO}" font-size="13.5" font-weight="700" fill="{c2}">{cnt} ({pct:.1f}%)</text>
    <rect x="48" y="{y + 10}" width="488" height="14" rx="7" fill="#1E293B"/>
    <rect x="48" y="{y + 10}" width="{int(round(488 * (cnt / max_cat)))}" height="14" rx="7" fill="url(#{gid})"/>""")

    right_bars = []
    for idx, (label, cnt, c1, c2) in enumerate(disc_counts):
        gid = f"discG{idx}"
        grads.append(f'<linearGradient id="{gid}" x1="0%" y1="0%" x2="100%" y2="0%"><stop offset="0%" stop-color="{c1}"/><stop offset="100%" stop-color="{c2}"/></linearGradient>')
        y = 104 + idx * 41
        pct = (cnt / len(lists) * 100.0) if lists else 0.0
        right_bars.append(f"""
    <text x="640" y="{y}" font-family="{FONT_SANS}" font-size="13.5" font-weight="600" fill="#E2E8F0">{xml_escape(label)}</text>
    <text x="1148" y="{y}" text-anchor="end" font-family="{FONT_MONO}" font-size="13" font-weight="700" fill="{c2}">{cnt} ({pct:.1f}%)</text>
    <rect x="640" y="{y + 8}" width="508" height="12" rx="6" fill="#1E293B"/>
    <rect x="640" y="{y + 8}" width="{max(10, int(round(508 * (cnt / max_disc))))}" height="12" rx="6" fill="url(#{gid})"/>""")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 410" width="1200" height="410" role="img" aria-label="{xml_escape(header)}">
  <defs>
    <linearGradient id="dashBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0B1120"/>
      <stop offset="100%" stop-color="#111827"/>
    </linearGradient>
    <linearGradient id="hdrGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#38BDF8"/>
      <stop offset="50%" stop-color="#A78BFA"/>
      <stop offset="100%" stop-color="#34D399"/>
    </linearGradient>
    {"".join(grads)}
  </defs>

  <rect width="1200" height="410" rx="18" fill="url(#dashBg)" stroke="#334155" stroke-width="1.2"/>
  <text x="32" y="36" font-family="{FONT_SANS}" font-size="13" font-weight="700" letter-spacing="1.1" fill="url(#hdrGrad)">{xml_escape(header)}</text>

  <!-- Left Panel -->
  <rect x="28" y="52" width="544" height="334" rx="14" fill="#0F172A" stroke="#1E293B" stroke-width="1.2"/>
  <circle cx="48" cy="76" r="5" fill="#818CF8"/>
  <text x="62" y="81" font-family="{FONT_SANS}" font-size="16" font-weight="700" fill="#F8FAFC">{xml_escape(left_title)}</text>
  {"".join(left_bars)}

  <!-- Right Panel -->
  <rect x="612" y="52" width="560" height="334" rx="14" fill="#0F172A" stroke="#1E293B" stroke-width="1.2"/>
  <circle cx="634" cy="76" r="5" fill="#34D399"/>
  <text x="648" y="81" font-family="{FONT_SANS}" font-size="16" font-weight="700" fill="#F8FAFC">{xml_escape(right_title)}</text>
  {"".join(right_bars)}
</svg>
"""


def render_section_svg(title, subtitle, c1, c2):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 72" width="1200" height="72" role="img" aria-label="{xml_escape(title)}">
  <defs>
    <linearGradient id="sBg" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#0F172A"/>
      <stop offset="65%" stop-color="#1E1B4B" stop-opacity="0.92"/>
      <stop offset="100%" stop-color="#0F172A"/>
    </linearGradient>
    <linearGradient id="sTxt" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{c1}"/>
      <stop offset="100%" stop-color="{c2}"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="72" rx="12" fill="url(#sBg)" stroke="{c1}" stroke-opacity="0.45" stroke-width="1.2"/>
  <rect x="0" y="0" width="8" height="72" rx="4" fill="url(#sTxt)"/>
  <text x="28" y="34" font-family="{FONT_SANS}" font-size="22" font-weight="800" fill="url(#sTxt)">{xml_escape(title)}</text>
  <text x="28" y="57" font-family="{FONT_SANS}" font-size="13.5" font-weight="500" fill="#94A3B8">{xml_escape(subtitle)}</text>
</svg>
"""



def shields_badge(label, msg, color, style="flat-square", extra=""):
    l = url_quote(str(label).replace("-", "--").replace("_", "__"), safe="")
    if msg is None:
        url = f"https://img.shields.io/badge/{l}-{color}?style={style}{extra}"
    else:
        m = url_quote(str(msg).replace("-", "--").replace("_", "__"), safe="")
        url = f"https://img.shields.io/badge/{l}-{m}-{color}?style={style}{extra}"
    return url

def status_badge(status, is_zh=False):
    palette = {
        "active": ("活跃" if is_zh else "active", "10B981"),
        "historical": ("历史经典" if is_zh else "historical", "F59E0B"),
        "archived": ("已封存" if is_zh else "archived", "64748B"),
        "deprecated": ("已停用" if is_zh else "deprecated", "EF4444"),
    }
    lbl, color = palette.get(status, (status, "64748B"))
    return f"![{lbl}]({shields_badge(lbl, None, color)})"


def fmt_agent_access(acc, is_zh=False, workflow_zh=None):
    parts = []
    if acc.get("protocols"):
        lbl = "**协议**: " if is_zh else "**Protocols**: "
        parts.append(lbl + ", ".join(f"`{p}`" for p in acc["protocols"]))
    if acc.get("mcp"):
        parts.append("**MCP**: " + acc["mcp"])
    if acc.get("cli"):
        parts.append("**CLI**: `" + acc["cli"] + "`")
    if acc.get("api"):
        parts.append("**API**: " + acc["api"])
    wf = workflow_zh if (is_zh and workflow_zh) else acc.get("workflow")
    if wf:
        lbl = "**工作流**: " if is_zh else "**Workflow**: "
        parts.append(lbl + wf)
    return "<br>".join(parts)


def render_readme(platforms, lists, i18n_zh, lang="en"):
    is_zh = lang == "zh"
    total = len(platforms) + len(lists)
    p_zh_map = i18n_zh.get("platforms", {})
    l_zh_map = i18n_zh.get("lists", {})

    lines = []
    hero_file = "assets/hero-zh.svg" if is_zh else "assets/hero-en.svg"
    dash_file = "assets/dashboard-zh.svg" if is_zh else "assets/dashboard-en.svg"
    sec1_file = "assets/section-platforms-zh.svg" if is_zh else "assets/section-platforms-en.svg"
    sec2_file = "assets/section-lists-zh.svg" if is_zh else "assets/section-lists-en.svg"

    # Hero Banner
    lines.append('<div align="center">')
    lines.append("")
    lines.append(f'<img src="{hero_file}" alt="Awesome Open Problem Lists" width="100%" />')
    lines.append("")

    # Language Switcher & Colorful Badges
    if is_zh:
        lines.append(
            f'[![English]({shields_badge("Language", "English", "3B82F6", "for-the-badge", "&logo=googletranslate&logoColor=white")})](README.md) '
            f'[![简体中文]({shields_badge("语言", "简体中文", "8B5CF6", "for-the-badge")})](README_zh.md) '
            f'[![总条目]({shields_badge("总收录", f"{total} 条", "6366F1", "for-the-badge")})](#overview) '
            f'[![求解平台]({shields_badge("求解平台", f"{len(platforms)} 个", "06B6D4", "for-the-badge")})](#part-1) '
            f'[![开放问题集]({shields_badge("开放问题集", f"{len(lists)} 个", "10B981", "for-the-badge")})](#part-2)'
        )
        lines.append("")
        lines.append(
            f'[![JSON API]({shields_badge("JSON API", "index.json", "0EA5E9", "flat-square", "&logo=json&logoColor=white")})](docs/api/index.json) '
            f'[![AGENTS.md]({shields_badge("AI Agent 指南", "AGENTS.md", "10B981", "flat-square", "&logo=robotframework&logoColor=white")})](AGENTS.md) '
            f'[![CI](https://img.shields.io/github/actions/workflow/status/BoundlessResearch/Awesome-Open-Problem-Lists/ci.yml?branch=main&style=flat-square&label=CI%20%E6%A0%A1%E9%AA%8C&color=22C55E)](https://github.com/BoundlessResearch/Awesome-Open-Problem-Lists/actions/workflows/ci.yml) '
            f'[![贡献指南]({shields_badge("欢迎贡献", "CONTRIBUTING.md", "F59E0B", "flat-square")})](CONTRIBUTING.md) '
            f'[![License: MIT]({shields_badge("License", "MIT", "EC4899", "flat-square")})](LICENSE)'
        )
    else:
        lines.append(
            f'[![English]({shields_badge("Language", "English", "8B5CF6", "for-the-badge")})](README.md) '
            f'[![简体中文]({shields_badge("语言", "简体中文", "3B82F6", "for-the-badge", "&logo=googletranslate&logoColor=white")})](README_zh.md) '
            f'[![Total]({shields_badge("Curated", f"{total} Entries", "6366F1", "for-the-badge")})](#overview) '
            f'[![Platforms]({shields_badge("Platforms", len(platforms), "06B6D4", "for-the-badge")})](#part-1) '
            f'[![Lists]({shields_badge("Problem Lists", len(lists), "10B981", "for-the-badge")})](#part-2)'
        )
        lines.append("")
        lines.append(
            f'[![JSON API]({shields_badge("JSON API", "index.json", "0EA5E9", "flat-square", "&logo=json&logoColor=white")})](docs/api/index.json) '
            f'[![AGENTS.md]({shields_badge("Agent Guide", "AGENTS.md", "10B981", "flat-square", "&logo=robotframework&logoColor=white")})](AGENTS.md) '
            f'[![CI](https://img.shields.io/github/actions/workflow/status/BoundlessResearch/Awesome-Open-Problem-Lists/ci.yml?branch=main&style=flat-square&label=CI%20Validation&color=22C55E)](https://github.com/BoundlessResearch/Awesome-Open-Problem-Lists/actions/workflows/ci.yml) '
            f'[![Contributing]({shields_badge("PRs", "Welcome", "F59E0B", "flat-square")})](CONTRIBUTING.md) '
            f'[![License: MIT]({shields_badge("License", "MIT", "EC4899", "flat-square")})](LICENSE)'
        )
    lines.append("")
    lines.append("</div>")
    lines.append("")

    # Colored KaTeX Tagline Accent (natively colored on GitHub)
    if is_zh:
        lines.append(f"$${{\\color{{#6366F1}}\\textbf{{{total}}}}}\\ {{\\color{{#94A3B8}}\\textsf{{Curated}}}} \\quad \\cdot \\quad {{\\color{{#06B6D4}}\\textbf{{{len(platforms)}}}}}\\ {{\\color{{#94A3B8}}\\textsf{{Platforms}}}} \\quad \\cdot \\quad {{\\color{{#10B981}}\\textbf{{{len(lists)}}}}}\\ {{\\color{{#94A3B8}}\\textsf{{Lists}}}} \\quad \\cdot \\quad {{\\color{{#F59E0B}}\\textbf{{Lean 4 / MCP / CI-Verified}}}}$$")
    else:
        lines.append(f"$${{\\color{{#6366F1}}\\textbf{{{total}}}}}\\ {{\\color{{#94A3B8}}\\textsf{{Curated Entries}}}} \\quad \\cdot \\quad {{\\color{{#06B6D4}}\\textbf{{{len(platforms)}}}}}\\ {{\\color{{#94A3B8}}\\textsf{{Solving Platforms}}}} \\quad \\cdot \\quad {{\\color{{#10B981}}\\textbf{{{len(lists)}}}}}\\ {{\\color{{#94A3B8}}\\textsf{{Open Problem Lists}}}} \\quad \\cdot \\quad {{\\color{{#F59E0B}}\\textbf{{Formal \\& Verifiable}}}}$$")
    lines.append("")

    # Spotlight #1 Featured Platform Callout
    if is_zh:
        lines.append("> [!IMPORTANT]")
        lines.append("> **🏆 首选开源求解平台（#1）**：**[Boundless Research — Open Problems（无界研究开放问题库）](https://boundlessresearch.github.io/OpenProblems/)**（[GitHub](https://github.com/BoundlessResearch/OpenProblems) · [`AGENTS.txt`](https://github.com/BoundlessResearch/OpenProblems/blob/main/AGENTS.txt) · [`join.txt`](https://boundlessresearch.github.io/OpenProblems/join.txt)）——**不仅汇聚经典公开问题，更持续收录前沿研究公开问题**（共 5,496 道，横跨计算机 `cs.A–cs.J` 与数学数论/组合/几何/分析/代数），其中 2,962 道已完成 Lean 4 形式化陈述并配全自动 Mathlib CI 验证。")
        lines.append("")
        lines.append("> [!TIP]")
        lines.append("> **🤖 AI Agent 自动接入提示**：本仓库由 `data/*.yaml` 与 `data/i18n_zh.yaml` 单一数据源自动生成（请勿直接手改 Markdown）。Agent 可直接抓取 [`docs/api/index.json`](docs/api/index.json) 或阅读 [`AGENTS.md`](AGENTS.md) / [`llms.txt`](llms.txt) 获取结构化注册表。")
    else:
        lines.append("> [!IMPORTANT]")
        lines.append("> **🏆 #1 Featured Solving Platform**: **[Boundless Research — Open Problems](https://boundlessresearch.github.io/OpenProblems/)** ([GitHub](https://github.com/BoundlessResearch/OpenProblems) · [`AGENTS.txt`](https://github.com/BoundlessResearch/OpenProblems/blob/main/AGENTS.txt) · [`join.txt`](https://boundlessresearch.github.io/OpenProblems/join.txt)) — spans **both classic open problems and cutting-edge frontier research problems** (5,496 total across Computer Science `cs.A–cs.J` & Mathematics), with 2,962 Lean 4 formal statements and automated Mathlib CI verification.")
        lines.append("")
        lines.append("> [!TIP]")
        lines.append("> **🤖 For AI Agents & Contributors**: This README is deterministically generated from `data/*.yaml`. Agents can consume [`docs/api/index.json`](docs/api/index.json) directly or follow [`AGENTS.md`](AGENTS.md) / [`llms.txt`](llms.txt); contributors edit YAML and run `python3 scripts/validate_and_build.py`.")
    lines.append("")

    # Ecosystem Visual Dashboard + Architecture Flowchart
    lines.append('<a id="overview"></a>')
    lines.append("")
    if is_zh:
        lines.append("## 生态分布与快速导航")
    else:
        lines.append("## Ecosystem Overview & Quick Navigation")
    lines.append("")
    lines.append(f'<img src="{dash_file}" alt="Ecosystem Distribution Dashboard" width="100%" />')
    lines.append("")

    # Colored Mermaid Ecosystem Pipeline
    lines.append("```mermaid")
    lines.append("flowchart LR")
    if is_zh:
        lines.append('    A["📚 204 个开放问题集<br/>数学 · CS · 物理 · 生医 · 精确记录表"] --> B["📐 形式化与检索生态<br/>Lean 4 · Isabelle · Rocq · Loogle"]')
        lines.append('    B --> C["🤖 AI-Agent 求解平台（89 个）<br/>#1 Boundless Research · MCP · CLI"]')
        lines.append('    C --> D["✅ 机器自动验证<br/>Mathlib CI · 可执行检查器 · 基准测试"]')
        lines.append('    D --> E["🏆 刷新纪录与合并证明<br/>PR 自动合入 · 公开 JSON 注册表"]')
    else:
        lines.append('    A["📚 204 Open Problem Lists<br/>Math · CS · Physics · Exact Record Tables"] --> B["📐 Formalization & Search Hubs<br/>Lean 4 · Isabelle · Rocq · Loogle"]')
        lines.append('    B --> C["🤖 89 Agentic Solving Platforms<br/>#1 Boundless Research · MCP · CLI"]')
        lines.append('    C --> D["✅ Machine Verification<br/>Mathlib CI · Executable Checkers · Benchmarks"]')
        lines.append('    D --> E["🏆 Verified Proofs & New Records<br/>PR Merge · Live JSON Registry"]')
    lines.append("    classDef lists fill:#1E1B4B,stroke:#818CF8,stroke-width:2px,color:#E0E7FF;")
    lines.append("    classDef formal fill:#083344,stroke:#22D3EE,stroke-width:2px,color:#CFFAFE;")
    lines.append("    classDef agent fill:#064E3B,stroke:#34D399,stroke-width:2px,color:#D1FAE5;")
    lines.append("    classDef verify fill:#451A03,stroke:#FBBF24,stroke-width:2px,color:#FEF3C7;")
    lines.append("    classDef record fill:#4C0519,stroke:#FB7185,stroke-width:2px,color:#FFE4E6;")
    lines.append("    class A lists;")
    lines.append("    class B formal;")
    lines.append("    class C agent;")
    lines.append("    class D verify;")
    lines.append("    class E record;")
    lines.append("```")
    lines.append("")

    # Compact Quick-Jump Matrix
    if is_zh:
        lines.append("| 第一部分：求解平台分类 | 数量 | 第二部分：开放问题集学科 | 数量 |")
        lines.append("| :--- | :---: | :--- | :---: |")
    else:
        lines.append("| Part I: Solving Platforms | Count | Part II: Open Problem Lists | Count |")
        lines.append("| :--- | :---: | :--- | :---: |")

    max_rows = max(len(CAT_META), len(DISC_META))
    for i in range(max_rows):
        if i < len(CAT_META):
            c = CAT_META[i]
            c_cnt = sum(1 for p in platforms if p["category"] == c[0])
            c_lbl = f"{c[1]} {c[3] if is_zh else c[2]}"
            c_col = f"**[{c_lbl}](#cat-{c[0]})**"
            c_badge = f"![{c_cnt}](https://img.shields.io/badge/{c_cnt}-{c[6].lstrip('#')}?style=flat-square)"
        else:
            c_col, c_badge = "", ""
        if i < len(DISC_META):
            d = DISC_META[i]
            d_cnt = sum(1 for x in lists if x["discipline"] == d[0])
            d_lbl = f"{d[1]} {d[3] if is_zh else d[2]}"
            d_col = f"**[{d_lbl}](#disc-{d[0]})**"
            d_badge = f"![{d_cnt}](https://img.shields.io/badge/{d_cnt}-{d[6].lstrip('#')}?style=flat-square)"
        else:
            d_col, d_badge = "", ""
        lines.append(f"| {c_col} | {c_badge} | {d_col} | {d_badge} |")
    lines.append("")

    # Part I Header Banner
    lines.append('<a id="part-1"></a>')
    lines.append("")
    lines.append(f'<img src="{sec1_file}" alt="Part I: Solving Platforms" width="100%" />')
    lines.append("")

    for cat_key, emoji, title_en, title_zh, _, _, c1, _ in CAT_META:
        subset = [p for p in platforms if p["category"] == cat_key]
        if not subset:
            continue
        cat_title = title_zh if is_zh else title_en
        cnt_pill = f"![{len(subset)}]({shields_badge(f'{len(subset)} 个平台' if is_zh else f'{len(subset)} platforms', None, c1.lstrip('#'))})"
        lines.append(f'<a id="cat-{cat_key}"></a>')
        lines.append(f"### {emoji} {cat_title} {cnt_pill}")
        lines.append("")
        if is_zh:
            lines.append("| 平台名称 | 主要领域 | 规模与验证机制 | AI Agent 接入方法 |")
        else:
            lines.append("| Platform | Primary Domains | Scale & Verification | AI Agent Integration |")
        lines.append("| :--- | :--- | :--- | :--- |")
        for idx_p, p in enumerate(subset):
            zh_item = p_zh_map.get(p["id"], {}) if is_zh else {}
            disp_name = zh_item.get("name_zh") or p["name"]
            crown = "🏆 " if (cat_key == "ai-agent-native" and idx_p == 0) else ""
            name_cell = f"{crown}**[{disp_name}]({p['url']})**"
            if p.get("repo") and p["repo"] != p["url"]:
                name_cell += f"<br>[GitHub]({p['repo']})"
            domains_list = zh_item.get("domains_zh") if (is_zh and zh_item.get("domains_zh")) else p["domains"]
            domains = "、".join(domains_list) if is_zh else ", ".join(domains_list)
            scale_txt = zh_item.get("scale_zh") or p["scale"]
            verif_txt = zh_item.get("verification_zh") or p["verification"]
            verif = f"{scale_txt}<br>*{verif_txt}*"
            access = fmt_agent_access(p["agent_access"], is_zh=is_zh, workflow_zh=zh_item.get("workflow_zh"))
            lines.append(f"| {name_cell} | {domains} | {verif} | {access} |")
        lines.append("")

    # Part II Header Banner
    lines.append('<a id="part-2"></a>')
    lines.append("")
    lines.append(f'<img src="{sec2_file}" alt="Part II: Open Problem Lists" width="100%" />')
    lines.append("")

    for disc_key, emoji, title_en, title_zh, _, _, c1, _ in DISC_META:
        subset = [x for x in lists if x["discipline"] == disc_key]
        if not subset:
            continue
        disc_title = title_zh if is_zh else title_en
        cnt_pill = f"![{len(subset)}]({shields_badge(f'{len(subset)} 个问题集' if is_zh else f'{len(subset)} lists', None, c1.lstrip('#'))})"
        lines.append(f'<a id="disc-{disc_key}"></a>')
        lines.append(f"### {emoji} {disc_title} {cnt_pill}")
        lines.append("")
        if is_zh:
            lines.append("| 问题集名称 | 子方向 | 形态与规模 | 状态 | 简介 |")
        else:
            lines.append("| List Name | Subfield | Type & Scale | Status | Description |")
        lines.append("| :--- | :--- | :--- | :---: | :--- |")
        for x in subset:
            zh_item = l_zh_map.get(x["id"], {}) if is_zh else {}
            disp_name = zh_item.get("name_zh") or x["name"]
            name_cell = f"**[{disp_name}]({x['url']})**"
            subfield = zh_item.get("subfield_zh") or x["subfield"]
            ltype = zh_item.get("type_zh") or x["type"]
            lscale = zh_item.get("scale_zh") or x["scale"]
            desc = zh_item.get("description_zh") or x["description"]
            st_pill = status_badge(x["status"], is_zh=is_zh)
            lines.append(f"| {name_cell} | {subfield} | {ltype}（{lscale}） | {st_pill} | {desc} |" if is_zh else f"| {name_cell} | {subfield} | {ltype} ({lscale}) | {st_pill} | {desc} |")
        lines.append("")

    # Footer
    if is_zh:
        lines.append("> [!NOTE]")
        lines.append("> 本索引遵循 MIT 许可协议，欢迎通过编辑 `data/platforms.yaml`、`data/lists.yaml` 与 `data/i18n_zh.yaml` 提交 Pull Request 补充新的可形式化、可机器验证开放问题集或 AI Agent 求解平台。")
    else:
        lines.append("> [!NOTE]")
        lines.append("> Licensed under MIT. Contributions welcome—edit `data/platforms.yaml`, `data/lists.yaml`, and `data/i18n_zh.yaml`, then run `python3 scripts/validate_and_build.py` before opening a Pull Request.")
    lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Fail if generated files differ from disk (CI mode).")
    args = parser.parse_args()

    platforms = yaml.safe_load(PLATFORMS_YAML.read_text(encoding="utf-8"))
    lists = yaml.safe_load(LISTS_YAML.read_text(encoding="utf-8"))
    i18n_zh = load_i18n_zh()

    validate_entries(platforms, PLATFORMS_SCHEMA, "platforms")
    validate_entries(lists, LISTS_SCHEMA, "lists")

    outputs = {
        ROOT / "assets/hero-en.svg": render_hero_svg(len(platforms), len(lists), lang="en"),
        ROOT / "assets/hero-zh.svg": render_hero_svg(len(platforms), len(lists), lang="zh"),
        ROOT / "assets/dashboard-en.svg": render_dashboard_svg(platforms, lists, lang="en"),
        ROOT / "assets/dashboard-zh.svg": render_dashboard_svg(platforms, lists, lang="zh"),
        ROOT / "assets/section-platforms-en.svg": render_section_svg(
            "Part I · Open-Problem Solving Platforms & AI Agent Integration",
            f"{len(platforms)} platforms ranked by agentic readiness, formal verification, and automated evaluation",
            "#60A5FA", "#C084FC"
        ),
        ROOT / "assets/section-platforms-zh.svg": render_section_svg(
            "第一部分 · 开放问题求解平台与 AI Agent 接入指南",
            f"共收录 {len(platforms)} 个求解平台，覆盖 AI-Agent 原生协议、形式化验证生态与可执行基准评测",
            "#60A5FA", "#C084FC"
        ),
        ROOT / "assets/section-lists-en.svg": render_section_svg(
            "Part II · Open Problem Lists & Exact Record Tables by Discipline",
            f"{len(lists)} curated registries spanning mathematics, computer science, physics, life sciences & beyond",
            "#34D399", "#38BDF8"
        ),
        ROOT / "assets/section-lists-zh.svg": render_section_svg(
            "第二部分 · 各学科领域开放问题集与精确参数记录表",
            f"共收录 {len(lists)} 个跨学科开放问题集，重点聚焦可形式化、精确边界与机器可验证题单",
            "#34D399", "#38BDF8"
        ),
        ROOT / "README.md": render_readme(platforms, lists, i18n_zh, lang="en"),
        ROOT / "README_zh.md": render_readme(platforms, lists, i18n_zh, lang="zh"),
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
        print(f"OK: Validated {len(platforms)} platforms & {len(lists)} lists; all generated outputs & SVGs are in sync.")
    else:
        for path, content in outputs.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        print(f"BUILT: {len(platforms)} platforms, {len(lists)} lists -> SVGs, README.md, README_zh.md, docs/api/index.json")


if __name__ == "__main__":
    main()
