#!/usr/bin/env python3
"""
Health-article compliance auditor.

Scans a markdown article against three rule files:
  1. banned_phrases.yaml       — regex/literal patterns that must NOT appear
  2. required_sections.yaml    — patterns/structures that MUST appear
  3. authoritative_sources.yaml — whitelist/blacklist for external links

Exit codes:
  0  PASS
  1  FAIL (any HARD violation)
  2  Script error

Usage:
    python audit.py \\
        --article content/drafts/article-01.md \\
        --rules-dir skills/seo-health-compliance-auditor/rules/ \\
        --output content/audit_logs/

Example output: audit_logs/2026-04-18-article-01-audit.md
"""

import argparse
import json
import re
import sys
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import yaml


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class Violation:
    rule_id: str
    severity: str           # HARD or WARN
    category: str
    matched_text: str
    line_number: int
    context: str
    reason: str
    suggestion: str
    law: str = ""


@dataclass
class AuditResult:
    status: str             # PASS or FAIL
    article_path: str
    audit_date: str
    rules_checked: int = 0
    violations: List[Violation] = field(default_factory=list)
    warnings: List[Violation] = field(default_factory=list)

    @property
    def hard_violation_count(self) -> int:
        return sum(1 for v in self.violations if v.severity == "HARD")

    @property
    def warn_count(self) -> int:
        return len(self.warnings)


# ---------------------------------------------------------------------------
# Article loading
# ---------------------------------------------------------------------------

def load_article(path: Path) -> tuple[str, Dict[str, Any]]:
    """Return (body, frontmatter_dict). Strips YAML frontmatter if present."""
    content = path.read_text(encoding="utf-8")
    frontmatter = {}
    body = content

    # Detect YAML frontmatter
    if content.startswith("---\n"):
        end = content.find("\n---\n", 4)
        if end > 0:
            fm_text = content[4:end]
            try:
                frontmatter = yaml.safe_load(fm_text) or {}
            except yaml.YAMLError:
                frontmatter = {}
            body = content[end + 5:]
    return body, frontmatter


def extract_links(body: str) -> List[str]:
    """Extract all external http(s) links from markdown."""
    # Matches [text](url) and bare URLs
    md_links = re.findall(r"\]\((https?://[^\s)]+)\)", body)
    bare_links = re.findall(r"(?<![\(\[])(?:https?://[^\s)\]]+)", body)
    return list(set(md_links + bare_links))


# ---------------------------------------------------------------------------
# Check 1: banned phrases
# ---------------------------------------------------------------------------

def check_banned_phrases(body: str, rules: List[Dict]) -> List[Violation]:
    violations = []
    lines = body.split("\n")
    for rule in rules:
        pattern = rule["pattern"]
        ptype = rule.get("pattern_type", "literal")
        if ptype == "literal":
            regex = re.compile(re.escape(pattern))
        else:
            regex = re.compile(pattern)

        for lineno, line in enumerate(lines, 1):
            m = regex.search(line)
            if m:
                # Collect 40-char context around match
                start = max(0, m.start() - 20)
                end_ = min(len(line), m.end() + 20)
                context = line[start:end_].strip()
                violations.append(Violation(
                    rule_id=rule["id"],
                    severity=rule["severity"],
                    category=rule.get("category", ""),
                    matched_text=m.group(0),
                    line_number=lineno,
                    context=context,
                    reason=rule.get("reason", ""),
                    suggestion=rule.get("suggestion", ""),
                    law=rule.get("law", ""),
                ))
    return violations


# ---------------------------------------------------------------------------
# Check 2: required sections
# ---------------------------------------------------------------------------

