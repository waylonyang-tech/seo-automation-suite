---
name: seo-content-detector
description: "Use this skill to automatically detect stale or underperforming articles that need updating. Scans the entire published content library daily (or on schedule appropriate to content volume) against 5 health signals: publish date, broken internal/external links, keyword ranking drops, and traffic decline. Flags only articles triggering ≥2 signals to avoid alert fatigue. Outputs a prioritized update queue consumed by seo-article-writer. Triggers: '偵測過時文章', 'content health check', '找需要更新的文章', 'stale content scan'. This is the 'maintenance' counterpart to seo-keyword-research's 'new content' planning."
version: 0.1.0
author: "SEO Automation Pipeline"
---

# Content Detector — 過時內容自動偵測

## 目的

自動掃描整個已發布的內容庫，找出**需要更新**的文章，產出一份「待更新清單」送審核。
對應的是**維護流程**，不是新文章規劃——這件事如果靠人力，500 篇文章每月巡一次就吃掉整整一週。

---

## 核心哲學（重要）

1. **多訊號 AND，不是 OR**：同時符合 ≥2 個健康度訊號才標記，避免警報疲勞。
2. **偵測 ≠ 更新**：這個 Skill 只產出清單，絕不直接改文章。改文章是 `seo-article-writer` 的事。
3. **每日跑，但只推播有變化的**：今天新標記 / 今天解決 才通知，已經在清單上的不重複打擾。
4. **門檻可調**：初期從寬鬆標準開始，跑一個月後依實際命中率調整。

---

## 執行前必備資訊

讀 `config/site.yaml`，確認有以下欄位：

| 欄位 | 用途 |
|------|------|
| `site.domain` | 目標網域 |
| `wordpress.base_url` | 用 WP REST API 撈文章清單 |
| `analytics.ga4_property_id` | 流量訊號 |
| `analytics.gsc_site_url` | 排名訊號 |
| `detector.thresholds`（新增） | 五個訊號的門檻 |

若 `detector.thresholds` 不存在，使用 Ohya Content Evo 的預設值（見下）。

---

## 五個健康度訊號

| # | 訊號 | 預設門檻 | 權重 | 資料來源 |
|---|------|---------|-----|---------|
| S1 | 發布/更新時間老舊 | ≥ 180 天未更新 | 高 | WP REST API `modified` 欄位 |
| S2 | 內部連結失效 | 文內任一連結 HTTP 4xx/5xx | 高 | 爬 HTML + HEAD request |
| S3 | 外部連結失效 | 參考來源無法存取 | 中 | 同上，但只掃外部 domain |
| S4 | 關鍵字排名下滑 | 主要 query 下降 ≥ 5 位（7 天 vs 28 天） | 高 | GSC API |
| S5 | 流量下降 | 近 30 天 sessions 較前 30 天 ≤ -20% | 中 | GA4 API |

### 權重如何換算成分數？

- 高權重訊號：觸發 = 2 分
- 中權重訊號：觸發 = 1 分
- **總分 ≥ 3 分才進入待更新清單**

這個換算讓「1 個高訊號 + 1 個中訊號」（2+1=3，入選）比「1 個高訊號單獨觸發」（2<3，不入選）更顯著——和 Ohya 的「≥2 個訊號才標記」方向一致，但更細緻。

---

## 執行流程

### Step 1：撈全站已發布文章

```bash
python scripts/wp_article_list.py \
  --base-url "$WP_BASE_URL" \
  --output data/articles.json
```

產出 `articles.json` 結構：
```json
[
  {
    "post_id": 1234,
    "url": "https://example.com.tw/blog/seo-basics/",
    "title": "...",
    "published": "2025-08-10T00:00:00Z",
    "modified": "2025-10-01T00:00:00Z",
    "categories": ["seo"],
    "author_id": 1
  }
]
```

### Step 2：為每篇文章跑五個訊號

```bash
python scripts/detect_signals.py \
  --articles data/articles.json \
  --config config/site.yaml \
  --output data/signals.json
```

`detect_signals.py` 的子邏輯：

- **S1（時間）**：`(now - modified).days >= threshold_days`
- **S2/S3（連結）**：
  - 抓每篇文章的 HTML
  - 解析所有 `<a href>`，分內部/外部
  - 每個連結做 HEAD request，timeout 5 秒
  - 4xx/5xx 記錄到該文章的 `broken_links` list
  - 快取結果 24 小時（避免重複打）
- **S4（排名）**：
  - GSC API 抓該文 URL 過去 7 天 + 前 28 天的 top 10 query 平均 position
  - 若任一主要 query 下降 ≥ 5 位，觸發
  - **至少 100 次 impression 的 query 才算**（噪音過濾）
- **S5（流量）**：
  - GA4 API 抓該 landing page 近 30 天 vs 前 30 天 sessions
  - 若跌幅 ≥ 20% 且近 30 天 sessions ≥ 50（低流量文章跌 20% 不具統計意義）

### Step 3：計分、排序、產出清單

```bash
python scripts/rank_updates.py \
  --signals data/signals.json \
  --min-score 3 \
  --output reports/detector/YYYY-MM-DD.md
```

