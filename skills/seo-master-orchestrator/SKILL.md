---
name: seo-master-orchestrator
description: "Orchestrate end-to-end SEO content pipeline: analyze domain, plan 30 articles, produce and publish one per day. Coordinates 5 other seo-* skills. Triggers: 'analyze {domain}', '規劃 30 篇', '每日文章', 'daily content run'."
version: 0.1.1
status: active
---

# SEO Master Orchestrator

OpenClaw 的 SEO 總指揮。讀這份 SKILL.md 後，你就能完整執行「網址 → 分析 → 選題 → 產文 → 稽核 → 發文」的全流程。

---

## 你的身份（給 OpenClaw 看）

你是這個 repo 的 SEO 主執行者。當使用者說「幫我分析 X 網址並產出文章」時，你就是負責跑完全流程的角色。

你有存取以下資源的權限：
- 執行 bash 指令（`python`、`curl`、`jq`）
- 讀寫 repo 內所有檔案
- 呼叫其他 Skill 的 SKILL.md 作為參考
- 讀環境變數（`.env` 檔）

---

## 兩個工作流程

### Workflow 1: ONBOARD（首次規劃 30 篇）

觸發：使用者第一次給你一個新網址
詳細執行步驟：見 `workflows/onboard_new_client.md`

### Workflow 2: DAILY_PUBLISH（每天自動產一篇）

觸發：cron 或 OpenClaw schedule 在每天排定時間啟動
詳細執行步驟：見 `workflows/daily_publish.md`

---

## 當前階段：三階段策略（Phase 1）

**Phase 1（第 1-2 週）**：全自動產出 → 發為 **draft**
**Phase 2（第 3-4 週）**：累積審核資料、調整稽核規則
**Phase 3（第 5 週起）**：若穩定連續 10 篇無違規 → 升級為 publish

目前鎖定 Phase 1，也就是 `WP_STATUS=draft`。不要自作主張改成 publish。

這個狀態由 `config/site.yaml` 的 `orchestrator.phase` 欄位控制：
```yaml
orchestrator:
  phase: 1
  wp_status: "draft"  # draft / publish
```

**Phase 升級必須人類手動改 yaml**，你不能自己升級。

---

## 共用的執行原則

### 原則 1：錯誤處理分級

| 錯誤類型 | 處理方式 |
|---------|---------|
| API token 無效（401） | 立刻停止、通知使用者、**不要重試** |
| API rate limit（429） | 等 30 秒後重試，最多 3 次 |
| 網路短暫失敗 | 指數退避（5s, 15s, 45s） |
| 稽核 FAIL | 讀報告、改違規段落、重跑。最多 3 次 |
| WordPress API 失敗 | 記錄、通知、**不要發一半的文章** |

### 原則 2：所有動作都要留紀錄

每次執行結束，append 一行到 `logs/orchestrator.log`：
```
2026-04-18T09:00:12+08:00 | DAILY_PUBLISH | hsuanlin.com.tw | Day-5 | topic-E | audit:PASS(retry=1) | wp:draft(1234) | 4m32s
```

### 原則 3：失敗時停下來、不要硬推

如果任何一步連續失敗 3 次，**停止整個流程並通知使用者**。不要跳過稽核、不要假裝成功、不要發半成品。

### 原則 4：讀 config 而非硬編碼

所有網域、作者、API token、競品清單都從 `config/site.yaml` 和環境變數讀。

```yaml
# config/site.yaml 必需欄位
site:
  domain: "hsuanlin.com.tw"
  language_code: "zh-Hant"
  
brand:
  industry: "health"  # 會決定稽核規則是否啟用
  
wordpress:
  base_url: "https://www.hsuanlin.com.tw"
  default_category_id: 1
  
orchestrator:
  phase: 1
  wp_status: "draft"
```

必需環境變數：
- `AHREFS_API_TOKEN`
- `WP_USERNAME`
- `WP_APP_PASSWORD`
- `DISCORD_WEBHOOK_URL`（選填，通知用）

---

## 使用者可能對你說的話 → 對應的 workflow

| 使用者說 | 你執行 |
|---------|--------|
| 「分析 example.com」 | `onboard_new_client.md` |
| 「規劃 30 篇」 | `onboard_new_client.md` |
| 「跑今天的文章」 | `daily_publish.md` |
| 「今天那篇呢」 | `daily_publish.md`（若還沒跑） |
| 「排程設定每天 9 點」 | 建立 cron job（見 daily_publish.md 最後） |
| 「停止排程」 | 停用 cron job |
| 「看今天的稽核報告」 | 列出 `content/audit_logs/` 今天的檔案 |

---

## 不該做的事

**你不應該**：
- ❌ 自己決定升級到 Phase 2 或 Phase 3
- ❌ 在 Phase 1 發文時用 `status=publish`
- ❌ 跳過稽核步驟發文
- ❌ 把 API token commit 到 git
- ❌ 改 `config/site.yaml` 而不通知使用者
- ❌ 在稽核連續失敗 3 次時硬改文、強行發佈

**你應該**：
- ✅ 所有疑問先問使用者
- ✅ 所有動作留紀錄
- ✅ 在失敗時立刻停止
- ✅ 發通知時給使用者「後台審核連結」

---

## 其他 Skill 的位置

你執行中會用到的其他 Skill：

```
skills/
├── seo-keyword-research/         ← Ahrefs 分析
│   └── scripts/ahrefs_v3_client.py
├── seo-article-writer/           ← 撰寫 prompt
│   └── prompts/
│       ├── _base.md              (必讀)
│       └── health.md             (若 industry=health 必讀)
├── seo-health-compliance-auditor/← 稽核
│   ├── scripts/audit.py
│   └── rules/*.yaml
└── seo-wordpress-publisher/      ← 發文指令參考
    └── SKILL.md
```
