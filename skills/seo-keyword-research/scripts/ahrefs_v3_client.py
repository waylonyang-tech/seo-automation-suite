#!/usr/bin/env python3
"""
Ahrefs API v3 client — 簡版，給手動階段測試用。

使用需求：
- Ahrefs 訂閱（Standard 方案 $166/月起就能用）
- 在 app.ahrefs.com/account/api-keys 建立 API v3 token

Usage:
    export AHREFS_API_TOKEN="your_token_here"

    # 基本檢查：看訂閱狀態與剩餘額度
    python ahrefs_v3_client.py --check-subscription

    # 分析單一網域
    python ahrefs_v3_client.py \\
        --domain hsuanlin.com.tw \\
        --output data/ahrefs_raw.json

    # 含競品分析
    python ahrefs_v3_client.py \\
        --domain hsuanlin.com.tw \\
        --competitors comp1.com,comp2.com \\
        --output data/ahrefs_raw.json

注意：
- 每個 endpoint 最少消耗 50 units
- 一次完整分析大約 200–500 units
- 標準版每月 ~10,000 units（實際依訂閱時細節）
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import requests


API_BASE = "https://api.ahrefs.com/v3"


class AhrefsV3Client:
    def __init__(self, token: str):
        self.token = token
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }
        self.total_units_used = 0
        self.requests_log = []

    def _get(self, path: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        """Make a GET request, track units and log."""
        url = f"{API_BASE}{path}"
        params = params or {}
        params.setdefault("output", "json")

        try:
            r = requests.get(url, headers=self.headers, params=params, timeout=30)
        except requests.RequestException as e:
            print(f"[ERROR] Request failed: {e}", file=sys.stderr)
            return {"error": str(e)}

        # Ahrefs returns units consumed in the body on success
        # (endpoint docs vary — we just track HTTP status + timing here)
        log_entry = {
            "path": path,
            "params": params,
            "status": r.status_code,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        self.requests_log.append(log_entry)

        if r.status_code == 401:
            print("[ERROR] 401 Unauthorized — token 無效或過期", file=sys.stderr)
            return {"error": "unauthorized", "status": 401}
        if r.status_code == 403:
            print(f"[ERROR] 403 Forbidden — {r.text[:200]}", file=sys.stderr)
            return {"error": "forbidden", "status": 403, "body": r.text[:500]}
        if r.status_code == 429:
            print("[WARN] 429 Rate limited — 等 10 秒後重試", file=sys.stderr)
            time.sleep(10)
            return self._get(path, params)
        if r.status_code >= 400:
            print(f"[ERROR] {r.status_code}: {r.text[:300]}", file=sys.stderr)
            return {"error": r.text, "status": r.status_code}

        try:
            return r.json()
        except json.JSONDecodeError:
            return {"error": "invalid json", "body": r.text[:500]}

    # -----------------------------------------------------------------
    # 核心 endpoint 封裝
    # -----------------------------------------------------------------

    def subscription_info(self) -> Dict[str, Any]:
        """取得訂閱資訊與剩餘額度。建議執行前先跑這個。"""
        return self._get("/subscription-info/limits-and-usage")

    def site_metrics(self, target: str, date: Optional[str] = None) -> Dict[str, Any]:
        """
        取得網域的 Ahrefs 核心指標（DR、backlinks、refdomains）。
        50 units/request。
        """
        params = {"target": target}
        if date:
            params["date"] = date
        return self._get("/site-explorer/metrics", params)

    def backlinks_stats(self, target: str, date: Optional[str] = None) -> Dict[str, Any]:
        """
        backlink 統計（數量、dofollow 比例等）。免費 endpoint（0 units）。
        """
        params = {"target": target}
        if date:
            params["date"] = date
        return self._get("/site-explorer/backlinks-stats", params)

    def organic_keywords(
        self,
        target: str,
        country: str = "tw",
        limit: int = 100,
        order_by: str = "volume:desc",
    ) -> Dict[str, Any]:
        """
        網域目前在該國家的自然搜尋排名關鍵字。
        50 units + N units（N 視回傳筆數）。
        """
        params = {
            "target": target,
            "country": country,
            "limit": limit,
            "order_by": order_by,
            "select": "keyword,volume,keyword_difficulty,cpc,position,url,last_seen",
        }
        return self._get("/site-explorer/organic-keywords", params)

    def top_pages(
        self,
        target: str,
        country: str = "tw",
        limit: int = 50,
    ) -> Dict[str, Any]:
        """網域流量最高的頁面。50+ units。"""
        params = {
            "target": target,
            "country": country,
            "limit": limit,
            "order_by": "sum_traffic:desc",
            "select": "url,sum_traffic,sum_top_keyword,top_keyword,top_keyword_volume",
        }
        return self._get("/site-explorer/top-pages", params)

    def keywords_explorer_overview(
        self,
        keywords: List[str],
        country: str = "tw",
    ) -> Dict[str, Any]:
        """
        批次查多個關鍵字的搜尋量、KD、CPC。
        keywords 最多 10,000 個，但建議一次 50–100。
        """
        params = {
            "keywords": ",".join(keywords),
            "country": country,
            "select": "keyword,volume,keyword_difficulty,cpc,parent_topic,intents",
        }
        return self._get("/keywords-explorer/overview", params)


# ---------------------------------------------------------------------------
# 主分析流程
# ---------------------------------------------------------------------------

def run_analysis(
    client: AhrefsV3Client,
    domain: str,
    competitors: List[str],
    country: str = "tw",
) -> Dict[str, Any]:
    """跑一次完整分析，回傳整合過的 JSON。"""

    result = {
        "meta": {
            "target_domain": domain,
            "competitors": competitors,
            "country": country,
            "analyzed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        },
        "own_site": {},
        "competitors": {},
        "errors": [],
    }

    # Step 1: 目標網域核心指標
    print(f"\n[1/4] 取得 {domain} 核心指標...", file=sys.stderr)
    metrics = client.site_metrics(domain)
    if "error" in metrics:
        result["errors"].append({"step": "own_metrics", "error": metrics})
    else:
        result["own_site"]["metrics"] = metrics.get("metrics", metrics)

    # Step 2: 目標網域 backlink 統計（免費）
    print(f"[2/4] 取得 {domain} backlinks 統計...", file=sys.stderr)
    backlinks = client.backlinks_stats(domain)
    if "error" not in backlinks:
        result["own_site"]["backlinks_stats"] = backlinks.get("metrics", backlinks)

    # Step 3: 目標網域 top organic keywords
    print(f"[3/4] 取得 {domain} 排名關鍵字（前 100）...", file=sys.stderr)
    keywords = client.organic_keywords(domain, country=country, limit=100)
    if "error" in keywords:
        result["errors"].append({"step": "own_keywords", "error": keywords})
    else:
        result["own_site"]["organic_keywords"] = keywords.get("keywords", [])

    # Step 4: 目標網域 top pages
    print(f"[4/4] 取得 {domain} 高流量頁面（前 50）...", file=sys.stderr)
    pages = client.top_pages(domain, country=country, limit=50)
    if "error" not in pages:
        result["own_site"]["top_pages"] = pages.get("pages", [])

    # 競品（如果有的話，只抓最核心的指標，省 units）
    for comp in competitors:
        print(f"\n競品分析：{comp}", file=sys.stderr)
        comp_result = {}

        m = client.site_metrics(comp)
        if "error" not in m:
            comp_result["metrics"] = m.get("metrics", m)

        kw = client.organic_keywords(comp, country=country, limit=100)
        if "error" not in kw:
            comp_result["organic_keywords"] = kw.get("keywords", [])

        result["competitors"][comp] = comp_result

    result["meta"]["requests_count"] = len(client.requests_log)
    result["meta"]["requests_log"] = client.requests_log

    return result


# ---------------------------------------------------------------------------
# 分析後的 summary 列印
# ---------------------------------------------------------------------------

def print_summary(result: Dict[str, Any]) -> None:
    """將 raw data 整理成人看得懂的摘要。"""
    print("\n" + "=" * 60, file=sys.stderr)
    print("分析完成", file=sys.stderr)
    print("=" * 60, file=sys.stderr)

    own = result.get("own_site", {})
    metrics = own.get("metrics", {})
    backlinks = own.get("backlinks_stats", {})
    keywords = own.get("organic_keywords", [])
    pages = own.get("top_pages", [])

    print(f"\n🎯 目標網域：{result['meta']['target_domain']}", file=sys.stderr)
    if metrics:
        print(f"   Domain Rating: {metrics.get('domain_rating', 'N/A')}", file=sys.stderr)
        print(f"   URL Rating: {metrics.get('url_rating', 'N/A')}", file=sys.stderr)
        print(f"   Ahrefs Rank: {metrics.get('ahrefs_rank', 'N/A')}", file=sys.stderr)
    if backlinks:
        print(f"   Backlinks 總數: {backlinks.get('backlinks', 'N/A'):,}" if isinstance(backlinks.get('backlinks'), int) else f"   Backlinks: {backlinks.get('backlinks', 'N/A')}", file=sys.stderr)
        print(f"   Referring domains: {backlinks.get('refdomains', 'N/A')}", file=sys.stderr)

    print(f"\n📊 關鍵字排名：{len(keywords)} 個", file=sys.stderr)
    if keywords:
        # 前 10 名
        top10 = [k for k in keywords if k.get('position', 999) <= 10][:10]
        print(f"   排前 10 名的 query：{len(top10)} 個", file=sys.stderr)
        for k in top10[:5]:
            print(f"     - 「{k.get('keyword', '')}」 #{k.get('position', '?')} (volume: {k.get('volume', 0)})", file=sys.stderr)

        # 11-20 名（quick wins）
        near_first = [k for k in keywords if 11 <= k.get('position', 999) <= 20]
        print(f"\n🏁 Quick Wins（排 11-20 名，推一把就進首頁）：{len(near_first)} 個", file=sys.stderr)
        for k in near_first[:5]:
            print(f"     - 「{k.get('keyword', '')}」 #{k.get('position', '?')} (volume: {k.get('volume', 0)}, KD: {k.get('keyword_difficulty', '?')})", file=sys.stderr)

    print(f"\n📄 Top pages：{len(pages)} 個", file=sys.stderr)
    for p in pages[:5]:
        traffic = p.get("sum_traffic", 0)
        print(f"     - {p.get('url', '')}\n       流量: {traffic}, 主要 query: 「{p.get('top_keyword', '')}」", file=sys.stderr)

    if result["meta"].get("requests_count"):
        print(f"\n⚙️ API 請求數：{result['meta']['requests_count']}", file=sys.stderr)

    if result["errors"]:
        print(f"\n⚠️ 錯誤：{len(result['errors'])} 項", file=sys.stderr)
        for e in result["errors"]:
            print(f"   - {e['step']}: {e['error'].get('status', e['error'].get('error', ''))}", file=sys.stderr)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--check-subscription", action="store_true",
                        help="只檢查訂閱狀態與剩餘額度")
    parser.add_argument("--domain", help="目標網域，例：hsuanlin.com.tw")
    parser.add_argument("--competitors", default="",
                        help="逗號分隔的競品網域（選填）")
    parser.add_argument("--country", default="tw",
                        help="國家代碼，預設 tw")
    parser.add_argument("--output", help="輸出 JSON 路徑")
    args = parser.parse_args()

    token = os.environ.get("AHREFS_API_TOKEN")
    if not token:
        print("ERROR: 請先設定環境變數 AHREFS_API_TOKEN", file=sys.stderr)
        print("  export AHREFS_API_TOKEN='your_token_here'", file=sys.stderr)
        sys.exit(1)

    client = AhrefsV3Client(token)

    if args.check_subscription:
        print("檢查訂閱狀態...", file=sys.stderr)
        info = client.subscription_info()
        print(json.dumps(info, indent=2, ensure_ascii=False))
        return

    if not args.domain:
        print("ERROR: 請用 --domain 指定目標網域，或用 --check-subscription 看額度", file=sys.stderr)
        sys.exit(1)

    # Normalize domain（去掉 https:// 和尾斜線）
    domain = args.domain.replace("https://", "").replace("http://", "").rstrip("/")
    if domain.startswith("www."):
        domain = domain[4:]

    competitors = [c.strip() for c in args.competitors.split(",") if c.strip()]

    result = run_analysis(client, domain, competitors, args.country)

    print_summary(result)

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"\n✓ 完整 JSON 已存到 {out_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
