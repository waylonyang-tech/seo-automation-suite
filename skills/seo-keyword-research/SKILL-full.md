---
name: seo-keyword-research
description: "Use this skill to plan NEW SEO articles: competitor content-gap analysis, seed keyword expansion, and a prioritized list of new topics with target keywords, search intent, and outline skeletons. Triggers: '關鍵字研究', 'keyword research', 'SEO 選題', 'content gap', '30 篇規劃', 'Ahrefs 分析'. DO NOT use this skill for maintaining existing articles — that job belongs to seo-content-detector (daily staleness scan) and seo-article-writer's UPDATE mode. This skill runs monthly for planning; detector runs daily for monitoring."
version: 0.2.0
author: "SEO Automation Pipeline"
---

# SEO Keyword Research & Topic Planning

## 目的

**規劃新文章**。針對使用者提供的網域：

1. 分析競品 content gap
2. 擴展種子關鍵字
3. 產出 30 篇新文章的主題清單，含目標關鍵字、搜尋意圖、難度、優先級

最終結果寫入 `reports/keyword-research/YYYY-MM-DD-{site}.md`，並 commit 到 Git。

## 跟其他 Skill 的分工

| Skill | 管哪件事 | 頻率 |
|-------|---------|------|
| **seo-keyword-research**（本）| 新文章規劃 | 每月 |
| seo-content-detector | 舊文章健康度偵測 | 每日 |
| seo-performance-analyzer | 已發布文章的流量/排名追蹤 | 每週 |

**舊文章的健檢**（找出哪些該更新）已經**完全交給 `seo-content-detector`**，本 Skill 不再處理。如果你在跑本 Skill 時發現自家排名下滑的文章，記錄到報告的「補充觀察」區塊即可，不要自行提出更新建議——那是 detector 的事。

---

## 執行前必備資訊

在開始前，確認使用者已提供以下資訊（沒有就逐一詢問）：

| 資訊 | 必填 | 說明 |
|------|------|------|
| 網站網域 | ✅ | 例：`example.com.tw` |
| 產業領域 | ✅ | 用來判斷搜尋意圖基準 |
| 目標地區/語言 | ✅ | 預設 `tw` / `zh-TW` |
| 競品網域 3–5 個 | ✅ | 用於 content gap 分析 |
| 核心種子關鍵字 5–10 個 | ✅ | 作為 keyword expansion 起點 |
| 資料來源 | ✅ | `ahrefs` / `dataforseo` / `gsc_only`（見下） |

---

## 資料來源選擇（重要）

Ahrefs API v2 已於 2025 年 11 月退役，**v3 僅 Enterprise 方案（約 $1,499/月）可用**。若使用者沒有 Enterprise 權限，提供三條路徑讓使用者選：

### 路徑 A：Ahrefs API v3（Enterprise）
- 環境變數：`AHREFS_API_TOKEN`
- 呼叫 `scripts/ahrefs_v3_client.py`
- 完整度最高，但每個 endpoint 最少 50 units/request

### 路徑 B：DataForSEO（推薦 MVP）
- 環境變數：`DATAFORSEO_LOGIN`、`DATAFORSEO_PASSWORD`
- 呼叫 `scripts/dataforseo_client.py`
- Pay-as-you-go，$50 起跳，SERP/Keyword 資料覆蓋度接近 Ahrefs
- **MVP 階段預設使用這個**

### 路徑 C：GSC + 手動匯出（零成本）
- 從 Google Search Console 匯出現有 query/page 資料
- 從 Ahrefs Webmaster Tools（免費，僅自家網域）手動匯 CSV
- 放到 `inputs/` 資料夾後呼叫 `scripts/csv_analyzer.py`
- 沒有競品資料，只做自家健檢

在開始執行前，**明確向使用者確認是哪一條路徑**，不要自行假設。

---

## 執行流程

### Step 0：Auto-Onboarding（新客戶第一次使用時跑）

**情境**：新客戶給你一個網址，你不想手動填 `config/site.yaml` 那一堆欄位。

流程：
1. 使用者貼上網址（例：`https://example.com.tw`）
2. 呼叫 `scripts/site_analyzer.py` 做四件事：
   - **爬首頁 + 5–10 個內頁**（用 Playwright 或 requests + BeautifulSoup）
   - **分析網站性質**：用 LLM 讀爬下來的內容，判斷：
     - 產業類別（對應 article-writer 的 industry key）
     - 目標讀者（B2B / B2C）
     - 主要賣什麼（產品？服務？資訊？）
     - 既有文章主題分布
   - **推測種子關鍵字**（5–10 個）
   - **推測競品網域**（3–5 個，用產業 + 地區搜尋）
3. 產出 `config/site.auto.yaml` 草稿
4. **給使用者看確認**（不直接覆蓋 site.yaml）

輸出格式：
```yaml
# Auto-generated onboarding draft — please review before moving to site.yaml
site:
  domain: "example.com.tw"
  detected_language: "zh-TW"
  detected_location: "Taiwan (2158)"

brand:
  industry: "tech_b2b"         # ← 自動判斷的
  industry_confidence: 0.82    # ← 0-1，低於 0.7 時人工確認
  target_audience: "B2B SaaS 企業的行銷主管"
  business_model: "SaaS 訂閱制 + 專業服務"
  # 需使用者補：作者資訊、既有文章清單

competitors_suggested:
  - domain: "competitor1.com"
    reason: "前 10 名自然搜尋結果"
  - domain: "competitor2.com"
    reason: "相同產業頂級品牌"

seed_keywords_suggested:
  - "marketing automation"
  - "行銷自動化工具"
  - "CRM 整合"

articles_detected:
  count: 48
  urls_sample:
    - "https://example.com.tw/blog/..."
  topic_clusters:
    - "行銷自動化（18 篇）"
    - "CRM 整合（12 篇）"
```

