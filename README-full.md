# SEO Automation Pipeline

一套基於 OpenClaw Skills 的自動化 SEO 流程，從關鍵字研究 → 文章撰寫 → 發布 → 分析 → 自我學習，全部版控於 GitHub。

> **所謂「養龍蝦」的用法**：把這個 repo clone 到你的 OpenClaw 工作目錄（或用 symlink），OpenClaw 會自動掃描 `skills/` 底下的 `SKILL.md`，用到時才載入詳細內容。

---

## 🦞 Skill 架構

| Skill | 功能 | 狀態 |
|-------|------|------|
| `seo-keyword-research` | 關鍵字分析 + 30 篇選題 | ✅ MVP |
| `seo-article-writer` | EEAT 架構文章撰寫 | 🚧 待建 |
| `seo-wordpress-publisher` | REST API 自動發文 | 🚧 待建 |
| `seo-performance-analyzer` | GA4 + GSC 週報 | 🚧 待建 |
| `seo-meta-supervisor` | 監督其他 Skill 並改進 | 🚧 待建 |

---

## 📁 目錄結構

```
seo-automation/
├── skills/                    # OpenClaw Skills（核心）
│   ├── seo-keyword-research/
│   │   ├── SKILL.md
│   │   ├── scripts/
│   │   ├── templates/
│   │   └── examples/
│   └── ... (其他四個)
├── content/                   # 文章
│   ├── drafts/                # 撰寫中、待審
│   ├── published/             # 已發布（含 WordPress post_id）
│   └── archived/              # 下架或合併
├── reports/                   # 分析報告
│   ├── keyword-research/
│   └── weekly/
├── learnings/                 # meta-supervisor 產出的洞察
├── config/
│   ├── site.yaml              # 網站基本資訊
│   └── secrets.md             # 環境變數清單（不含值）
├── data/                      # 原始 API 回傳資料（.gitignore 大檔）
├── logs/                      # 執行日誌
└── .github/workflows/
    ├── weekly-analysis.yml    # 每週一自動跑分析
    └── meta-review.yml        # 每週五自我檢討
```

---

## 🚀 快速開始（MVP：關鍵字研究）

### 1. 準備環境變數

選一條資料來源路徑：

**路徑 A — Ahrefs API v3（需 Enterprise 方案）**
```bash
export AHREFS_API_TOKEN="..."
```

**路徑 B — DataForSEO（推薦，Pay-as-you-go）**
```bash
export DATAFORSEO_LOGIN="..."
export DATAFORSEO_PASSWORD="..."
```

**路徑 C — 純 CSV（零成本，自家資料）**
不需 API，手動從 GSC / Ahrefs Webmaster Tools 匯出 CSV 丟到 `inputs/`。

### 2. 安裝依賴

```bash
pip install requests pyyaml
```

### 3. 執行 Skill（透過 OpenClaw）

對你的龍蝦說：

> 「幫我用 seo-keyword-research 分析 example.com.tw，競品是 A.com、B.com、C.com，種子關鍵字：關鍵字1、關鍵字2」

OpenClaw 會自動讀取 `skills/seo-keyword-research/SKILL.md`，逐步執行。

### 4. 或手動跑腳本（給不用 OpenClaw 的人）

```bash
# DataForSEO 路徑
python skills/seo-keyword-research/scripts/dataforseo_client.py \
  --domain example.com.tw \
  --competitors a.com,b.com,c.com \
  --seed-keywords "seed1,seed2,seed3" \
  --location-code 2158 \
  --language-code zh-Hant \
  --output data/raw.json

# CSV 路徑
python skills/seo-keyword-research/scripts/csv_analyzer.py \
  --gsc-csv inputs/gsc_queries.csv \
  --gsc-pages-csv inputs/gsc_pages.csv \
  --awt-csv inputs/awt.csv \
  --output data/raw.json
```

之後 OpenClaw 會讀取 `data/raw.json` 並產出 `reports/keyword-research/YYYY-MM-DD-{site}.md`。

---

## 🔄 版本控制流程

每個 Skill 執行後會自動 commit，commit message 格式：

```
feat(research): keyword research for example.com (2026-04-17)

- Audited 48 existing articles
- Identified 5 quick wins
- Planned 30 new topics
- Data source: dataforseo

[skill:seo-keyword-research]
```

結尾的 `[skill:xxx]` tag 讓 `seo-meta-supervisor` 能用 `git log --grep="[skill:"` 追蹤每個 Skill 的執行歷史。

---

## ⚠️ 重要決策：為何不只用 Ahrefs API？

Ahrefs API v2 已於 2025 年 11 月退役，v3 僅開放 Enterprise 方案（$1,499/月起）。對多數團隊不合理。MVP 預設使用 **DataForSEO**（pay-as-you-go，$50 起跳），若預算允許再切到 Ahrefs v3。兩條路徑的腳本介面一致，切換只改環境變數。

---

## 📜 License

待定。