每篇入選文章產出一個 record：
```yaml
- post_id: 1234
  url: "/blog/seo-basics/"
  title: "SEO 基礎教學"
  score: 4
  signals_triggered:
    - id: S1
      detail: "modified 195 天前（>180）"
    - id: S4
      detail: "主要 query 'seo 教學' 從 #3 → #11（-8 位）"
  primary_reason: "ranking_drop"  # S4 優先級最高
  last_checked: "2026-04-17"
  first_flagged: "2026-04-17"
  update_priority: "P0"  # P0 = score ≥5, P1 = score 3-4
  recommended_action: "重寫排名下降的主要 query 區段 + 更新過時連結"
```

### Step 4：Diff 與去重

讀取上次跑的 `reports/detector/latest.md`（symlink 指向最新一份），對比：

- **新標記**（今天有、昨天沒有）→ 通知
- **解除**（昨天有、今天沒有）→ 記錄但不通知
- **持續**（兩天都有）→ 不通知（避免噪音）

### Step 5：通知（Discord / Slack / Email）

**只通知新標記**。訊息格式：

```
🔔 今日內容健康度掃描完成

發現 3 篇文章需要更新（新標記）：

1. 🔴 P0 《SEO 基礎教學》
   - score: 4
   - 主因：排名下降
   - https://example.com.tw/blog/seo-basics/

2. 🟡 P1 《...》
   ...

→ 完整清單：[GitHub report 連結]
→ 要排進更新流程？Reply 👍
```

管道是 Discord webhook / Slack webhook / Email，擇一即可。**預設關閉自動通知**，config 啟用才發。

### Step 6：Git commit

```bash
git add reports/detector/ data/
git commit -m "detect: content scan $(date +%Y-%m-%d) - flagged N articles

[skill:seo-content-detector]"
```

---

## 與其他 Skill 的互動

```
seo-content-detector（本 Skill，每日跑）
        │
        │ 產出 reports/detector/YYYY-MM-DD.md
        ▼
    人類審核（Discord reaction / GitHub PR）
        │
        │ 核准的 post_id 進入 content/updates/ 工單
        ▼
seo-article-writer（Diff Mode，針對單篇做差異化更新）
        │
        ▼
seo-wordpress-publisher（更新而非新建，帶 post_id）
```

**關鍵**：detector 絕不繞過人工審核直接觸發 writer。這是安全邊界。

---

## 與 seo-keyword-research 的分工

| Skill | 面向 | 輸入 | 輸出 |
|-------|------|------|------|
| keyword-research | 新文章規劃 | 網域 + 競品 | 30 篇新題目清單 |
| **content-detector** | **舊文章維護** | **已發布文章清單** | **待更新文章清單** |

兩者週期不同：
- keyword-research 每月一次（規劃用）
- content-detector 每日跑（監控用）

---

## 排程建議（依內容量）

| 內容數量 | 建議頻率 | Cron |
|---------|---------|------|
| < 100 篇 | 每月一次 | `0 2 1 * *` |
| 100–500 篇 | 每週一次 | `0 2 * * 1` |
| ≥ 500 篇 | 每日一次 | `0 2 * * *` |

在 `config/site.yaml` 的 `detector.schedule` 設定，GitHub Actions workflow 會讀取。

---

## 成本控制

每日跑 500 篇會用到：

- GA4 API：免費（每 property 每日 200K queries）
- GSC API：免費（但有 50 queries/second rate limit）
- 連結檢查：每篇平均 20 個連結，HEAD request 非常便宜
- LLM tokens：0（本 Skill 純規則，不呼叫 LLM）

**這是整個 pipeline 裡最便宜的 Skill**，適合高頻執行。

---

## 失敗處理

- GA4 / GSC 偶發 500 錯誤：指數退避，重試 3 次後跳過該訊號（其他訊號照跑）
- 連結檢查超時：記錄為 `check_failed`，不算觸發
- 整批 articles 中有部分 404：記錄到 log，不中斷流程
- 若今日沒有任何新標記：**不通知**（安靜是好事）

---

## 品質自我檢查

每週跑完後（`seo-meta-supervisor` 會讀）：

- [ ] 標記命中率：被標記的文章實際更新後，30 天流量/排名是否回升？
  - 目標 > 60%。若低於 40%，門檻設太鬆，要調嚴
- [ ] 漏報率：meta-supervisor 回頭看那些「排名暴跌」但從未被 detector 標記的文章
  - 目標 < 10%
- [ ] 警報疲勞指數：每週新標記數
  - 目標 < 內容總量 × 5%

這些指標寫入報告 metadata，供 meta-supervisor 判斷是否要調整 SKILL.md 的門檻值。

---

## 相關檔案

- `scripts/wp_article_list.py` — 撈 WP 文章清單
- `scripts/detect_signals.py` — 五訊號檢測核心
- `scripts/rank_updates.py` — 計分排序產報告
- `scripts/notify.py` — Discord/Slack/Email 通知
- `templates/report_template.md` — 報告樣板
- `templates/notification_template.md` — 通知訊息樣板
