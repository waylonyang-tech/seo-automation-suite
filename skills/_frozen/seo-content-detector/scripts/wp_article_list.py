#!/usr/bin/env python3
"""
Fetch all published articles from WordPress REST API.

Used by seo-content-detector as Step 1: build the universe of articles
to scan for staleness signals.

Usage:
    python wp_article_list.py \\
        --base-url https://example.com.tw \\
        --output data/articles.json

Notes:
- Uses the public REST API (no auth needed for published posts).
- Paginates until all posts are collected.
- Extracts only the fields detector needs (post_id, url, title, dates, etc.).
"""

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import requests


def fetch_all_posts(base_url: str, per_page: int = 100) -> List[Dict[str, Any]]:
    """Paginate through /wp-json/wp/v2/posts until exhausted."""
    base_url = base_url.rstrip("/")
    endpoint = f"{base_url}/wp-json/wp/v2/posts"

    all_posts = []
    page = 1
    while True:
        params = {
            "per_page": per_page,
            "page": page,
            "status": "publish",
            "_fields": "id,link,title,date,modified,categories,author,slug",
        }
        r = requests.get(endpoint, params=params, timeout=30)
        if r.status_code == 400 and page > 1:
            # WP returns 400 "rest_post_invalid_page_number" when past the end
            break
        r.raise_for_status()

        posts = r.json()
        if not posts:
            break

        all_posts.extend(posts)

        total_pages = int(r.headers.get("X-WP-TotalPages", 1))
        if page >= total_pages:
            break
        page += 1
        time.sleep(0.5)  # be polite

    return all_posts


def normalize(post: Dict[str, Any]) -> Dict[str, Any]:
    """Extract only the fields the detector needs."""
    return {
        "post_id": post["id"],
        "url": post["link"],
        "slug": post.get("slug", ""),
        "title": post["title"]["rendered"] if isinstance(post.get("title"), dict) else post.get("title", ""),
        "published": post.get("date"),
        "modified": post.get("modified"),
        "categories": post.get("categories", []),
        "author_id": post.get("author"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True, help="WordPress site URL, e.g. https://example.com.tw")
    parser.add_argument("--output", required=True, help="Output JSON path")
    parser.add_argument("--per-page", type=int, default=100)
    args = parser.parse_args()

    print(f"Fetching posts from {args.base_url}...", file=sys.stderr)
    raw = fetch_all_posts(args.base_url, args.per_page)
    print(f"  -> fetched {len(raw)} posts", file=sys.stderr)

    normalized = [normalize(p) for p in raw]

    output = {
        "meta": {
            "base_url": args.base_url,
            "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "count": len(normalized),
        },
        "articles": normalized,
    }

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"✓ Saved {len(normalized)} articles to {out_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
