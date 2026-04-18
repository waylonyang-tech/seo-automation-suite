---
name: seo-article-writer
description: "Use this skill to write SEO articles in two distinct modes: (1) NEW mode — create a full new article from a seo-keyword-research topic block; (2) UPDATE mode — generate a differential update for an existing flagged article from seo-content-detector, preserving high-performing sections and only rewriting what needs to change. Outputs traditional Chinese content with English slug, EEAT structure, FAQ schema. Triggers: '撰寫 SEO 文章', '更新文章', 'write article', 'update article diff'. Status: SPEC (to implement Phase 2)."
version: 0.2.0-spec
status: spec
---

# SEO Article Writer — 雙模式

> Phase 2 Skill。規格已定稿，scripts 待實作。

本 Skill 有兩個模式，輸入來源不同、行為不同、輸出也不同。**不要混用**。

---

## 🆕 Mode A：NEW（新文章）

### 何時用
- 輸入來源：`seo-keyword-research` 產出的 30 篇選題之一
- 觸發語：「寫 T001」「根據選題清單寫新文章」

### 輸入
單一 topic block：
```yaml
id: T001
title_tentative: "..."
target_keyword: "..."
secondary_keywords: [...]
outline_skeleton: [...]
eeat_angle: "..."
internal_link_candidates: [...]
```

### 輸出
`content/drafts/YYYY-MM-DD-{slug}.md`

frontmatter 完整版（`status: draft`，尚未發布）：
```yaml
---
mode: new
title: "..."
slug: "what-is-seo-2026-beginners-guide"
meta_description: "..."
primary_keyword: "..."
secondary_keywords: [...]
author: "張三"
published_at: null
updated_at: null
wordpress_post_id: null
status: draft
from_topic_id: T001
schema: [Article, FAQPage]
eeat_signals:
  experience: "..."
  expertise: "..."
  authoritativeness: "..."
  trustworthiness: "..."
---
```

---

## 🔄 Mode B：UPDATE（差異化更新）

### 何時用
- 輸入來源：`seo-content-detector` 標記為需要更新的單一文章
- 觸發語：「更新 post_id 1234」「根據偵測報告處理文章」

### 哲學（關鍵）

> **保留原本表現好的段落，只改要改的。**

AI 重寫舊文章最大的風險是把好內容改爛。因此這個模式**預設是 diff，不是 rewrite**。

### 輸入
1. 原文（透過 WP REST API 抓 `GET /wp-json/wp/v2/posts/{id}`）
2. detector 的標記原因（signals_triggered）
3. keyword-research 最新的競品與 query 資料（若有）

### 執行步驟

**Step 1：載入原文並分段**
```python
# 用 markdown parser 拆成段落樹
sections = parse_to_sections(original_html)
# 每段標註：h_level, text, internal_links, external_links, word_count
```

**Step 2：為每段打標籤**
針對每個 section，標註為：
- `PROTECTED` — 不能動。判斷條件：
  - 有 Featured Snippet 擷取過（GSC 資料驗證）
  - 有高頻內連指向（被其他文章引用 ≥ 3 次）
  - E-E-A-T 核心段（案例故事、作者見解、引用權威來源）
- `STALE` — 必須更新。判斷條件：
  - 含觸發 S1–S5 的具體內容（例：某 query 排名暴跌，對應的段落）
  - 含失效的外部連結（S2/S3）
  - 含具體年份但已過時（2024、去年、上季）
- `FLEXIBLE` — 可改可不改。預設保留。

**Step 3：只對 STALE 段落生成新版本**
保留 PROTECTED 和 FLEXIBLE 不動，STALE 段落獨立產出新版本。

**Step 4：輸出 diff 文件**
`content/updates/YYYY-MM-DD-{post_id}-{slug}.md`：

