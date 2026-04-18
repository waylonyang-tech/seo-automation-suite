#!/usr/bin/env python3
"""
Zero-cost path: analyze CSV exports from GSC / Ahrefs Webmaster Tools.

Use this when the user does NOT have Ahrefs / DataForSEO API access but has
manual CSV exports from:
  - Google Search Console (Performance report export)
  - Ahrefs Webmaster Tools (free, own site only)
  - Semrush free report exports

This script normalizes the CSVs into the same JSON format that
dataforseo_client.py produces, so downstream analysis is identical.

Usage:
    python csv_analyzer.py \\
        --gsc-csv inputs/gsc_queries.csv \\
        --gsc-pages-csv inputs/gsc_pages.csv \\
        --awt-csv inputs/awt_organic.csv \\
        --output data/raw.json

Expected CSV columns (flexible, we try multiple names):
  GSC queries: Top queries / Query, Clicks, Impressions, CTR, Position
  GSC pages:   Top pages / Page, Clicks, Impressions, CTR, Position
  AWT:         Keyword, Volume, KD, Position, URL
"""

import argparse
import csv
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional


def _read_csv(path: Path) -> List[Dict[str, str]]:
    # GSC exports sometimes ship as UTF-16 with BOM; be tolerant.
    encodings = ["utf-8-sig", "utf-16", "utf-8"]
    for enc in encodings:
        try:
            with open(path, "r", encoding=enc, newline="") as f:
                sample = f.read(4096)
                f.seek(0)
                dialect = csv.Sniffer().sniff(sample) if sample else csv.excel
                reader = csv.DictReader(f, dialect=dialect)
                return [row for row in reader]
        except (UnicodeDecodeError, UnicodeError):
            continue
    raise ValueError(f"Could not decode {path} with any of {encodings}")


def _pick(row: Dict[str, str], *candidates: str) -> Optional[str]:
    for c in candidates:
        for key in row.keys():
            if key.strip().lower() == c.strip().lower():
                return row[key]
    return None


def _num(val: Optional[str], default: float = 0.0) -> float:
    if val is None or val == "":
        return default
    try:
        # Strip percentage signs, commas, spaces
        clean = str(val).replace("%", "").replace(",", "").strip()
        return float(clean)
    except (ValueError, TypeError):
        return default


def parse_gsc_queries(path: Path) -> List[Dict[str, Any]]:
    rows = _read_csv(path)
    out = []
    for row in rows:
        keyword = _pick(row, "Top queries", "Query", "查詢")
        if not keyword:
            continue
        out.append({
            "keyword": keyword.strip(),
            "clicks": int(_num(_pick(row, "Clicks", "點擊次數"))),
            "impressions": int(_num(_pick(row, "Impressions", "曝光"))),
            "ctr": _num(_pick(row, "CTR", "點閱率")),
            "position": _num(_pick(row, "Position", "排名")),
        })
    return out


def parse_gsc_pages(path: Path) -> List[Dict[str, Any]]:
    rows = _read_csv(path)
    out = []
    for row in rows:
        page = _pick(row, "Top pages", "Page", "網頁")
        if not page:
            continue
        out.append({
            "url": page.strip(),
            "clicks": int(_num(_pick(row, "Clicks", "點擊次數"))),
            "impressions": int(_num(_pick(row, "Impressions", "曝光"))),
            "ctr": _num(_pick(row, "CTR", "點閱率")),
            "position": _num(_pick(row, "Position", "排名")),
        })
    return out


def parse_awt(path: Path) -> List[Dict[str, Any]]:
    """
    Ahrefs Webmaster Tools CSV: Keyword, Volume, KD, Position, URL, ...
    """
    rows = _read_csv(path)
    out = []
    for row in rows:
        keyword = _pick(row, "Keyword")
        if not keyword:
            continue
        out.append({
            "keyword": keyword.strip(),
            "keyword_info": {
                "search_volume": int(_num(_pick(row, "Volume", "Search Volume"))),
                "cpc": _num(_pick(row, "CPC")),
            },
            "keyword_properties": {
                "keyword_difficulty": int(_num(_pick(row, "KD", "Difficulty"))),
            },
            "ranked_serp_element": {
                "serp_item": {
                    "rank_absolute": int(_num(_pick(row, "Position", "Current position"))),
                    "url": _pick(row, "URL", "Current URL") or "",
                }
            },
        })
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--gsc-csv", help="GSC queries export CSV")
    parser.add_argument("--gsc-pages-csv", help="GSC pages export CSV")
    parser.add_argument("--awt-csv", help="Ahrefs Webmaster Tools organic keywords CSV")
    parser.add_argument("--output", required=True, help="Output JSON path")
    args = parser.parse_args()

    gsc_queries = parse_gsc_queries(Path(args.gsc_csv)) if args.gsc_csv else []
    gsc_pages = parse_gsc_pages(Path(args.gsc_pages_csv)) if args.gsc_pages_csv else []
    awt = parse_awt(Path(args.awt_csv)) if args.awt_csv else []

    # 合併 GSC query 資料到 AWT 格式上（若 keyword 相同）
    gsc_query_map = {q["keyword"].lower(): q for q in gsc_queries}
    for item in awt:
        k = item["keyword"].lower()
        if k in gsc_query_map:
            item["gsc"] = gsc_query_map[k]

    output = {
        "meta": {
            "data_source": "csv_manual",
            "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "sources": {
                "gsc_queries": args.gsc_csv,
                "gsc_pages": args.gsc_pages_csv,
                "awt": args.awt_csv,
            },
        },
        "own_keywords": awt,  # Same shape as dataforseo_client output
        "content_gaps": [],   # CSV path can't do this, downstream must handle
        "seed_expansions": [],
        "gsc_pages": gsc_pages,
        "gsc_queries": gsc_queries,
    }

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"✓ Saved to {out_path}", file=sys.stderr)
    print(f"  GSC queries: {len(gsc_queries)}", file=sys.stderr)
    print(f"  GSC pages: {len(gsc_pages)}", file=sys.stderr)
    print(f"  AWT keywords: {len(awt)}", file=sys.stderr)
    if not args.awt_csv and not args.gsc_csv:
        print("\n⚠ WARNING: no input files provided", file=sys.stderr)


if __name__ == "__main__":
    main()
