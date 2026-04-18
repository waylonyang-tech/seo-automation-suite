#!/usr/bin/env python3
"""
DataForSEO client for SEO keyword research.

Why DataForSEO instead of Ahrefs?
- Ahrefs API v3 requires Enterprise plan ($1,499/month)
- DataForSEO is pay-as-you-go from $50, typically 70-90% cheaper
- SERP/keyword coverage is comparable for our use case

Usage:
    python dataforseo_client.py \\
        --domain example.com.tw \\
        --competitors competitor1.com,competitor2.com \\
        --seed-keywords "seed1,seed2" \\
        --location-code 2158 \\
        --language-code zh-Hant \\
        --output data/raw.json

Env vars required:
    DATAFORSEO_LOGIN
    DATAFORSEO_PASSWORD

Location codes: https://docs.dataforseo.com/v3/keywords_data/locations/
  Taiwan = 2158
Language codes:
  Traditional Chinese = zh-Hant
  Simplified Chinese = zh-Hans
  English = en
"""

import argparse
import base64
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests


API_BASE = "https://api.dataforseo.com/v3"


class DataForSEOClient:
    def __init__(self, login: str, password: str):
        token = base64.b64encode(f"{login}:{password}".encode()).decode()
        self.headers = {
            "Authorization": f"Basic {token}",
            "Content-Type": "application/json",
        }

    def _post(self, endpoint: str, payload: List[Dict[str, Any]], retries: int = 3) -> Dict[str, Any]:
        url = f"{API_BASE}{endpoint}"
        for attempt in range(retries):
            try:
                r = requests.post(url, json=payload, headers=self.headers, timeout=60)
                if r.status_code == 429:
                    wait = 2 ** attempt
                    print(f"[429] rate limited, waiting {wait}s", file=sys.stderr)
                    time.sleep(wait)
                    continue
                r.raise_for_status()
                return r.json()
            except requests.RequestException as e:
                if attempt == retries - 1:
                    raise
                print(f"[retry {attempt+1}] {e}", file=sys.stderr)
                time.sleep(2 ** attempt)
        raise RuntimeError("unreachable")

    def domain_ranked_keywords(
        self,
        domain: str,
        location_code: int,
        language_code: str,
        limit: int = 1000,
    ) -> List[Dict[str, Any]]:
        """
        取得網域目前在 Google 上有排名的所有 keyword。
        Endpoint: /dataforseo_labs/google/ranked_keywords/live
        """
        payload = [{
            "target": domain,
            "location_code": location_code,
            "language_code": language_code,
            "limit": limit,
            "order_by": ["keyword_data.keyword_info.search_volume,desc"],
        }]
        result = self._post("/dataforseo_labs/google/ranked_keywords/live", payload)
        tasks = result.get("tasks", [])
        if not tasks or not tasks[0].get("result"):
            return []
        return tasks[0]["result"][0].get("items", [])

    def domain_intersection(
        self,
        target_domain: str,
        competitor_domains: List[str],
        location_code: int,
        language_code: str,
        limit: int = 1000,
    ) -> List[Dict[str, Any]]:
        """
        Content Gap：找出競品有排名但自家沒有的 keyword。
        Endpoint: /dataforseo_labs/google/domain_intersection/live

        我們用迴圈對每個競品 pair 呼叫，intersection_mode=exclude
        表示「競品有但自家沒有」。
        """
        gaps = []
        for competitor in competitor_domains:
            payload = [{
                "target1": competitor,
                "target2": target_domain,
                "location_code": location_code,
                "language_code": language_code,
                "limit": limit,
                "intersections": False,  # 我們要差集
            }]
            result = self._post("/dataforseo_labs/google/domain_intersection/live", payload)
            tasks = result.get("tasks", [])
            if tasks and tasks[0].get("result"):
                items = tasks[0]["result"][0].get("items", [])
                for item in items:
                    item["source_competitor"] = competitor
                gaps.extend(items)
        return gaps

    def keyword_suggestions(
        self,
        seed: str,
        location_code: int,
        language_code: str,
        limit: int = 200,
    ) -> List[Dict[str, Any]]:
        """
        從種子關鍵字擴展，取得搜尋量、CPC、KD。
        Endpoint: /dataforseo_labs/google/keyword_suggestions/live
        """
        payload = [{
            "keyword": seed,
            "location_code": location_code,
            "language_code": language_code,
            "limit": limit,
            "include_serp_info": True,
            "order_by": ["keyword_info.search_volume,desc"],
        }]
        result = self._post("/dataforseo_labs/google/keyword_suggestions/live", payload)
        tasks = result.get("tasks", [])
        if not tasks or not tasks[0].get("result"):
            return []
        return tasks[0]["result"][0].get("items", [])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--domain", required=True, help="Your site domain, e.g. example.com.tw")
    parser.add_argument("--competitors", required=True, help="Comma-separated competitor domains")
    parser.add_argument("--seed-keywords", required=True, help="Comma-separated seed keywords")
    parser.add_argument("--location-code", type=int, default=2158, help="DataForSEO location code (Taiwan=2158)")
    parser.add_argument("--language-code", default="zh-Hant", help="Language code (zh-Hant / zh-Hans / en)")
    parser.add_argument("--output", required=True, help="Output JSON path")
    parser.add_argument("--limit", type=int, default=1000, help="Max results per endpoint")
    args = parser.parse_args()

    login = os.environ.get("DATAFORSEO_LOGIN")
    password = os.environ.get("DATAFORSEO_PASSWORD")
    if not login or not password:
        print("ERROR: set DATAFORSEO_LOGIN and DATAFORSEO_PASSWORD env vars", file=sys.stderr)
        sys.exit(1)

    client = DataForSEOClient(login, password)
    competitors = [c.strip() for c in args.competitors.split(",") if c.strip()]
    seeds = [s.strip() for s in args.seed_keywords.split(",") if s.strip()]

    print(f"[1/3] Fetching ranked keywords for {args.domain}...", file=sys.stderr)
    own_keywords = client.domain_ranked_keywords(
        args.domain, args.location_code, args.language_code, args.limit
    )
    print(f"      -> {len(own_keywords)} keywords", file=sys.stderr)

    print(f"[2/3] Fetching content gaps vs {len(competitors)} competitors...", file=sys.stderr)
    gaps = client.domain_intersection(
        args.domain, competitors, args.location_code, args.language_code, args.limit
    )
    print(f"      -> {len(gaps)} gap keywords", file=sys.stderr)

    print(f"[3/3] Expanding {len(seeds)} seed keywords...", file=sys.stderr)
    expansions = []
    for seed in seeds:
        items = client.keyword_suggestions(
            seed, args.location_code, args.language_code, limit=200
        )
        for item in items:
            item["source_seed"] = seed
        expansions.extend(items)
    print(f"      -> {len(expansions)} expansion keywords", file=sys.stderr)

    output = {
        "meta": {
            "domain": args.domain,
            "competitors": competitors,
            "seeds": seeds,
            "location_code": args.location_code,
            "language_code": args.language_code,
            "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        },
        "own_keywords": own_keywords,
        "content_gaps": gaps,
        "seed_expansions": expansions,
    }

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"\n✓ Saved to {out_path}", file=sys.stderr)
    print(f"  own_keywords: {len(own_keywords)}", file=sys.stderr)
    print(f"  content_gaps: {len(gaps)}", file=sys.stderr)
    print(f"  seed_expansions: {len(expansions)}", file=sys.stderr)


if __name__ == "__main__":
    main()
