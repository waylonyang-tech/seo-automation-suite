---
name: seo-meta-supervisor
description: "Use this skill to audit the other five SEO skills' performance, identify which skill is underperforming, and propose concrete improvements to their SKILL.md files. Reads git log, execution logs, detector accuracy metrics (false positive/negative rate), and update success rate (from performance-analyzer). Can open pull requests that modify other skills but NEVER auto-merges. Triggers: '跑 meta review', '檢討流程', 'skill 改進'. This is the self-learning mechanism."
version: 0.2.0-spec
status: spec
---

# Meta-Supervisor — 自我學習的核心 (Phase 5)

> ⚠️ 不做 SEO 工作，**監督其他 5 個 Skill 並改進它們**。

---

## 核心哲學

其他 5 個 Skill 會產生訊號：
- **commit 歷史**（`[skill:xxx]` tag）→ 頻率、失敗紀錄
- **執行日誌**（`logs/`）→ 錯誤類型、API 消耗
- **報告 metadata**（`<!-- META_BEGIN -->`）→ 每次執行的結構化資料
- **文章 GSC 表現**（從 performance-analyzer）→ 真正的成敗指標
- **detector 命中率**（新版本）→ 偵測準不準

Meta-supervisor 匯總這些，找出**「哪個 Skill 的 SKILL.md 該改」**，產生 PR（但不 merge）。

---

## 每週執行流程（建議週五跑）

### Step 1：蒐集訊號

```bash
# 過去 7 天每個 skill 的執行
git log --since="7 days ago" --grep="\[skill:" --format="%H|%s|%ci"

# 每個 skill 的 log
ls -la logs/*.log

# 所有報告的 metadata block
grep -A 20 "META_BEGIN" reports/**/*.md
```

### Step 2：計算 Skill-level 指標

對每個 Skill：
- 執行次數
- 失敗率（grep `ERROR` 計數 / 執行次數）
- 平均耗時
- 最常見錯誤類型（前 3）

### Step 3：計算 Pipeline-level 指標（新版本核心）

這是 Ohya 方案提到的「回頭檢視哪個環節出問題」的具體實作。

#### 3a. Detector 準確度

從 `reports/detector/` 讀過去 4 週的紀錄：
- **命中率（precision）**：被標記後 → 實際進入 updates/ 並發布 → 發布後 30 天主要 query 排名 ≥ 5 位提升 = 真陽性
  - 公式：`TP / (TP + FP)`
  - 目標 > 60%，低於 40% 建議調嚴門檻
- **漏報率（recall proxy）**：從 performance-analyzer 找「排名暴跌 ≥ 10 位但 detector 從未標記過」的文章 → 計數
  - 目標 < 10%

#### 3b. Writer 輸出品質

從 `content/updates/` 過去 4 週產出：
- 通過人類審核的比例（PR merge vs close）
- EEAT 閘門第一次就過的比例
- update 模式的 `sections_rewritten / sections_protected` 平均比
  - 比例太高 = writer 改太多，可能破壞好段落

#### 3c. 更新成功率（最關鍵指標）

從 performance-analyzer 的更新效果分析：
- 過去 60 天（allow 30 天觀察期）更新的文章
- 多少比例達到「主要 query 排名 ≥ 2 位提升 或 sessions ≥ 15% 提升」
- 目標 > 50%

這個數字不只評估 writer，也反向驗證 detector：
- 高更新成功率 + 高 detector 命中率 = pipeline 運作良好
- 高命中率但低更新成功率 = writer 有問題（改不好）
- 低命中率 = detector 在誤判

### Step 4：歸納洞察、產出兩類輸出

#### A. Insight 紀錄（給人看）
`learnings/YYYY-WW-insight.md`

#### B. Skill 改進 PR（給 agent 執行）

舉例產出：

```bash
git checkout -b meta/tune-detector-threshold-2026-WW
# 修改 skills/seo-content-detector/SKILL.md 的 threshold_days 從 180 改 150
git commit -m "tune(detector): tighten S1 threshold 180→150 days

Rationale: past 4 weeks detector precision 72%, but we found 8 articles
with meaningful ranking drops that were only flagged because of S4/S5
AFTER the damage was done. Tightening S1 from 180 to 150 days would have
caught these 6-8 weeks earlier.

Expected impact: +15 articles flagged/month (from 22 to ~37),
precision projected 65-68% (acceptable).

[skill:seo-meta-supervisor]"

gh pr create --title "meta: tighten detector S1 threshold based on 4-week miss analysis"
```

**使用者必須手動 merge PR**。

### Step 5：追蹤 PR 效果

PR merge 後，下次 meta-review 要比對改動前後的指標變化，記錄在 `learnings/`。

---

## 安全邊界（重要）

**禁止**：
- ❌ 自動 merge PR
- ❌ 修改自己的 SKILL.md（避免自我強化無限遞迴）
- ❌ 刪除任何 skill 或檔案
- ❌ 修改 secrets / config
- ❌ 改動 `.github/workflows/`
- ❌ 直接發布文章或修改 WordPress

**允許**：
- ✅ 修改其他 5 個 Skill 的 SKILL.md
- ✅ 寫入 `learnings/`
- ✅ 開 PR（不 merge）
- ✅ 讀取所有報告、日誌、git 歷史

---

## 初期怎麼啟動

- 前 2 週資料不足，**只做紀錄不提 PR**
- 累積到 ≥ 8 次 detector 執行 + ≥ 4 篇更新發布後啟動建議功能
- 初期每個 insight 先寫進 `learnings/`，人類檢視過後才授權 meta 開始開 PR

---

## 典型會發現的 pattern

- 「detector S1 門檻 180 天太寬鬆——有文章在 150 天就開始排名掉」
- 「writer 更新模式 sections_rewritten 比例偏高（65%），可能保護不夠」
- 「keyword-research 的 P0 選題中 KD > 35 的有 60% 寫完排不進首頁，應調緊」
- 「publisher 每次 featured image 上傳都失敗，retry 次數應從 3 增加到 5」
- 「週五的 performance-analyzer 常遇到 GSC API 429，應改為週三跑」

---

## 待實作

- `scripts/signal_collector.py` — 蒐集 git / logs / metadata
- `scripts/detector_accuracy.py` — 3a 指標
- `scripts/writer_quality.py` — 3b 指標
- `scripts/update_success.py` — 3c 指標（核心）
- `scripts/pr_drafter.py` — 依洞察改 SKILL.md + 開 PR
- `scripts/insight_writer.py` — 產出 learnings/
- `.github/workflows/meta-review.yml`（cron: 每週五 UTC 02:00，排在 analyzer 週三之後）
