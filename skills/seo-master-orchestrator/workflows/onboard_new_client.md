# Workflow: ONBOARD_NEW_CLIENT

> 觸發條件：使用者第一次給你網址，或說「規劃 30 篇」
> 目的：從網址出發，產出 30 篇文章的規劃表，排定未來 30 天的發文

---

## 前置檢查

在開始前，驗證以下條件，任一失敗就停止並要求使用者補齊：

```bash
# 1. 檢查環境變數
[ -z "$AHREFS_API_TOKEN" ] && echo "FAIL: 需要 AHREFS_API_TOKEN" && exit 1

# 2. 檢查 config 存在
[ ! -f "config/site.yaml" ] && echo "FAIL: config/site.yaml 不存在" && exit 1

# 3. 讀取 config，確認必要欄位
python -c "
import yaml
c = yaml.safe_load(open('config/site.yaml'))
assert c['site']['domain'], 'site.domain 必填'
assert c['brand']['industry'], 'brand.industry 必填'
print('config OK, industry =', c['brand']['industry'])
"
```

---

## Step 1：確認參數（跟使用者對話）

向使用者確認三件事：

1. **目標網域**（若使用者還沒給，問他要分析哪個網址）
2. **競品清單**（3–5 個，若使用者沒給則先用預設空清單）
3. **產業類別**（若 `brand.industry` 還沒填，問他）

確認完寫回 `config/site.yaml`（如果有改動）。

---

## Step 2：執行 Ahrefs 分析

```bash
DOMAIN=$(python -c "import yaml; print(yaml.safe_load(open('config/site.yaml'))['site']['domain'])")

mkdir -p data/

python skills/seo-keyword-research/scripts/ahrefs_v3_client.py \
  --domain "$DOMAIN" \
  --country tw \
  --output data/ahrefs_$(date +%Y%m%d).json
```

**預期結果**：
- 成功：產出 JSON 到 `data/`，exit code 0
- 401 錯誤：token 無效，停止並通知使用者重新產 token
- 其他錯誤：記錄到 `logs/orchestrator.log` 後停止

---

## Step 3：分析 JSON，挑出 30 個主題

讀 `data/ahrefs_*.json`，從以下三個來源挑主題：

### 來源 A：Quick Wins（排名 11–20 的 query）
從 `own_site.organic_keywords` 挑 `11 <= position <= 20`，按 `volume` 降序。

### 來源 B：低 KD 機會（還沒排名的種子擴展）
如果 JSON 有 `seed_expansions` 欄位，挑 `keyword_difficulty < 20` 且 `search_volume > 100` 的。

### 來源 C：Content Gap（競品有、自家沒有）
如果有 `content_gaps` 欄位，挑競品排前 10 的 query。

### 挑選規則

30 個主題按以下比例：
- Quick Wins：10 個（優先級最高、ROI 最快）
- 低 KD 擴展：15 個（主力）
- Content Gap：5 個（補強）

**強制去重**：相同或近似的 target_keyword 只留一個。

### 排程日期

從明天（Day+1）開始，每天一篇，連續 30 天。
優先級高的排前面（Quick Wins 前 10 天、擴展中間、Gap 後段）。

---

## Step 4：為每個主題產生大綱骨架

對每個主題，用 LLM（也就是你自己 OpenClaw）產出：

```yaml
- id: T001
  scheduled_date: 2026-04-19
  priority: P0   # P0=Quick Win, P1=擴展, P2=Gap
  title_tentative: "..."
  target_keyword: "..."
  secondary_keywords: [...]
  search_volume: 500
  kd: 15
  intent: "ℹ️ I"  # I=資訊 C=商業 T=交易
  outline_skeleton:
    - H2: "..."
    - H2: "..."
    - H2: "FAQ"
  internal_link_candidates: []  # Day 1 還沒有，後期會補
  eeat_angle: "..."  # 這篇怎麼展現 Experience
```

**重要**：如果 `brand.industry = health`，每個主題的 `title_tentative` 在這步要先跑一次**快速違規檢查**：

```bash
# 用 audit.py 但只跑禁用詞那一層（不檢查結構）
# 暫時用 grep 替代（未來可以加 --quick 參數）
echo "$TITLE" | grep -iE "治療|治癒|最|保證|100%|燃脂|瘦.{0,4}公斤" && echo "違規，換主題"
```

違規的標題直接棄用換下一個。

---

## Step 5：存 topics-30.md

格式：

```yaml
---
generated_at: 2026-04-18T14:00:00+08:00
domain: hsuanlin.com.tw
industry: health
total_topics: 30
start_date: 2026-04-19
end_date: 2026-05-18
---

# 30 天文章規劃

## Day 1 (2026-04-19) - P0 Quick Win

[T001 完整 YAML]

## Day 2 (2026-04-20) - P0 Quick Win

[T002 完整 YAML]

...

## Day 30 (2026-05-18) - P2 Content Gap

[T030 完整 YAML]
```

存到 `01_keyword_research/topics-30.md`，並在檔案同目錄建 `topics-30.yaml`（結構化版本，daily_publish 會讀這個）。

---

## Step 6：報告給使用者

```markdown
✓ 完成 30 篇規劃

- 網域：hsuanlin.com.tw
- 產業：health（會啟用稽核）
- 期間：2026-04-19 到 2026-05-18
- 主題分布：
  - P0 Quick Wins：10 篇（第 1-10 天）
  - P1 擴展：15 篇（第 11-25 天）
  - P2 Content Gap：5 篇（第 26-30 天）

📄 完整清單：01_keyword_research/topics-30.md

下一步：
1. 你檢查 topics-30.md，有不喜歡的主題可以手動改
2. 確認後跟我說「啟動排程」
3. 我會設定每天 09:00 自動執行 daily_publish

⚠️ 目前階段：Phase 1（發為 draft）
   每天產文後會進 WordPress 後台草稿，請 10 分鐘內審核。
```

---

## Step 7：等使用者確認後，啟動排程

使用者說「啟動排程」之後：

```bash
# 寫入 crontab（macOS/Linux）
# 每天 9:00 執行
(crontab -l 2>/dev/null; echo "0 9 * * * cd $(pwd) && /usr/bin/env bash -c 'source .env && python -m openclaw run seo-master-orchestrator --workflow daily_publish' >> logs/cron.log 2>&1") | crontab -

# 或對 OpenClaw 說：
# 「OpenClaw 請在每天 09:00 自動執行 seo-master-orchestrator 的 daily_publish workflow」
```

---

## 錯誤處理

| 步驟失敗 | 處理 |
|---------|------|
| Step 2 Ahrefs 401 | 立即停止、要求重新產 token |
| Step 2 額度用光 | 停止、報告使用情況 |
| Step 3 JSON 資料太少（< 5 個 query 排名）| 警告使用者這網站可能太新、問要不要用 content gap only |
| Step 4 LLM 產出違規標題連續 5 個 | 停止、報告產業可能不適合自動化 |

---

## 預期成本

一次 onboard 消耗：
- Ahrefs API：約 250 units（含 metrics + organic_keywords + top_pages）
- LLM tokens（如果你呼叫外部 LLM 產大綱）：約 50K tokens ≈ $0.5

每月跑一次（新客戶 or 重新規劃）就夠。
