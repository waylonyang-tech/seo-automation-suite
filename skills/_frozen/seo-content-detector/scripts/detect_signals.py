#!/usr/bin/env python3
"""
Detect 5 staleness signals for each article. This is the core of seo-content-detector.

Signals:
  S1 — Date: modified more than N days ago
  S2 — Internal broken links
  S3 — External broken links
  S4 — Ranking drop (GSC, last 7d vs previous 28d)
  S5 — Traffic drop (GA4, last 30d vs previous 30d)

Weights:
  High (S1, S2, S4) = 2 points
  Medium (S3, S5) = 1 point
  Score >= 3 enters the update queue.

Usage:
    python detect_signals.py \\
        --articles data/articles.json \\
        --config config/site.yaml \\
        --output data/signals.json

GA4 / GSC are optional — if credentials are missing, skip those signals
and log the degraded mode rather than failing.
"""

import argparse
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import requests
import yaml
from bs4 import BeautifulSoup


# ---------------------------------------------------------------------------
# Config & defaults
# ---------------------------------------------------------------------------

DEFAULT_THRESHOLDS = {
    "s1_days": 180,
    "s4_position_drop": 5,
    "s4_min_impressions": 100,
    "s5_traffic_drop_pct": 20,
    "s5_min_sessions": 50,
}

WEIGHTS = {"S1": 2, "S2": 2, "S3": 1, "S4": 2, "S5": 1}
MIN_SCORE = 3


# ---------------------------------------------------------------------------
# S1 — Date signal
# ---------------------------------------------------------------------------

def check_s1_date(article: Dict[str, Any], threshold_days: int) -> Optional[Dict[str, Any]]:
    modified_str = article.get("modified")
    if not modified_str:
        return None
    try:
        # WP sends "2025-10-01T00:00:00" without Z
        modified = datetime.fromisoformat(modified_str.replace("Z", "+00:00"))
        if modified.tzinfo is None:
            modified = modified.replace(tzinfo=timezone.utc)
    except ValueError:
        return None
    age_days = (datetime.now(timezone.utc) - modified).days
    if age_days >= threshold_days:
        return {"id": "S1", "detail": f"modified {age_days} days ago (threshold {threshold_days})"}
    return None


# ---------------------------------------------------------------------------
# S2 / S3 — Broken links
# ---------------------------------------------------------------------------

def _head_url(url: str, timeout: int = 5) -> int:
    try:
        r = requests.head(url, allow_redirects=True, timeout=timeout,
                          headers={"User-Agent": "seo-content-detector/0.1"})
        if r.status_code == 405:  # method not allowed → try GET
            r = requests.get(url, allow_redirects=True, timeout=timeout, stream=True,
                             headers={"User-Agent": "seo-content-detector/0.1"})
            r.close()
        return r.status_code
    except requests.RequestException:
        return 0  # 0 means "unreachable"


def check_s2_s3_links(article_url: str, site_domain: str) -> Tuple[Optional[Dict], Optional[Dict]]:
    try:
        r = requests.get(article_url, timeout=15,
                         headers={"User-Agent": "seo-content-detector/0.1"})
        r.raise_for_status()
    except requests.RequestException as e:
        # Can't fetch the article itself — skip link signals but don't crash.
        return None, None

    soup = BeautifulSoup(r.text, "html.parser")
    # Target only content area if we can find it — most WP themes use <article>
    article_tag = soup.find("article") or soup.find("main") or soup
    links = [a.get("href") for a in article_tag.find_all("a", href=True)]
    links = [link for link in links
             if link.startswith("http") and not link.startswith("javascript:")]

    internal_broken = []
    external_broken = []
    for link in set(links):  # dedupe
        parsed = urlparse(link)
        is_internal = site_domain in parsed.netloc
        status = _head_url(link)
        if status >= 400 or status == 0:
            (internal_broken if is_internal else external_broken).append({
                "url": link, "status": status
            })

    s2 = None
    s3 = None
    if internal_broken:
        s2 = {"id": "S2", "detail": f"{len(internal_broken)} broken internal links",
              "broken": internal_broken[:5]}
    if external_broken:
        s3 = {"id": "S3", "detail": f"{len(external_broken)} broken external links",
              "broken": external_broken[:5]}
    return s2, s3


