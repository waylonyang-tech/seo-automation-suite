# SEO 關鍵字研究報告 — example.com.tw

**產出日期**：2026-04-17
**資料來源**：DataForSEO
**分析者**：seo-keyword-research skill v0.1.0
**競品對照**：competitor1.com, competitor2.com, competitor3.com

---

## 一、Executive Summary

**現況**：網站目前有 48 篇文章收錄，整體自然流量約月 12,000 次，但有 35% 的文章在 GSC 顯示有曝光卻 CTR < 1%，顯示 title / meta 有大幅優化空間。排名分布集中在 11–30 名區間（占 42%），代表「臨門一腳」的機會很多。

**機會**：透過 content gap 分析，發現三家競品合計有 220 個關鍵字我們完全沒碰到，其中 68 個月搜量 ≥ 500 且 KD ≤ 30，是明確的 quick win。種子關鍵字擴展找出 180 個長尾機會，KD 多 < 20。

**下一步**：本月先處理 5 個 quick wins（預估 2 週內可推升整體流量 15–20%），同時啟動 P0 十篇新文章撰寫。

---

## 二、現有文章健檢（Top 10 by impression）

| URL | 主要 query | 排名 | 月搜量 | 標籤 | 建議 |
|-----|-----------|------|--------|------|------|
| /guide/seo-basics/ | seo 教學 | 12 | 2400 | 🟡 near-first-page | 補 3 段實作案例、加入內連 /tools/ |
| /tools/keyword-tool/ | 關鍵字工具推薦 | 8 | 1800 | 🟡 low-ctr | CTR 0.6%，改 title 加「2026 最新」、加上 emoji |
| /blog/backlink-strategy/ | 反向連結 | 15 | 1200 | 🟡 near-first-page | 內容過舊（2024），更新為 2026 版 |
| /blog/site-speed/ | 網站速度優化 | 4 | 880 | 🟢 healthy | 維持 |
| /blog/local-seo/ | 地區 seo | 22 | 720 | 🔴 outdated | 重寫，補 Google Business Profile 新功能 |
| /blog/content-marketing/ | 內容行銷 | 28 | 2900 | 🔴 cannibalization | 與 /guide/content-strategy/ 互搶，建議合併 |
| ... | ... | ... | ... | ... | ... |

---

## 三、本週 Quick Wins

### QW-1：改 title 加入年份與情緒字
- **文章**：`/tools/keyword-tool/`
- **動作**：原 title「關鍵字工具推薦」→ 改為「【2026 最新】12 款免費關鍵字工具推薦｜實測比較」
- **預期效益**：CTR 從 0.6% 提升到 3–4%，月點擊從 11 → 60+
- **預估工時**：10 分鐘

### QW-2：合併 cannibalization
- **文章**：`/blog/content-marketing/` + `/guide/content-strategy/`
- **動作**：保留 `/guide/content-strategy/`（流量較高），`/blog/content-marketing/` 301 導過去，並把獨有段落搬過來
- **預期效益**：排名從 28 → 15 以內
- **預估工時**：1 小時

### QW-3：內連補強
- **文章**：`/guide/seo-basics/`
- **動作**：在「進階技巧」段補 3 個內連到 /tools/keyword-tool/, /blog/backlink-strategy/, /blog/site-speed/，錨點用自然語句
- **預期效益**：主要 query 從 12 → 8
- **預估工時**：15 分鐘

### QW-4: （略）
### QW-5: （略）

---

## 四、30 篇新題目規劃

### P0（本月 10 篇）

```yaml
- id: T001
  title_tentative: "【2026】SEO 是什麼？新手一次搞懂的完整指南"
  target_keyword: "seo 是什麼"
  secondary_keywords: ["seo 意思", "search engine optimization 中文", "seo 全名"]
  search_volume: 3600
  kd: 18
  intent: "ℹ️ I"
  priority: "P0"
  estimated_wordcount: 3000
  outline_skeleton:
    - H2: "SEO 的定義與原理"
    - H2: "SEO 三大支柱：技術、內容、外部連結"
    - H2: "為什麼 SEO 比廣告重要？"
    - H2: "新手該怎麼開始？三個步驟"
    - H2: "常見誤解"
    - H2: "FAQ"
  eeat_angle: "訪談 2 位中小企業主分享實際 SEO 投入與成效"
  internal_link_candidates:
    - "/tools/keyword-tool/"
    - "/guide/seo-basics/"
  serp_features_to_win: ["featured_snippet", "paa", "ai_overview"]

- id: T002
  title_tentative: "EEAT 是什麼？Google 內容品質的 4 大核心指標（含檢核表）"
  target_keyword: "eeat"
  secondary_keywords: ["e-e-a-t", "google eeat", "eeat 指標"]
  search_volume: 1200
  kd: 22
  intent: "ℹ️ I"
  priority: "P0"
  estimated_wordcount: 2500
  outline_skeleton:
    - H2: "EEAT 的歷史：從 EAT 到 EEAT"
    - H2: "Experience：第一手經驗要怎麼展現？"
    - H2: "Expertise：專業度的訊號"
    - H2: "Authoritativeness：權威度怎麼建立？"
    - H2: "Trustworthiness：信任度的基本功"
    - H2: "實戰：30 項 EEAT 檢核表"
  eeat_angle: "附上我們網站自己的 EEAT 改造前後對照"
  internal_link_candidates:
    - "/blog/content-marketing/"
  serp_features_to_win: ["featured_snippet", "paa"]

# ... T003 到 T010 同樣結構
```

### P1（下月 10 篇）

```yaml
- id: T011
  title_tentative: "..."
  # ...
# T012 ~ T020
```

### P2（之後 10 篇）

```yaml
- id: T021
  # ...
# T022 ~ T030
```

---

## 五、下個月行動建議

1. **優先完成 5 個 quick wins**，每個都短工時、高效益，2 週內可見 GSC 數據變化。
2. **啟動 P0 十篇撰寫**，交給 `seo-article-writer` skill 處理，預設進 `content/drafts/`。
3. **建立競品追蹤習慣**：每週一跑一次 gap 分析，觀察三家競品新增哪些主題。

---

## 六、附錄：資料來源與方法

- **資料時間**：2026-04-17 06:30 UTC
- **分析腳本**：`scripts/dataforseo_client.py`
- **原始資料**：`data/2026-04-17-example-raw.json`
- **執行日誌**：`logs/keyword-research-2026-04-17.log`

---

<!-- META_BEGIN -->
```yaml
skill: seo-keyword-research
skill_version: 0.1.0
run_id: kr-20260417-063042
duration_seconds: 127
api_units_used: 4250
topics_generated: 30
audit_items: 48
data_source: dataforseo
errors: 0
```
<!-- META_END -->
