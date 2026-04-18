---
name: seo-performance-analyzer
description: "Use this skill to generate weekly SEO performance reports combining GA4 traffic and GSC query/page data. Joins data on URL, highlights top performers and opportunities (high-impression-low-CTR queries, page 2 rankings). Critically, overlays 'update events' from content/published/*.md update_history onto the timeline so we can measure whether updates actually worked. Triggers: '週報', 'weekly report', 'GA4 分析', 'GSC 表現', '更新效果分析'. Also serves as the data backend for seo-content-detector (S4/S5 signals). Status: SPEC (Phase 4)."
version: 0.2.0-spec
status: spec
---

# Performance Analyzer — GA4 + GSC + 更新事件時間軸 (Phase 4)

## 三個資料面向

1. **GA4**：流量、轉換、使用者行為
2. **GSC**：query、impressions、CTR、position
3. **更新事件**（本版新增）：從 `content/published/*.md` 的 `update_history` frontmatter 讀取，標註到時間軸上

---

## 資料來源

### GA4 Data API
- SDK: `google-analytics-data`
- Metrics: `sessions`, `engagedSessions`, `conversions`, `averageSessionDuration`
- Dimension: `landingPage`, `sessionSource`

### Google Search Console API
- SDK: `google-api-python-client` + `searchconsole`
- **資料延遲 2–3 天**，週報排 **週三** 跑
- 單次 query ≤ 25,000 rows

### 更新事件
掃 `content/published/**/*.md` 的 frontmatter，抽出：
```yaml
update_history:
  - date: "2026-04-17"
    reason: "..."
    sections_changed: 3
```

---

## 分析輸出（三部分）

### Part 1：本週表現總覽

- 整體 sessions / impressions / clicks 週對週
- Top 10 文章 by traffic
- Top 10 新增 query

### Part 2：機會清單

- 🎯 **CTR opportunity**：impressions > 500 但 CTR < 1%（改 title 動作）
- 🏁 **Near page 1**：有 query 排 11–20（推一把就進首頁）
- 📉 **Declining**：clicks 週減 > 30%（需警示）
- 💤 **Sleeping**：發布 > 30 天但 clicks < 5（考慮下架或合併）

### Part 3：更新效果分析（本版新增）

對每個在**過去 90 天內更新過**的文章，計算：

| 指標 | 更新前 30 天 | 更新後 30 天 | 變化 |
|------|-------------|-------------|------|
| Sessions | X | Y | +/-Z% |
| 主要 query 平均排名 | #A | #B | +/-C |
| Impressions | X | Y | +/-Z% |
| CTR | X% | Y% | +/-Zpp |

**更新成功率定義**：主要 query 排名上升 ≥ 2 位 **或** sessions 上升 ≥ 15% = 成功。

這個指標匯總後寫入報告尾端，`seo-meta-supervisor` 會讀取。

**為何這很重要**：沒有這個迴路，我們無法知道「更新到底有沒有用」。做了更新但效果差的文章，應該回頭檢查：
- 是 detector 誤判？（該文沒問題）
- 是 writer 改爛？（新內容反而更差）
- 是 WordPress 那邊出狀況？（modified 沒更新、robots 被擋）

---

## 雙用途：也服務 content-detector

`seo-content-detector` 的 S4 / S5 訊號本質上就是 GSC/GA4 的 delta 查詢。

本 Skill 的腳本模組應該設計成**兩種呼叫模式**：
1. 週報模式：掃全站、算所有指標
2. 單頁模式：給 detector 呼叫，回傳單一 URL 的 S4 / S5 判定

共用 `scripts/ga4_client.py` 和 `scripts/gsc_client.py`。

---

## 輸出

`reports/weekly/YYYY-WW.md`

---

## 待實作

- `scripts/ga4_client.py`（供 detector + analyzer 共用）
- `scripts/gsc_client.py`（供 detector + analyzer 共用）
- `scripts/url_normalizer.py` — join GA4 vs GSC vs WP 資料時，URL 必須正規化（尾斜線、query string、protocol）
- `scripts/update_event_tracker.py` — 讀 update_history + 比對前後表現
- `scripts/weekly_report.py` — 主腳本
