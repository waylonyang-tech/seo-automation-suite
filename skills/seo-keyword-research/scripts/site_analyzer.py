#!/usr/bin/env python3
"""
Auto-onboarding: crawl a website and produce a site.auto.yaml draft.

This is Step 0 of seo-keyword-research. Given just a domain, it tries to
figure out everything the pipeline needs so the user doesn't have to fill
out a long questionnaire manually.

STATUS: SPEC/STUB — this file describes the intended behaviour. Core logic
that requires LLM calls is marked TODO. A minimal HTML-scraping prototype
is included so you can see the general flow.

Usage:
    python site_analyzer.py \\
        --url https://example.com.tw \\
        --output config/site.auto.yaml

Dependencies (install separately):
    pip install requests beautifulsoup4 pyyaml
    # Optional, for better crawling of JS-heavy sites:
    pip install playwright
    playwright install chromium

Design notes:
- Crawl depth 1 (homepage) + 5–10 sampled internal links
- LLM prompt at the end classifies industry & extracts key signals
- Never writes to config/site.yaml directly — always to site.auto.yaml
- User reviews and promotes to site.yaml manually
"""

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin, urlparse

import requests
import yaml
from bs4 import BeautifulSoup


USER_AGENT = "seo-automation-onboarding/0.1"
CRAWL_TIMEOUT = 15
MAX_INTERNAL_PAGES = 8


# ---------------------------------------------------------------------------
# Crawling
# ---------------------------------------------------------------------------

def fetch_page(url: str) -> Optional[Dict[str, Any]]:
    try:
        r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=CRAWL_TIMEOUT)
        r.raise_for_status()
    except requests.RequestException as e:
        print(f"[skip] {url}: {e}", file=sys.stderr)
        return None

    soup = BeautifulSoup(r.text, "html.parser")
    # Extract useful signals
    return {
        "url": url,
        "title": (soup.title.string or "").strip() if soup.title else "",
        "meta_description": _meta(soup, "description"),
        "meta_og_type": _meta(soup, "og:type", attr="property"),
        "h1": [h.get_text(strip=True) for h in soup.find_all("h1")][:3],
        "h2": [h.get_text(strip=True) for h in soup.find_all("h2")][:10],
        "internal_links": _internal_links(soup, url),
        "external_domains": _external_domains(soup, url),
        "text_sample": _first_n_words(soup, 500),
    }


def _meta(soup: BeautifulSoup, name: str, attr: str = "name") -> str:
    tag = soup.find("meta", attrs={attr: name})
    if tag and tag.get("content"):
        return tag["content"].strip()
    return ""


def _internal_links(soup: BeautifulSoup, base_url: str) -> List[str]:
    base_domain = urlparse(base_url).netloc
    out = []
    for a in soup.find_all("a", href=True):
        href = urljoin(base_url, a["href"])
        if urlparse(href).netloc == base_domain:
            # Skip anchors, obvious footer/nav pages
            if "#" in href.split("/")[-1] or href.endswith(("/privacy", "/terms", "/login")):
                continue
            out.append(href)
    # Dedupe preserving order
    seen = set()
    result = []
    for u in out:
        if u not in seen:
            seen.add(u)
            result.append(u)
    return result


def _external_domains(soup: BeautifulSoup, base_url: str) -> List[str]:
    base_domain = urlparse(base_url).netloc
    domains = set()
    for a in soup.find_all("a", href=True):
        href = urljoin(base_url, a["href"])
        netloc = urlparse(href).netloc
        if netloc and netloc != base_domain and not netloc.endswith(base_domain):
            domains.add(netloc)
    return sorted(domains)


def _first_n_words(soup: BeautifulSoup, n: int) -> str:
    # Drop script/style
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    text = soup.get_text(separator=" ", strip=True)
    words = text.split()
    return " ".join(words[:n])


def crawl_site(base_url: str, max_pages: int = MAX_INTERNAL_PAGES) -> List[Dict[str, Any]]:
    """Fetch homepage + a sample of internal links."""
    pages = []
    home = fetch_page(base_url)
    if home is None:
        return []
    pages.append(home)

    # Pick up to max_pages internal links that look like content pages
    candidates = [u for u in home["internal_links"]
                  if any(hint in u for hint in ["/blog/", "/article/", "/post/", "/guide/", "/tutorial/"])]
    # Fallback to any internal links if none match
    if not candidates:
        candidates = home["internal_links"][:max_pages]

    for u in candidates[:max_pages]:
        time.sleep(0.5)  # polite
        page = fetch_page(u)
        if page:
            pages.append(page)

    return pages