```yaml
---
mode: update
wordpress_post_id: 1234
original_slug: "seo-basics"
original_modified: "2025-08-10T00:00:00Z"
proposed_modified: "2026-04-17"
update_reasons:
  - "S4: query 'seo 教學' dropped from #3 to #11"
  - "S2: 2 broken internal links"
status: awaiting_review
changes_summary:
  sections_protected: 5
  sections_unchanged: 3
  sections_rewritten: 2
  sections_added: 1
---

# 更新差異（human-reviewable diff）

## ✅ 保留（PROTECTED）
- H2「什麼是 SEO」段落（有 featured snippet 擷取）
- H2「實際案例：XX 公司的 SEO 改造」（E-E-A-T 核心，保留作者經驗）

## 🔴 將被替換（STALE → NEW）

### 原段落 H2「常見 SEO 工具推薦」
（原內容…250 字）

**替換為：**

### 新段落 H2「2026 最新 SEO 工具比較」
（新內容…350 字）

**原因**：S1 時間老舊 + S2 內部連結失效（兩個工具站點已關閉）

## ➕ 新增段落

### H2「AI Overview 對 SEO 的影響」
（...因為競品新加了這段，是新的 content gap）
```

### 人類審核介面

檔案進 `content/updates/` 後，審核者開 PR review，可以：
- 全部接受 → publisher 執行
- 個別駁回某段落 → writer 重跑該段
- 全部駁回 → 關 PR，detector 下次跑仍會標記（不會無限重試）

---

## 共用規則（兩個模式都要遵守）

### EEAT 硬性閘門（不過就退回）

#### 文章結構（強制模板）

Google 和 AI 搜尋都偏好可預測的結構。所有 NEW 模式產出的文章必須包含：

- [ ] **Introduction**（300–500 字）
  - 前 100 字就出現主關鍵字
  - 點出讀者的「痛點」或「疑問」
  - 承諾這篇能解決什麼（本文將給你…）
- [ ] **Key Takeaways**（3–5 個 bullet）
  - 放在 introduction 後、H2 內容前
  - 每個 bullet 一行、15–25 字
  - 這區塊是 featured snippet 和 AI Overview 的「餵食區」
- [ ] **主體內容**（1,800–2,500 字）
  - 2–4 個 H2，每個 H2 下 2–3 個 H3
  - H2 標題含主關鍵字或次要關鍵字變體
  - 每個 H2 區塊 400–800 字
- [ ] **FAQ 區段**（5–7 個 Q&A）
  - 每個答案 60–120 字（適合 PAA 擷取）
  - 必須用 FAQPage schema（JSON-LD）
- [ ] **Conclusion / Next Steps**（100–200 字）
  - 呼籲行動（read more、try our tool 等）

總字數目標 **2,500–3,000 字**（AutoSEO 的文章都在這個區間，實測對 Google 友善）。

#### 外部連結權威性（硬規則）

- [ ] ≥ 2 個外部權威來源引用，**其中至少 1 個必須來自以下類別**：
  - `.gov` 官方網站
  - `.edu` 學術機構
  - Wikipedia
  - 國際公認的標準組織（ISO、W3C、NIST、WHO 等）
  - 產業頂級期刊或年報（Gartner、Forrester、McKinsey 等）
- [ ] 禁止引用的類型：
  - ❌ 競品自家的部落格
  - ❌ 無署名的 Medium 文章
  - ❌ 其他 AI 生成內容農場
  - ❌ 明顯的 PBN（域名年齡 < 2 年且內容單薄）

#### 其他 EEAT 基本款

- [ ] 作者 bio 與 schema.org/Person 標記
- [ ] ≥ 1 個第一人稱「我們」或「我」的經驗段落
- [ ] `datePublished` + `dateModified` 正確
- [ ] ≥ 3 個內連到其他站內文章（錨文字自然、不堆疊關鍵字）
- [ ] meta description ≤ 158 字元、含主關鍵字
- [ ] 圖片 alt text 自然、含關鍵字但不堆疊
- [ ] 主關鍵字密度 0.8–1.5%（過高視為 keyword stuffing）

**硬閘門不過就不能 commit**，不是警告而已。閘門檢查由 `scripts/eeat_gate.py` 自動跑，回傳具體哪一項沒過，writer 重試該項目。

