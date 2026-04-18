#!/usr/bin/env python3
"""
Rank flagged articles, compute diff vs last run, produce Markdown report.

Input: signals.json from detect_signals.py
Output: reports/detector/YYYY-MM-DD.md + updates reports/detector/latest.json

The diff logic matters: we only want to *notify* on articles newly flagged
today, not re-notify on ones we flagged yesterday. "Silence is a good thing."

Usage:
    python rank_updates.py \\
        --signals data/signals.json \\
        --reports-dir reports/detector \\
        --output reports/detector/2026-04-17.md
"""

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


PRIMARY_REASON_PRIORITY = {
    "S4": "ranking_drop",
    "S5": "traffic_drop",
    "S1": "stale_date",
    "S2": "broken_internal_links",
    "S3": "broken_external_links",
}


def priority_bucket(score: int) -> str:
    if score >= 5:
        return "P0"
    elif score >= 3:
        return "P1"
    return "P2"


def pick_primary_reason(signals: List[Dict]) -> str:
    triggered_ids = {s["id"] for s in signals}
    # Iterate in priority order
    for sid in ["S4", "S5", "S1", "S2", "S3"]:
        if sid in triggered_ids:
            return PRIMARY_REASON_PRIORITY[sid]
    return "unknown"


def recommended_action(signals: List[Dict]) -> str:
    ids = {s["id"] for s in signals}
    parts = []
    if "S4" in ids:
        parts.append("重寫排名下降的主要 query 區段")
    if "S5" in ids:
        parts.append("檢查流量來源並優化引流段落")
    if "S1" in ids:
        parts.append("更新過時資訊與發布日期")
    if "S2" in ids:
        parts.append("修復失效的內部連結")
    if "S3" in ids:
        parts.append("替換失效的外部參考來源")
    return "；".join(parts) if parts else "見訊號詳情"


def load_previous_latest(reports_dir: Path) -> Dict[str, Dict]:
    """Load previous run's flagged articles keyed by post_id."""
    latest_json = reports_dir / "latest.json"
    if not latest_json.exists():
        return {}
    try:
        with open(latest_json, "r", encoding="utf-8") as f:
            prev = json.load(f)
        return {str(item["post_id"]): item for item in prev.get("flagged", [])}
    except (json.JSONDecodeError, KeyError):
        return {}


def diff_with_previous(
    current_flagged: List[Dict],
    previous: Dict[str, Dict],
) -> Tuple[List[Dict], List[Dict], List[Dict]]:
    """Return (newly_flagged, persistent, resolved)."""
    current_ids = {str(item["post_id"]): item for item in current_flagged}

    newly = []
    persistent = []
    for pid, item in current_ids.items():
        if pid in previous:
            item["first_flagged"] = previous[pid].get("first_flagged", time.strftime("%Y-%m-%d"))
            persistent.append(item)
        else:
            item["first_flagged"] = time.strftime("%Y-%m-%d")
            newly.append(item)

    resolved = []
    for pid, prev_item in previous.items():
        if pid not in current_ids:
            resolved.append(prev_item)

    return newly, persistent, resolved


