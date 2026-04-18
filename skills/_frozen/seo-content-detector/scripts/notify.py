#!/usr/bin/env python3
"""
Notify channels about newly flagged articles. Silent if none.

Reads the latest detector report and pushes a summary to Discord / Slack
webhooks configured in env vars:

    DISCORD_WEBHOOK_URL   (optional)
    SLACK_WEBHOOK_URL     (optional)

If neither is set, prints to stdout.

Usage:
    python notify.py --report reports/detector/2026-04-17.md
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

import requests


def parse_report(report_md: str) -> dict:
    """Extract summary stats from the report's metadata block."""
    meta_block = re.search(r"<!-- META_BEGIN -->\s*```yaml\s*(.+?)```\s*<!-- META_END -->",
                           report_md, re.DOTALL)
    stats = {}
    if meta_block:
        for line in meta_block.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                stats[k.strip()] = v.strip()
    return stats


def extract_newly_section(report_md: str) -> str:
    """Pull out the '今日新標記' table/list for inclusion in the notification."""
    m = re.search(r"## 🔴 今日新標記.+?(?=\n## |\Z)", report_md, re.DOTALL)
    return m.group(0) if m else ""


def send_discord(webhook: str, content: str):
    # Discord max 2000 chars per message
    if len(content) > 1900:
        content = content[:1900] + "\n...(截斷)"
    r = requests.post(webhook, json={"content": content}, timeout=15)
    r.raise_for_status()


def send_slack(webhook: str, content: str):
    r = requests.post(webhook, json={"text": content}, timeout=15)
    r.raise_for_status()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", required=True, help="detector report .md")
    parser.add_argument("--force", action="store_true", help="notify even if 0 newly flagged")
    args = parser.parse_args()

    report_md = Path(args.report).read_text(encoding="utf-8")
    stats = parse_report(report_md)
    newly = int(stats.get("newly_flagged", "0"))

    if newly == 0 and not args.force:
        print("No newly flagged articles — staying silent.", file=sys.stderr)
        return

    newly_section = extract_newly_section(report_md)
    message = (
        f"🔔 內容健康度掃描 — {stats.get('run_date', '')}\n\n"
        f"分析：{stats.get('articles_analyzed', '?')} 篇\n"
        f"總標記：{stats.get('articles_flagged', '?')} 篇（新 {newly} / 持續 {stats.get('persistent', '?')} / 解除 {stats.get('resolved', '?')}）\n\n"
        f"{newly_section}"
    )

    discord = os.environ.get("DISCORD_WEBHOOK_URL")
    slack = os.environ.get("SLACK_WEBHOOK_URL")

    sent_any = False
    if discord:
        try:
            send_discord(discord, message)
            print("✓ sent to Discord", file=sys.stderr)
            sent_any = True
        except Exception as e:
            print(f"✗ Discord failed: {e}", file=sys.stderr)
    if slack:
        try:
            send_slack(slack, message)
            print("✓ sent to Slack", file=sys.stderr)
            sent_any = True
        except Exception as e:
            print(f"✗ Slack failed: {e}", file=sys.stderr)

    if not sent_any:
        print("\n--- no webhook configured, printing to stdout ---\n")
        print(message)


if __name__ == "__main__":
    main()