# ---------------------------------------------------------------------------
# S4 — Ranking drop (GSC)
# ---------------------------------------------------------------------------

def check_s4_ranking(gsc_client, article_url: str, thresholds: Dict) -> Optional[Dict[str, Any]]:
    """
    Compare avg position of each top query for this URL:
        recent = last 7 days
        baseline = 28 days ending 7 days ago
    """
    if gsc_client is None:
        return None

    today = datetime.utcnow().date()
    recent_end = today
    recent_start = today - timedelta(days=7)
    baseline_end = recent_start
    baseline_start = recent_start - timedelta(days=28)

    try:
        recent = gsc_client.query_page(article_url, recent_start, recent_end)
        baseline = gsc_client.query_page(article_url, baseline_start, baseline_end)
    except Exception as e:
        print(f"[S4 skip] {article_url}: {e}", file=sys.stderr)
        return None

    # Both return: [{query, impressions, clicks, ctr, position}, ...]
    baseline_map = {r["query"]: r for r in baseline}

    max_drop = 0
    offending_query = None
    for r in recent:
        if r["impressions"] < thresholds["s4_min_impressions"]:
            continue
        b = baseline_map.get(r["query"])
        if not b:
            continue
        drop = r["position"] - b["position"]  # position increases = worse
        if drop >= thresholds["s4_position_drop"] and drop > max_drop:
            max_drop = drop
            offending_query = (r["query"], b["position"], r["position"])

    if offending_query:
        q, old_pos, new_pos = offending_query
        return {
            "id": "S4",
            "detail": f"query '{q}' dropped from #{old_pos:.1f} to #{new_pos:.1f} (-{max_drop:.1f})"
        }
    return None


# ---------------------------------------------------------------------------
# S5 — Traffic drop (GA4)
# ---------------------------------------------------------------------------

def check_s5_traffic(ga4_client, article_url: str, thresholds: Dict) -> Optional[Dict[str, Any]]:
    if ga4_client is None:
        return None

    today = datetime.utcnow().date()
    recent_start = today - timedelta(days=30)
    prev_start = recent_start - timedelta(days=30)
    prev_end = recent_start

    try:
        recent_sessions = ga4_client.sessions_for_page(article_url, recent_start, today)
        prev_sessions = ga4_client.sessions_for_page(article_url, prev_start, prev_end)
    except Exception as e:
        print(f"[S5 skip] {article_url}: {e}", file=sys.stderr)
        return None

    if recent_sessions < thresholds["s5_min_sessions"]:
        return None  # low-traffic article, 20% drop is noise

    if prev_sessions == 0:
        return None
    drop_pct = (prev_sessions - recent_sessions) / prev_sessions * 100
    if drop_pct >= thresholds["s5_traffic_drop_pct"]:
        return {
            "id": "S5",
            "detail": f"sessions {prev_sessions} → {recent_sessions} ({-drop_pct:.1f}%)"
        }
    return None


# ---------------------------------------------------------------------------
# GSC / GA4 client stubs
# ---------------------------------------------------------------------------

class _StubClient:
    """
    Placeholder so detector runs even without Google API credentials.
    Real GA4/GSC clients will be added in Phase 4 (seo-performance-analyzer).
    For now, returns None for all calls → S4/S5 cleanly skipped.
    """
    def query_page(self, *args, **kwargs):
        raise NotImplementedError("GSC client not configured — S4 signal skipped")

    def sessions_for_page(self, *args, **kwargs):
        raise NotImplementedError("GA4 client not configured — S5 signal skipped")