def check_required_sections(body: str, frontmatter: Dict, rules: Dict) -> List[Violation]:
    violations = []
    category = (frontmatter.get("category") or "").lower()

    for rule in rules.get("required_sections", []):
        # Conditional rules (e.g. only for 身心靈 articles)
        applies_when = rule.get("applies_when")
        if applies_when:
            needed_keywords = applies_when.get("category_contains", [])
            if not any(k.lower() in category for k in needed_keywords):
                # Also check if article body mentions these keywords
                if not any(k in body for k in needed_keywords):
                    continue  # rule doesn't apply to this article

        patterns = rule["patterns"]
        min_matches = rule.get("min_matches", 1)
        matches = sum(1 for p in patterns if p in body)
        if matches < min_matches:
            violations.append(Violation(
                rule_id=rule["id"],
                severity=rule["severity"],
                category="必備結構缺失",
                matched_text=rule["name"],
                line_number=0,
                context=f"應有 {min_matches} 個相關 pattern，實際只找到 {matches}",
                reason=rule.get("reason", ""),
                suggestion=f"請加入區塊：{rule['name']}。" + rule.get("location_hint", ""),
            ))

    # Length checks
    length = rules.get("length_requirements", {})
    char_count = len(body)
    if length.get("total_min") and char_count < length["total_min"]:
        violations.append(Violation(
            rule_id="L001",
            severity="HARD",
            category="長度不足",
            matched_text=f"{char_count} 字",
            line_number=0,
            context=f"文章字數 {char_count}，低於最低要求 {length['total_min']}",
            reason="健康類文章需要足夠深度",
            suggestion=f"補充內容至少 {length['total_min'] - char_count} 字",
        ))
    if length.get("total_max") and char_count > length["total_max"]:
        violations.append(Violation(
            rule_id="L002",
            severity="WARN",
            category="長度超標",
            matched_text=f"{char_count} 字",
            line_number=0,
            context=f"文章字數 {char_count}，超過建議值 {length['total_max']}",
            reason="過長可能影響閱讀體驗",
            suggestion="考慮精簡",
        ))

    return violations


# ---------------------------------------------------------------------------
# Check 3: authoritative sources
# ---------------------------------------------------------------------------

def check_sources(body: str, rules: Dict) -> List[Violation]:
    violations = []
    links = extract_links(body)
    domains = [urlparse(url).netloc.lower().lstrip("www.") for url in links]
    # Strip www. prefix
    domains = [d.replace("www.", "") for d in domains]

    def _matches_any(domain: str, candidates: List[str]) -> bool:
        return any(c in domain for c in candidates)

    # Count TW government
    tw_gov_count = sum(
        1 for d in domains
        if _matches_any(d, rules.get("taiwan_gov", []))
    )
    # Count international authority
    intl_count = sum(
        1 for d in domains
        if _matches_any(d, rules.get("international_authority", []))
    )
    # Check blacklist
    blacklisted = [
        d for d in domains
        if _matches_any(d, rules.get("blacklist", []))
    ]
    # Count warn list
    warn_list_hits = [
        d for d in domains
        if _matches_any(d, rules.get("warn_list", []))
    ]

    audit_rules = rules.get("audit_rules", {})
    min_tw = audit_rules.get("min_taiwan_gov", 1)
    min_intl = audit_rules.get("min_international", 1)

    if tw_gov_count < min_tw:
        violations.append(Violation(
            rule_id="D001",
            severity="HARD",
            category="引用不足",
            matched_text=f"找到 {tw_gov_count} 個台灣政府網站引用",
            line_number=0,
            context=f"要求 ≥ {min_tw}",
            reason="健康類文章需引用台灣權威來源（衛福部、健康署等）",
            suggestion="加入至少 1 個 mohw.gov.tw / hpa.gov.tw / fda.gov.tw 的引用",
        ))

    if intl_count < min_intl:
        violations.append(Violation(
            rule_id="D002",
            severity="HARD",
            category="引用不足",
            matched_text=f"找到 {intl_count} 個國際權威引用",
            line_number=0,
            context=f"要求 ≥ {min_intl}",
            reason="需有國際權威佐證（NIH、WHO、Mayo Clinic 等）",
            suggestion="加入至少 1 個 Wikipedia / NIH / Mayo Clinic 等國際權威引用",
        ))

    for bad_domain in blacklisted:
        violations.append(Violation(
            rule_id="D003",
            severity="HARD",
            category="禁用來源",
            matched_text=bad_domain,
            line_number=0,
            context=f"黑名單網域：{bad_domain}",
            reason="來源列於黑名單（中國內容農場、未審查預印本等）",
            suggestion=f"移除來自 {bad_domain} 的引用，改為權威來源",
        ))

    warn_threshold = audit_rules.get("warn_threshold", 3)
    if len(warn_list_hits) > warn_threshold:
        violations.append(Violation(
            rule_id="D004",
            severity="WARN",
            category="來源品質",
            matched_text=f"{len(warn_list_hits)} 個商業健康媒體引用",
            line_number=0,
            context=f"超過警告閾值 {warn_threshold}",
            reason="商業健康媒體有簽名專業文可用，但過多依賴會影響權威性",
            suggestion="替換部分為 .gov 或 NIH 等更權威來源",
        ))

    return violations


# ---------------------------------------------------------------------------
# Report rendering
# ---------------------------------------------------------------------------

