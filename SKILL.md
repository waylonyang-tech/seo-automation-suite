---
name: seo-automation-suite
description: "End-to-end SEO content automation for Taiwan B2C clients. Analyzes a domain with Ahrefs, plans 30 articles, produces one health-compliant Traditional Chinese article per day, audits against Taiwan health regulations, and publishes as WordPress draft. Use when user asks to analyze a domain, plan SEO articles, or automate content publishing. Triggers: 'analyze {domain}', '分析網址', '規劃 30 篇', '每日文章', 'SEO 自動化'."
version: 0.5.0
status: active
license: MIT
---

# SEO Automation Suite 🦞

一套 6 個協作的 OpenClaw skill，專為台灣 B2C 健康類客戶打造。從網址分析到 WordPress 發文全自動。

---

## 快速開始

### 1. 設定環境變數

把以下存到專案根目錄的 `.env`：

```bash
AHREFS_API_TOKEN="你的 Ahrefs token"
WP_USERNAME="WordPress 帳號"
WP_APP_PASSWORD="WordPress Application Password"
WP_BASE_URL="https://你的客戶網址"
DISCORD_WEBHOOK_URL="選填，通知用"
```

### 2. 設定客戶資訊

複製 `config/site.example.yaml` 為 `config/site.yaml` 並填入你客戶資料。

### 3. 對 OpenClaw 說話

**首次規劃：**
> 「用 seo-automation-suite 分析 hsuanlin.com.tw 並規劃 30 篇」

**啟動排程：**
> 「啟動每日 9:00 自動產文」

**手動跑一篇：**
> 「跑今天的文章」

---

## 這套 Skill 包含什麼

| Skill | 功能 |
|-------|------|
| `seo-master-orchestrator` | 總指揮，串連其他 5 個 skill |
| `seo-keyword-research` | 用 Ahrefs API 做關鍵字研究與選題 |
| `seo-article-writer` | 根據產業 prompt 產出 2,500 字草稿 |
| `seo-health-compliance-auditor` | **健康類強制稽核**，擋下違規 |
| `seo-wordpress-publisher` | 發 WordPress draft（Phase 1 預設） |

詳細說明見 `skills/{skill-name}/SKILL.md`。

---

## 三階段安全策略

當前鎖定 **Phase 1 = 發 draft**。不是預設全自動上線，因為：

- 健康類違規罰款最高新台幣 400 萬
- LLM 產文品質不穩定，需要人眼審核
- 累積 15 篇審核資料後才調整升級

升級路徑（**必須人工改 `config/site.yaml`**，orchestrator 不會自己升）：

```yaml
orchestrator:
  phase: 1        # → 2 → 3
  wp_status: "draft"   # Phase 3 才改 publish
```

---

## 執行流程（對 OpenClaw 說「分析 X」之後）

```
1. seo-keyword-research 呼叫 Ahrefs 拿資料
2. orchestrator 挑 30 個主題存到 topics-30.yaml
3. 每天排程到達時：
   a. seo-article-writer 產 2,500 字草稿
   b. seo-health-compliance-auditor 跑稽核
   c. 稽核 FAIL 最多重試 3 次
   d. 稽核 PASS → seo-wordpress-publisher 發為 draft
   e. Discord 通知你審核
```

---

## 必要條件

**LLM Provider**：OpenClaw 建議設定以下 LLM 之一。本專案預設為 Kimi K2.5。

| Provider | 繁中品質 | 指令遵從 | 價格 | 備註 |
|----------|---------|---------|------|------|
| Claude Sonnet 4.6 | 非常好 | 非常好 | 貴 | 最穩定選擇 |
| **Kimi K2.5** | 好 | 好 | **便宜 5-6 倍** | **本專案預設**，搭配 audit 簡繁檢查 |
| GPT-4o | 好 | 好 | 中 | 可接受 |
| Gemini / Llama / Qwen | 差 | 中 | 便宜或免費 | 不建議 |

**Kimi K2.5 特別說明**：

Kimi 是 Moonshot AI 的旗艦模型，訓練資料以簡體中文為主。本專案的 `audit.py` 已內建簡繁檢查規則（R050-R072），Kimi 一旦產出「視頻、軟件、用戶、這個、发對」等中國用語或簡體字會被自動擋下重試。

這讓你可以享受 Kimi 便宜 5-6 倍的價格，同時維持繁中純淨度。

**預估 API 成本**（一個客戶每月 30 篇）：

| Provider | 每月成本 |
|---------|---------|
| Claude Sonnet | NT$400-600 |
| **Kimi K2.5** | **NT$70-150**（含稽核重試） |
| GPT-4o | NT$250-400 |

**API 帳號需求**：
- Ahrefs（標準版 $166/月以上即有 API v3）
- WordPress 站（含 Application Password）
- Kimi K2.5（最方便的管道：OpenRouter、ofox.ai、Moonshot 官方）

**執行環境**：
- OpenClaw 已安裝
- Python 3.9+（跑腳本用）
- `pip install -r requirements.txt`

---

## 目錄結構

```
seo-automation-suite/
├── SKILL.md                          ← 本文件，OpenClaw 入口
├── README.md                         ← 給人類看的說明
├── config/
│   ├── site.example.yaml             ← 客戶設定範本
│   └── secrets.md                    ← 環境變數說明
├── skills/
│   ├── seo-master-orchestrator/
│   │   ├── SKILL.md
│   │   └── workflows/
│   ├── seo-keyword-research/
│   │   ├── SKILL.md
│   │   └── scripts/
│   │       └── ahrefs_v3_client.py
│   ├── seo-article-writer/
│   │   ├── SKILL.md
│   │   └── prompts/
│   │       ├── _base.md
│   │       ├── health.md             ← 台灣 B2C 健康類
│   │       └── default.md
│   ├── seo-health-compliance-auditor/
│   │   ├── SKILL.md
│   │   ├── rules/                    ← YAML 禁用詞清單
│   │   └── scripts/audit.py
│   └── seo-wordpress-publisher/
│       └── SKILL.md
├── requirements.txt
└── .env.example
```

---

## 法規合規

本套 skill 針對台灣以下法規設計稽核規則：
- 食品安全衛生管理法 §28
- 健康食品管理法
- 醫療法
- 營養師法 / 藥師法 / 心理師法
- 化粧品衛生安全管理法
- 消費者保護法 / 廣告法

詳見 `skills/seo-health-compliance-auditor/rules/banned_phrases.yaml`。

---

## 授權

MIT License。歡迎 fork、修改、商用。

---

## 疑難排解

- Ahrefs 401 → token 過期，重新產
- 稽核一直 FAIL → 看 `content/audit_logs/` 最新報告
- WordPress 發文失敗 → 檢查 Application Password 是否有效
- OpenClaw 不認識 skill → 確認 `~/.openclaw/workspace/skills/` 有這個資料夾

更多見各 skill 的 SKILL.md。
