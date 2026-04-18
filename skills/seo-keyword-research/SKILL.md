---
name: seo-keyword-research
description: "Keyword research and topic selection using Ahrefs API v3 (or free GSC fallback). Outputs topics with query targets, volume, and outlines. Triggers: '關鍵字研究', '選題', 'keyword research', 'Ahrefs 分析'."
version: 0.4.1
status: active
---

# 關鍵字研究（手動模式）

> 手動階段。三條路徑依你的 Ahrefs 授權決定走哪條。
> 完整自動化版在 `SKILL-full.md`。

---

## 三條路徑，依你有什麼工具

| 路徑 | 成本 | 適合 | 產出品質 |
|------|------|------|---------|
| **A. 免費工具** | $0 | 第一個月驗證流程、沒訂閱 Ahrefs | 60% |
| **B. Ahrefs UI** | $129+/月 | 有訂閱但沒 API | 85% |
| **C. Ahrefs API v3** | $1,499/月起 | Enterprise 客戶 | 100%（可自動化） |

**我的建議**：
- 第一次跑先走 **A**，不要先花錢
- 跑 1–2 個月後評估效益 → 決定要不要升級
- **A 路徑就足以產出 3–5 篇有品質的選題**，不要被工具綁架

---

## 路徑 A：免費工具（預設）

### 用什麼

1. **Google Search Console**（你客戶網站已收錄的 query、排名、CTR）
2. **Ahrefs Webmaster Tools（AWT）**—— Ahrefs 的免費版
   - 只能看你自己驗證過的網域
   - 每月 1 次完整 crawl
   - 可以看 organic keywords、backlinks、site audit
3. **Google Trends**（驗證搜尋熱度）

### 選用
- **Ubersuggest** 免費版：每天 3 次關鍵字查詢
- **AnswerThePublic** 免費版：問題型關鍵字
- **Keywords Everywhere**（$1.25 起的 credits 制 Chrome 外掛）

### 操作順序

詳見 `MANUAL_SOP.md` 的「步驟 1：關鍵字研究」。

---

## 路徑 B：Ahrefs UI（有付費訂閱但沒 API）

Ahrefs 標準方案 $129/月（Lite）起，沒有 API 但 UI 功能完整。

### 比免費版多拿到的資料

1. **競品 Site Explorer**
   - Dashboard → 輸入競品網域 → Organic Keywords
   - 匯出 CSV，在試算表篩選 Volume > 100、KD < 30

2. **Content Gap**
   - Competitive Analysis → Content Gap
   - 輸入你客戶 + 3 家競品
   - 找「所有競品都排、你沒排」的 query

3. **Keyword Explorer 深度建議**
   - 輸入種子關鍵字
   - 看 Parent Topic、Questions、Also Talk About

### 操作建議

由於還是手動匯出 CSV，流程跟路徑 A 類似，差別只在**你有更多來源**。
每個主題選題時，可以附上 Ahrefs 的數據支撐：

```
## 主題 A
- 目標 query：「通勤族怎麼運動」
- 搜尋量：500/月（來源：Ahrefs Keyword Explorer）
- KD：15
- 競品排名：競品 A 第 3 名（來源：Ahrefs SERP Overview）
- 大綱：...
```

---

## 路徑 C：Ahrefs API v3（Enterprise，可自動化）

Ahrefs API v2 已於 2025 年 11 月退役，目前只有 v3。
**v3 僅開放 Enterprise 方案**（$14,990/年 = $1,499/月起）。

### 如果你決定要走這條

**手動階段**先不用。自動化階段會用到以下腳本（目前還是 stub）：

```bash
# 需要環境變數 AHREFS_API_TOKEN
python skills/seo-keyword-research/scripts/ahrefs_v3_client.py \
  --domain example.com.tw \
  --competitors comp1.com,comp2.com \
  --location tw \
  --language zh-Hant \
  --output data/ahrefs_raw.json
```

### Ahrefs API v3 的計費模式

- 按 **API units** 計費，每個 endpoint 最少 50 units/request
- Enterprise 方案每月含 ~2M units
- 超過要買 pay-as-you-go add-on
- 每個客戶每月光是完整選題分析大約 5K–15K units，算起來單一客戶月成本 $10–30 美金（除了 base 的 $1,499）

### 備援方案：DataForSEO（如果你不想付 Ahrefs）

如果想走 API 路徑但不想付 Enterprise：
- **DataForSEO**：pay-as-you-go，$50 起跳
- SERP / Keyword 資料覆蓋度接近 Ahrefs
- 腳本：`scripts/dataforseo_client.py`（已實作）

兩條路徑產出的 JSON schema 一樣，切換只要改環境變數。

---

## 三個最重要的產出（不論走哪條路徑）

每次執行要產出三份資料，存到 `01_keyword_research/`：

### 1. quick_wins.md
現有文章裡「推一把就有效」的機會：
- 🏁 排名 11-20 名（改 title + 加內連就可能進首頁）
- 🎯 impressions > 500 但 CTR < 1%（title/meta 改寫機會）

格式：
```
## Quick Win #1
- 文章：{URL}
- 主要 query：「關鍵字」
- 目前排名：#14
- 動作：把 title 從 XXX 改成 YYY
- 預期：進前 10 名
```

### 2. competitor_observations.md
對手近 3 個月在寫什麼：
```
## 競品 A（domain.com）

最近文章方向：
- 主題一
- 主題二

我們沒碰到的：
- 方向一
- 方向二
```

### 3. topics.md
本月要寫的 3-5 篇（**先不要 30 篇**）。格式：

```
## 主題 A（低難度）
- 目標 query：「通勤族怎麼運動」
- 搜尋量：約 500/月
- KD：15（路徑 A 免費可能無此數字）
- 難度：低
- 大綱：
  - 通勤族常見運動阻礙
  - 3 個可以做的動作
  - 如何維持一週
  - FAQ
- 為什麼選這篇：純知識型、沒療效風險、可以練手感

## 主題 B（中難度）
...

## 主題 C（挑戰題）
...
```

---

## 執行步驟

詳見根目錄 `MANUAL_SOP.md` 的 **步驟 1：關鍵字研究（手動版）**。

---

## 手動跑完後回來問自己

- 哪一步最耗時？
- 哪些資料是「每次都要查一樣的地方」？→ 可以自動化
- 哪些資料「其實用不到」？→ 可以從 SKILL-full.md 砍掉
- 走 A 路徑時，有沒有哪些資料真的「拿不到」讓你卡住？→ 考慮升級 B 或 C 的依據

把答案記到 `notes.md`，下輪討論自動化時會用到。