def render_report(result: AuditResult, article_path: Path) -> str:
    lines = []
    lines.append(f"# 稽核報告 — {article_path.name}")
    lines.append("")
    lines.append(f"**稽核時間**：{result.audit_date}")
    lines.append(f"**稽核版本**：audit.py v0.1.0")
    lines.append(f"**總體結果**：**{result.status}**")
    lines.append("")
    lines.append(f"- 規則檢查數：{result.rules_checked}")
    lines.append(f"- 硬違規：{result.hard_violation_count}")
    lines.append(f"- 警告：{result.warn_count}")
    lines.append("")

    if result.status == "PASS":
        lines.append("✅ **通過**。可以送 publisher 發文。")
        lines.append("")
        lines.append("請在文章 frontmatter 加入：")
        lines.append("```yaml")
        lines.append(f"audit_status: PASS")
        lines.append(f"audit_date: {result.audit_date}")
        lines.append(f"audit_version: 0.1.0")
        lines.append("```")
    else:
        lines.append("🔴 **不通過**。以下違規必須修正才能發文：")
        lines.append("")
        for v in result.violations:
            if v.severity != "HARD":
                continue
            lines.append(f"### {v.rule_id} — {v.category}")
            lines.append(f"- **嚴重度**：HARD（擋下）")
            if v.law:
                lines.append(f"- **對應法規**：{v.law}")
            if v.line_number > 0:
                lines.append(f"- **行號**：第 {v.line_number} 行")
            lines.append(f"- **匹配**：`{v.matched_text}`")
            if v.context:
                lines.append(f"- **上下文**：「{v.context}」")
            lines.append(f"- **原因**：{v.reason}")
            lines.append(f"- **建議**：{v.suggestion}")
            lines.append("")

    if result.warnings:
        lines.append("## ⚠️ 警告（不擋下，但建議處理）")
        lines.append("")
        for v in result.warnings:
            lines.append(f"- **{v.rule_id}**：{v.matched_text} — {v.reason}")
            lines.append(f"  - 建議：{v.suggestion}")
        lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--article", required=True, help="Markdown article to audit")
    parser.add_argument("--rules-dir", required=True, help="Directory containing YAML rule files")
    parser.add_argument("--output", required=True, help="Directory to write audit report")
    parser.add_argument("--json", action="store_true", help="Also output JSON result")
    args = parser.parse_args()

    article_path = Path(args.article)
    if not article_path.exists():
        print(f"ERROR: article not found: {article_path}", file=sys.stderr)
        sys.exit(2)

    rules_dir = Path(args.rules_dir)
    try:
        banned = yaml.safe_load((rules_dir / "banned_phrases.yaml").read_text(encoding="utf-8"))
        sections = yaml.safe_load((rules_dir / "required_sections.yaml").read_text(encoding="utf-8"))
        sources = yaml.safe_load((rules_dir / "authoritative_sources.yaml").read_text(encoding="utf-8"))
    except (FileNotFoundError, yaml.YAMLError) as e:
        print(f"ERROR loading rules: {e}", file=sys.stderr)
        sys.exit(2)

    body, frontmatter = load_article(article_path)

    # Run all three checks
    banned_rules = banned.get("rules", [])
    v1 = check_banned_phrases(body, banned_rules)
    v2 = check_required_sections(body, frontmatter, sections)
    v3 = check_sources(body, sources)

    all_violations = v1 + v2 + v3
    hard = [v for v in all_violations if v.severity == "HARD"]
    warns = [v for v in all_violations if v.severity == "WARN"]

    result = AuditResult(
        status="PASS" if not hard else "FAIL",
        article_path=str(article_path),
        audit_date=time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime()),
        rules_checked=len(banned_rules) + len(sections.get("required_sections", [])) + 4,
        violations=hard,
        warnings=warns,
    )

    # Write report
    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)
    slug = article_path.stem
    date_prefix = time.strftime("%Y-%m-%d")
    report_path = out_dir / f"{date_prefix}-{slug}-audit.md"
    report_path.write_text(render_report(result, article_path), encoding="utf-8")

    if args.json:
        json_path = out_dir / f"{date_prefix}-{slug}-audit.json"
        json_path.write_text(
            json.dumps({
                "status": result.status,
                "hard_violation_count": result.hard_violation_count,
                "warn_count": result.warn_count,
                "violations": [asdict(v) for v in result.violations],
                "warnings": [asdict(v) for v in result.warnings],
            }, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    # CLI summary
    print(f"\n{'='*60}", file=sys.stderr)
    print(f"結果：{result.status}", file=sys.stderr)
    print(f"硬違規：{result.hard_violation_count}", file=sys.stderr)
    print(f"警告：{result.warn_count}", file=sys.stderr)
    print(f"報告：{report_path}", file=sys.stderr)
    print(f"{'='*60}", file=sys.stderr)

    sys.exit(0 if result.status == "PASS" else 1)


if __name__ == "__main__":
    main()