---

## 產業 Prompt 分層（Industry-Specific Prompts）

**為什麼要分層**：單一萬能 prompt 產出的文章會「通用化」——一篇關於 peptide 儲存的文章和一篇關於新創財務預測的文章如果用同一套 prompt，會讀起來都像「AI 通用文」。分層的做法是**按產業維護 3–5 個 prompt 變體**，抓住每個產業的特殊性。

### 產業分類

在 `config/site.yaml` 的 `brand.industry` 欄位，必須選以下其中一個：

| industry key | 說明 | 典型主題 |
|--------------|------|---------|
| `health` | 健康、醫療、保健品、寵物健康 | 成分、使用方式、副作用、研究依據 |
| `finance` | 金融、保險、投資、新創資金 | 計算、模型、法規、風險 |
| `tech_b2b` | SaaS、API、開發工具 | 架構、整合、成本、比較 |
| `ecommerce` | 電商、零售、商品評測 | 選購、使用、比較、保養 |
| `legal` | 法律、合約、合規 | 程序、條文、案例、專業建議 |
| `local_services` | 地區服務（裝修、清潔、維修） | 流程、報價、選商家 |
| `education` | 學習、課程、技能 | 步驟、教學、認證、職涯 |
| `default` | 無法歸類 | 通用結構 |

### 每個產業的 prompt 文件結構

```
skills/seo-article-writer/prompts/
├── _base.md              # 共用部分（EEAT 規則、結構要求）
├── health.md             # 健康產業專屬指引
├── finance.md
├── tech_b2b.md
├── ecommerce.md
├── legal.md
├── local_services.md
├── education.md
└── default.md
```

Writer 執行時：`final_prompt = _base.md + {industry}.md + topic_specific_context`

### 每個產業 prompt 要涵蓋的重點

**`health.md` 範例內容**：
- 必須引用 Wikipedia 或 WHO / NIH 的研究
- 不提供診斷或治療建議（YMYL 合規）
- 避免絕對化用詞（「治癒」「保證有效」）
- 引用時段：研究 ≤ 5 年內
- 禁止提及具體藥物劑量

**`finance.md` 範例內容**：
- 必須附免責聲明「本文不構成投資建議」
- 引用央行、交易所、會計準則委員會
- 數字要附單位和時間（「2025 Q4」「年化」）
- 包含具體公式或 calculator

**`tech_b2b.md` 範例內容**：
- 包含比較表格（至少 3 個競品）
- 有實作範例（code snippet 或 step-by-step）
- 引用官方 docs、RFC、開發者社群
- 避免行銷術語（「革命性」「顛覆式」）

**`ecommerce.md` 範例內容**：
- 每個推薦品項附價格區間和購買通路
- 優缺點要對稱（不只寫好處）
- 引用第三方評測（Consumer Reports、Wirecutter）
- 含「適合誰」「不適合誰」章節

### 初期建立策略

你不需要一次寫完 8 個產業。**先寫 `_base.md` + `default.md` + 你第一個客戶的產業**，其他產業遇到新客戶再寫。

### 待實作

- `prompts/_base.md` — 共用 EEAT 規則 + 結構模板
- `prompts/{industry}.md` — 8 個產業專屬（優先實作 default + 你目前客戶的 1–2 個產業）
- `scripts/prompt_assembler.py` — 組合 base + industry + topic 成最終 prompt


---

## Slug 規則
- 英文 kebab-case
- 用 `python-slugify` 處理中文 → 拼音 fallback
- 長度 ≤ 60 字元
- **UPDATE 模式不動 slug**（URL 不改，避免丟掉反向連結權重）

---

## 待實作

- [ ] `scripts/writer_new.py` — Mode A
- [ ] `scripts/writer_update.py` — Mode B 的 diff 引擎
- [ ] `scripts/section_tagger.py` — 段落分類（PROTECTED/STALE/FLEXIBLE）
- [ ] `scripts/eeat_gate.py` — 硬閘門檢查
- [ ] `scripts/slug_generator.py` — 中英 slug 產生