def _load_gsc_client(config: Dict) -> Optional[Any]:
    # TODO: Phase 4 — import real client from seo-performance-analyzer
    return None


def _load_ga4_client(config: Dict) -> Optional[Any]:
    # TODO: Phase 4 — import real client from seo-performance-analyzer
    return None


# ---------------------------------------------------------------------------
# Main orchestration
# ---------------------------------------------------------------------------

def analyze_article(
    article: Dict[str, Any],
    site_domain: str,
    thresholds: Dict,
    gsc_client,
    ga4_client,
) -> Dict[str, Any]:
    signals = []

    s1 = check_s1_date(article, thresholds["s1_days"])
    if s1:
        signals.append(s1)

    s2, s3 = check_s2_s3_links(article["url"], site_domain)
    if s2:
        signals.append(s2)
    if s3:
        signals.append(s3)

    s4 = check_s4_ranking(gsc_client, article["url"], thresholds)
    if s4:
        signals.append(s4)

    s5 = check_s5_traffic(ga4_client, article["url"], thresholds)
    if s5:
        signals.append(s5)

    score = sum(WEIGHTS[s["id"]] for s in signals)

    return {
        "post_id": article["post_id"],
        "url": article["url"],
        "title": article["title"],
        "modified": article.get("modified"),
        "signals_triggered": signals,
        "score": score,
        "flagged": score >= MIN_SCORE,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--articles", required=True, help="articles.json from wp_article_list.py")
    parser.add_argument("--config", required=True, help="config/site.yaml")
    parser.add_argument("--output", required=True, help="signals.json output path")
    parser.add_argument("--max-workers", type=int, default=5, help="parallel link-check workers")
    parser.add_argument("--limit", type=int, default=0, help="limit articles (0=all, for testing)")
    args = parser.parse_args()

    with open(args.articles, "r", encoding="utf-8") as f:
        articles_data = json.load(f)
    articles = articles_data["articles"]
    if args.limit > 0:
        articles = articles[:args.limit]

    with open(args.config, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    thresholds = {**DEFAULT_THRESHOLDS, **(config.get("detector", {}).get("thresholds") or {})}
    site_domain = urlparse(config["site"]["domain"]
                           if config["site"]["domain"].startswith("http")
                           else f"https://{config['site']['domain']}").netloc or config["site"]["domain"]

    gsc_client = _load_gsc_client(config)
    ga4_client = _load_ga4_client(config)

    if gsc_client is None:
        print("⚠ GSC client not available — S4 will be skipped", file=sys.stderr)
    if ga4_client is None:
        print("⚠ GA4 client not available — S5 will be skipped", file=sys.stderr)

    print(f"Analyzing {len(articles)} articles with {args.max_workers} workers...", file=sys.stderr)
    results = []
    with ThreadPoolExecutor(max_workers=args.max_workers) as ex:
        futures = {ex.submit(analyze_article, a, site_domain, thresholds,
                             gsc_client, ga4_client): a for a in articles}
        for i, fut in enumerate(as_completed(futures), 1):
            try:
                results.append(fut.result())
            except Exception as e:
                a = futures[fut]
                print(f"[error] {a['url']}: {e}", file=sys.stderr)
            if i % 10 == 0:
                print(f"  [{i}/{len(articles)}]", file=sys.stderr)

    flagged_count = sum(1 for r in results if r["flagged"])

    output = {
        "meta": {
            "analyzed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "articles_total": len(results),
            "articles_flagged": flagged_count,
            "thresholds": thresholds,
            "signals_available": {
                "S1": True, "S2": True, "S3": True,
                "S4": gsc_client is not None,
                "S5": ga4_client is not None,
            },
        },
        "results": results,
    }

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"\n✓ Analyzed {len(results)} articles", file=sys.stderr)
    print(f"  flagged (score ≥ {MIN_SCORE}): {flagged_count}", file=sys.stderr)
    print(f"  saved to {out_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