5. 使用者審閱後，把有信心的欄位貼到 `config/site.yaml` 正式啟用

**為什麼這步值得做**：AutoSEO 那類服務能讓客戶「貼網址就開跑」，關鍵就在這個 onboarding。對你的工作流程的好處是：
- 接新客戶時，從「填問卷」變成「看 AI 分析後確認」
- industry 欄位自動填好，article-writer 就能選到正確的 prompt 模板
- 避免使用者不知道怎麼選 industry、填錯分類

### Step 1：蒐集資料

根據路徑執行對應腳本。以 DataForSEO 為例：

```bash
python scripts/dataforseo_client.py \
  --domain example.com.tw \
  --competitors competitor1.com,competitor2.com,competitor3.com \
  --seed-keywords "seed1,seed2,seed3" \
  --location-code 2158 \
  --language-code zh-Hant \
  --output data/raw.json
```

蒐集的資料要涵蓋：

- 自家網站 organic keywords（含 position、volume、CPC）
- 每個競品的 top 100 organic keywords
- 自家 top pages 的 traffic estimate
- 種子關鍵字擴展（KD < 30 的 long-tail 優先）
- SERP features（Featured snippet、People Also Ask、AI Overview）

### Step 2：分析現有文章（可選，輕量）

> **本 Skill 預設只做「選題時順便看一下」**。全面的舊文章健檢交給 `seo-content-detector`。

如果使用者的資料來源有包含自家現有排名資料（路徑 B 或 C 有 own_keywords），可以輕量產出「排名落點分布」圖，幫選題時避免跟現有文章搶同一關鍵字（cannibalization）。但不要產出詳細的修改建議——那是 detector + writer 的範疇。

### Step 3：Content Gap 分析

對每個競品執行：

- 找出「競品排名 1–10，但我們完全沒排名」的 query
- 過濾條件：月搜量 ≥ 100、KD ≤ 40、搜尋意圖符合我們產業
- 按「搜尋量 × (1 / KD)」排序

### Step 4：搜尋意圖分類

每個候選關鍵字必須標註意圖：

| 意圖 | 標記 | 文章類型 |
|------|------|----------|
| Informational | `ℹ️ I` | 教學、What is、How to |
| Commercial | `🛒 C` | 比較、推薦、Best X |
| Transactional | `💰 T` | 價格、購買、折扣 |
| Navigational | `🧭 N` | 品牌查詢 |

### Step 5：產出 30 篇新題目

從 content gap + 種子擴展結果中，挑出 30 篇，每篇包含：

```yaml
- id: T001
  title_tentative: "（暫定標題）"
  target_keyword: "主要關鍵字"
  secondary_keywords: ["次要1", "次要2", "次要3"]
  search_volume: 1200
  kd: 15
  intent: "ℹ️ I"
  priority: "P0"  # P0=本月、P1=下月、P2=之後
  estimated_wordcount: 2000
  outline_skeleton:
    - H2: "問題定義"
    - H2: "解決方案 A"
    - H2: "解決方案 B"
    - H2: "如何選擇"
    - H2: "FAQ"
  eeat_angle: "要怎麼展現 Experience？例如：訪談 3 位實際使用者"
  internal_link_candidates:
    - "/existing-article-1/"
    - "/existing-article-2/"
  serp_features_to_win: ["featured_snippet", "paa"]
```

### Step 6：產出報告

使用 `templates/report_template.md` 生成 Markdown 報告，結構：

1. Executive Summary（3 段落，給人看的重點）
2. 現有文章健檢表（Markdown table）
3. 需要立刻處理的 5 個 quick wins
4. 30 篇新題目清單（依 priority 排序）
5. 下個月的行動建議
6. Raw data 路徑（附在檔案尾端）

存到 `reports/keyword-research/YYYY-MM-DD-{site}.md`。

### Step 7：Git commit

```bash
cd $REPO_ROOT
git add reports/ data/
git commit -m "feat(research): keyword research for {site} ({YYYY-MM-DD})

- Audited {N} existing articles
- Identified {N} quick wins
- Planned {N} new topics
- Data source: {source}

[skill:seo-keyword-research]"
git push
```

Commit message 結尾的 `[skill:xxx]` tag 會被 `seo-meta-supervisor` 讀取。

---

## 品質自我檢查

產出前檢查：

- [ ] 30 篇裡沒有重複或近似的 target_keyword
- [ ] 每篇都有標註 intent 和 priority
- [ ] Quick wins 至少 3 個且每個都有具體動作
- [ ] KD 分布合理（不要全部 > 50）
- [ ] 有標註內連建議（新舊文章互相串）
- [ ] SERP features 有掃過一輪

不合格就回到 Step 5 重跑。

---

## 失敗時的處理

- API 回 401：檢查環境變數是否正確載入
- API 回 429：加入 exponential backoff，記錄 retry 次數到 `logs/`
- 資料不足（自家網站排名 query < 10）：切換到「純選題模式」，跳過 Step 2
- 競品無法解析：記錄到 `logs/` 後繼續，在報告中註明

所有失敗都要寫入 `logs/keyword-research-YYYY-MM-DD.log`，meta-supervisor 會定期讀取。

---

## 相關檔案

- `scripts/dataforseo_client.py` — DataForSEO 呼叫
- `scripts/ahrefs_v3_client.py` — Ahrefs v3 呼叫
- `scripts/csv_analyzer.py` — 純 CSV 分析（零成本路徑）
- `templates/report_template.md` — 報告樣板
- `examples/sample_output.md` — 參考範例