# ---------------------------------------------------------------------------
# LLM analysis (TODO — requires an LLM client)
# ---------------------------------------------------------------------------

def analyze_with_llm(pages: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    TODO: Replace with actual LLM call. For now returns a placeholder
    structure showing the intended output.

    Real implementation should:
    - Concatenate page titles, h1/h2, text samples
    - Send to Claude / GPT with a structured extraction prompt
    - Parse returned JSON

    Suggested prompt outline:
    ---
    You are analyzing a website for SEO onboarding. Given these page
    titles, headings, and text samples, identify:

    1. industry_key (one of: health, finance, tech_b2b, ecommerce,
       legal, local_services, education, default)
    2. industry_confidence (0.0-1.0)
    3. target_audience (one sentence)
    4. business_model (one sentence)
    5. 10 seed keywords this site would likely want to rank for
    6. topic_clusters (group the content into 3-5 themes)

    Return strict JSON.
    ---
    """
    # Placeholder output
    return {
        "industry_key": "default",
        "industry_confidence": 0.0,
        "industry_note": "LLM analysis not yet implemented — please set manually",
        "target_audience": "",
        "business_model": "",
        "seed_keywords_suggested": [],
        "topic_clusters": [],
    }


# ---------------------------------------------------------------------------
# Competitor discovery (TODO — simple version first)
# ---------------------------------------------------------------------------

def suggest_competitors(seed_keywords: List[str], location: str = "tw") -> List[Dict[str, str]]:
    """
    TODO: Use SerpApi or DataForSEO SERP endpoint to fetch top 10 organic
    results for 2-3 seed keywords, extract domains, dedupe, return top 5.

    Placeholder output for now.
    """
    return []


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", required=True, help="Site URL, e.g. https://example.com.tw")
    parser.add_argument("--output", required=True, help="Output site.auto.yaml path")
    parser.add_argument("--max-pages", type=int, default=MAX_INTERNAL_PAGES)
    args = parser.parse_args()

    # Normalize
    url = args.url if args.url.startswith("http") else f"https://{args.url}"
    parsed = urlparse(url)
    domain = parsed.netloc or parsed.path

    print(f"[1/3] Crawling {url}...", file=sys.stderr)
    pages = crawl_site(url, args.max_pages)
    if not pages:
        print("ERROR: Could not fetch homepage", file=sys.stderr)
        sys.exit(1)
    print(f"      crawled {len(pages)} pages", file=sys.stderr)

    print(f"[2/3] Analyzing with LLM...", file=sys.stderr)
    analysis = analyze_with_llm(pages)

    print(f"[3/3] Finding competitors...", file=sys.stderr)
    competitors = suggest_competitors(analysis.get("seed_keywords_suggested", []))

    # Assemble draft YAML
    draft = {
        "_meta": {
            "generated_by": "site_analyzer.py",
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "source_url": url,
            "pages_crawled": len(pages),
            "status": "DRAFT — please review before promoting to site.yaml",
        },
        "site": {
            "domain": domain,
            "language": "zh-TW",     # TODO: detect from HTML lang attr
            "location_code": 2158,   # TODO: detect from hreflang or user input
            "language_code": "zh-Hant",
        },
        "brand": {
            "industry": analysis["industry_key"],
            "industry_confidence": analysis["industry_confidence"],
            "target_audience": analysis["target_audience"],
            "business_model": analysis["business_model"],
            "authors": [
                {"name": "（請填入）", "bio": "", "url": ""},
            ],
        },
        "competitors_suggested": competitors,
        "seed_keywords_suggested": analysis["seed_keywords_suggested"],
        "articles_detected": {
            "count": len(pages) - 1,  # exclude homepage
            "topic_clusters": analysis["topic_clusters"],
            "urls_sample": [p["url"] for p in pages[1:6]],
        },
    }

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        yaml.safe_dump(draft, f, allow_unicode=True, sort_keys=False)

    print(f"\n✓ Draft saved to {out_path}", file=sys.stderr)
    print(f"  Review the file, then copy verified fields into config/site.yaml", file=sys.stderr)
    if analysis["industry_confidence"] < 0.7:
        print(f"  ⚠ Low industry confidence ({analysis['industry_confidence']:.2f}) — please verify", file=sys.stderr)


if __name__ == "__main__":
    main()