def render_report(
    flagged: List[Dict],
    newly: List[Dict],
    persistent: List[Dict],
    resolved: List[Dict],
    meta: Dict,
    date_str: str,
) -> str:
    lines = []
    lines.append(f"# 內容健康度偵測報告 — {date_str}")
    lines.append("")
    lines.append(f"**掃描時間**：{meta.get('analyzed_at', '')}")
    lines.append(f"**分析文章數**：{meta.get('articles_total', 0)}")
    lines.append(f"**標記需更新**：{len(flagged)} 篇（新標記 {len(newly)}、持續 {len(persistent)}、今日解除 {len(resolved)}）")
    avail = meta.get("signals_available", {})
    skipped = [sid for sid, ok in avail.items() if not ok]
    if skipped:
        lines.append(f"**⚠ 未啟用訊號**：{', '.join(skipped)}（檢查 GSC/GA4 憑證）")
    lines.append("")
    lines.append("---")
    lines.append("")

    # ---------- 新標記（最重要） ----------
    lines.append(f"## 🔴 今日新標記（{len(newly)} 篇）")
    lines.append("")
    if not newly:
        lines.append("_無新標記文章。維持安靜是好事。_")
    else:
        lines.append("| Priority | Score | 文章 | 主因 | 建議動作 |")
        lines.append("|----------|-------|------|------|----------|")
        for item in sorted(newly, key=lambda x: -x["score"]):
            p = priority_bucket(item["score"])
            primary = pick_primary_reason(item["signals_triggered"])
            action = recommended_action(item["signals_triggered"])
            title = item.get("title", "").replace("|", "&#124;")
            lines.append(f"| {p} | {item['score']} | [{title}]({item['url']}) | `{primary}` | {action} |")
    lines.append("")

    # ---------- 新標記詳情 ----------
    if newly:
        lines.append("### 新標記詳情")
        lines.append("")
        for item in sorted(newly, key=lambda x: -x["score"]):
            lines.append(f"#### [{item.get('title', '')}]({item['url']})")
            lines.append(f"- post_id: `{item['post_id']}`")
            lines.append(f"- score: **{item['score']}** → {priority_bucket(item['score'])}")
            lines.append(f"- 觸發訊號：")
            for s in item["signals_triggered"]:
                lines.append(f"  - **{s['id']}** — {s['detail']}")
            lines.append("")

    # ---------- 持續標記（折疊提示）----------
    lines.append(f"## 🟡 持續標記（{len(persistent)} 篇）")
    lines.append("")
    if not persistent:
        lines.append("_無。_")
    else:
        lines.append("<details><summary>展開清單</summary>")
        lines.append("")
        lines.append("| Priority | Score | 文章 | 首次標記 |")
        lines.append("|----------|-------|------|----------|")
        for item in sorted(persistent, key=lambda x: -x["score"]):
            p = priority_bucket(item["score"])
            title = item.get("title", "").replace("|", "&#124;")
            first = item.get("first_flagged", "-")
            lines.append(f"| {p} | {item['score']} | [{title}]({item['url']}) | {first} |")
        lines.append("")
        lines.append("</details>")
    lines.append("")

    # ---------- 今日解除 ----------
    if resolved:
        lines.append(f"## ✅ 今日解除（{len(resolved)} 篇）")
        lines.append("")
        for item in resolved:
            lines.append(f"- [{item.get('title', '')}]({item.get('url', '')})")
        lines.append("")

    # ---------- Metadata ----------
    lines.append("---")
    lines.append("")
    lines.append("<!-- META_BEGIN -->")
    lines.append("```yaml")
    lines.append(f"skill: seo-content-detector")
    lines.append(f"skill_version: 0.1.0")
    lines.append(f"run_date: {date_str}")
    lines.append(f"articles_analyzed: {meta.get('articles_total', 0)}")
    lines.append(f"articles_flagged: {len(flagged)}")
    lines.append(f"newly_flagged: {len(newly)}")
    lines.append(f"persistent: {len(persistent)}")
    lines.append(f"resolved: {len(resolved)}")
    signals_used = [sid for sid, ok in avail.items() if ok]
    lines.append(f"signals_used: [{', '.join(signals_used)}]")
    lines.append("```")
    lines.append("<!-- META_END -->")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--signals", required=True, help="signals.json from detect_signals.py")
    parser.add_argument("--reports-dir", required=True, help="reports/detector/")
    parser.add_argument("--output", required=True, help="output .md path")
    parser.add_argument("--min-score", type=int, default=3)
    args = parser.parse_args()

    with open(args.signals, "r", encoding="utf-8") as f:
        data = json.load(f)

    flagged = [r for r in data["results"] if r["score"] >= args.min_score]
    reports_dir = Path(args.reports_dir)
    reports_dir.mkdir(parents=True, exist_ok=True)

    previous = load_previous_latest(reports_dir)
    newly, persistent, resolved = diff_with_previous(flagged, previous)

    date_str = time.strftime("%Y-%m-%d")
    report_md = render_report(flagged, newly, persistent, resolved,
                              data.get("meta", {}), date_str)

    out_path = Path(args.output)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(report_md)

    # Save latest.json for next run's diff
    latest_json = reports_dir / "latest.json"
    with open(latest_json, "w", encoding="utf-8") as f:
        json.dump({
            "date": date_str,
            "flagged": flagged,
        }, f, ensure_ascii=False, indent=2)

    print(f"✓ Report: {out_path}", file=sys.stderr)
    print(f"  total flagged: {len(flagged)}", file=sys.stderr)
    print(f"  newly flagged: {len(newly)}", file=sys.stderr)
    print(f"  persistent:    {len(persistent)}", file=sys.stderr)
    print(f"  resolved:      {len(resolved)}", file=sys.stderr)


if __name__ == "__main__":
    main()
