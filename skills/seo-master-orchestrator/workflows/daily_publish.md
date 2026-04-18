# Workflow: DAILY_PUBLISH

> 觸發條件：cron 或 OpenClaw schedule 每天 09:00
> 或使用者說「跑今天的文章」
> 目的：產出當日排定的文章、稽核、發為 draft

---

## 前置檢查

```bash
# 1. 環境變數齊全
[ -z "$AHREFS_API_TOKEN" ] && echo "FAIL: AHREFS_API_TOKEN" && exit 1
[ -z "$WP_USERNAME" ] && echo "FAIL: WP_USERNAME" && exit 1
[ -z "$WP_APP_PASSWORD" ] && echo "FAIL: WP_APP_PASSWORD" && exit 1

# 2. 規劃檔存在
[ ! -f "01_keyword_research/topics-30.yaml" ] && echo "FAIL: 先跑 onboard" && exit 1

# 3. 確認今天還沒跑過
TODAY=$(date +%Y-%m-%d)
grep -q "^$TODAY.*DAILY_PUBLISH" logs/orchestrator.log 2>/dev/null && \
  echo "WARN: 今天已經跑過" && exit 0
```

---

## Step 1：決定今天要寫哪一篇

讀 `01_keyword_research/topics-30.yaml`，找 `scheduled_date == today` 的那一篇。

```python
import yaml
from datetime import date

topics = yaml.safe_load(open('01_keyword_research/topics-30.yaml'))
today_str = date.today().isoformat()

today_topic = next(
    (t for t in topics['topics'] if t['scheduled_date'] == today_str),
    None
)

if not today_topic:
    # 30 天跑完了，或排程錯誤
    notify("今天沒排文章。規劃可能結束了？請重新 onboard")
    exit(0)
```

拿到 `today_topic` 後，接下來所有步驟都圍繞這個主題。

---

## Step 2：讀入撰寫規則

```python
base_prompt = open('skills/seo-article-writer/prompts/_base.md').read()

industry = yaml.safe_load(open('config/site.yaml'))['brand']['industry']
industry_prompt_path = f'skills/seo-article-writer/prompts/{industry}.md'
industry_prompt = open(industry_prompt_path).read()

combined_prompt = f"{base_prompt}\n\n---\n\n{industry_prompt}"
```

如果 `{industry}.md` 不存在，用 `default.md` fallback 並記錄警告。

---

## Step 3：產出文章草稿（你 OpenClaw 自己寫）

你是 LLM，直接依照 `combined_prompt` + `today_topic` 產出 2,500–3,000 字的繁體中文文章。

**輸出格式必須是**：

```markdown
---
title: "文章主標題"
slug: "english-kebab-case"
meta_description: "158 字元內摘要，含主關鍵字"
primary_keyword: "主關鍵字"
secondary_keywords: ["次1", "次2"]
category: "健康管理"  # 對應 WP 分類
tags: ["tag1", "tag2"]
from_topic_id: T001
scheduled_date: 2026-04-19
status: draft
audit_status: pending
---

# 文章標題

（完整文章內容，含 Introduction、Key Takeaways、H2/H3 主體、FAQ、Conclusion）
```

存到：`content/drafts/YYYY-MM-DD-{slug}.md`

---

## Step 4：跑稽核

```bash
ARTICLE="content/drafts/$(ls -t content/drafts/ | head -1)"

python skills/seo-health-compliance-auditor/scripts/audit.py \
  --article "$ARTICLE" \
  --rules-dir skills/seo-health-compliance-auditor/rules/ \
  --output content/audit_logs/

EXIT_CODE=$?
```

---

## Step 5：根據稽核結果分支

### 分支 A：EXIT_CODE = 0（PASS）

繼續 Step 6 發文。

在文章 frontmatter 加上：
```yaml
audit_status: PASS
audit_date: {今天 ISO 時間}
audit_version: 0.1.0
```

### 分支 B：EXIT_CODE = 1（FAIL）—— 自動重試

1. 讀稽核報告 `content/audit_logs/YYYY-MM-DD-{slug}-audit.md`
2. 對每個違規，找到對應行、改寫那一段
3. 重新稽核
4. **最多重試 3 次**

重試改寫的原則：
- 看違規的 `suggestion` 欄位，直接替換
- 例：「有效改善」→ 看報告建議「改為『許多人反映有改善』」→ 替換
- 如果是結構缺失（例如缺免責聲明），直接新增該區塊

### 分支 C：重試 3 次仍 FAIL

```python
notify(f"""
🚨 今日文章產出失敗
主題：{topic.id} - {topic.title_tentative}
稽核連續失敗 3 次，最後一次違規：{last_violations}
請人工處理：{article_path}
""")
# 寫入 log，停止流程
exit(1)
```

**不要強行發佈**。寧願今天沒文章，也不要發違規的。

---

## Step 6：發文到 WordPress（Phase 1 = draft）

```bash
# 讀當前 phase，確認是 draft
WP_STATUS=$(python -c "import yaml; print(yaml.safe_load(open('config/site.yaml'))['orchestrator']['wp_status'])")

# Phase 1 強制 draft
if [ "$WP_STATUS" != "draft" ] && [ "$(yq '.orchestrator.phase' config/site.yaml)" = "1" ]; then
  echo "FAIL: Phase 1 必須是 draft"
  exit 1
fi
```

### 6a：markdown 轉 HTML

```bash
# 需要裝 pandoc（一次性安裝）
# brew install pandoc 或 apt install pandoc

BODY_HTML=$(pandoc --from markdown --to html "$ARTICLE" | tail -n +5)  # 跳過 frontmatter
```

或用 Python 的 `markdown` 套件：
```python
import frontmatter, markdown
post = frontmatter.load(article_path)
body_html = markdown.markdown(post.content, extensions=['fenced_code', 'tables'])
```

### 6b：POST 到 WordPress

```bash
WP_BASE=$(yq '.wordpress.base_url' config/site.yaml)
CATEGORY_ID=$(yq '.wordpress.default_category_id' config/site.yaml)

# 從 frontmatter 抽欄位
TITLE=$(yq '.title' "$ARTICLE")
SLUG=$(yq '.slug' "$ARTICLE")
EXCERPT=$(yq '.meta_description' "$ARTICLE")

# POST
RESPONSE=$(curl -s -X POST "$WP_BASE/wp-json/wp/v2/posts" \
  -u "$WP_USERNAME:$WP_APP_PASSWORD" \
  -H "Content-Type: application/json" \
  -d "{
    \"title\": \"$TITLE\",
    \"slug\": \"$SLUG\",
    \"content\": $(jq -Rs . <<< "$BODY_HTML"),
    \"excerpt\": \"$EXCERPT\",
    \"status\": \"$WP_STATUS\",
    \"categories\": [$CATEGORY_ID]
  }")

POST_ID=$(echo "$RESPONSE" | jq -r '.id')
POST_LINK=$(echo "$RESPONSE" | jq -r '.link')
```

### 6c：失敗處理

如果 POST_ID 是 null 或 error：
- 不要重試（WordPress 可能已建部分資料，重試會重複）
- 記錄完整回應到 `logs/wp-failures/`
- 通知使用者手動處理

### 6d：寫回 frontmatter

```python
post = frontmatter.load(article_path)
post['wordpress_post_id'] = post_id
post['wp_link'] = post_link
post['published_at'] = datetime.now(timezone.utc).isoformat()
post['status'] = 'draft'  # Phase 1
frontmatter.dump(post, article_path)
```

### 6e：移動檔案

```bash
mv content/drafts/*.md content/published/  # 或保留在 drafts/ 視你流程
```

---

## Step 7：通知使用者

透過 Discord webhook（若有設）：

```bash
if [ -n "$DISCORD_WEBHOOK_URL" ]; then
  curl -X POST "$DISCORD_WEBHOOK_URL" \
    -H "Content-Type: application/json" \
    -d "{
      \"content\": \"📝 今日文章已進 WordPress 草稿\\n\\n**主題**：$TITLE\\n**稽核**：PASS\\n**後台連結**：$WP_BASE/wp-admin/post.php?post=$POST_ID&action=edit\\n\\n請 10 分鐘內審核並發布。\"
    }"
fi
```

沒有 Discord 的話，把通知寫到 `logs/notifications/YYYY-MM-DD.md`。

---

## Step 8：更新排程狀態

```yaml
# 在 01_keyword_research/topics-30.yaml 的對應主題加：
completed_at: 2026-04-19T09:15:32+08:00
wordpress_post_id: 1234
audit_retries: 1  # 花了幾次才通過
```

---

## Step 9：記錄到 log

```bash
echo "$(date -Iseconds) | DAILY_PUBLISH | $DOMAIN | Day-$DAY_NUM | $TOPIC_ID | audit:PASS(retry=$N) | wp:draft($POST_ID) | $(date +%s)s" \
  >> logs/orchestrator.log
```

---

## 完整時間預估

| 步驟 | 預估時間 |
|------|---------|
| Step 1-2 | 5 秒 |
| Step 3（產文） | 1-3 分鐘 |
| Step 4 稽核 | 5 秒 |
| Step 5 若要重試 | 每次 +1-2 分鐘 |
| Step 6 發文 | 10 秒 |
| Step 7-9 收尾 | 5 秒 |
| **總計** | **2-5 分鐘**（含一次重試） |

---

## 排程設定

### 選項 A：系統 cron（推薦）

```bash
crontab -e

# 加入：
0 9 * * * cd /path/to/seo-automation && /usr/bin/env bash -c 'source .env && python -m openclaw run seo-master-orchestrator --workflow daily_publish' >> logs/cron.log 2>&1
```

### 選項 B：OpenClaw 內建 schedule

對 OpenClaw 說：
> 「請每天早上 9:00 自動執行 seo-master-orchestrator 的 daily_publish workflow，執行結果記錄到 logs/cron.log」

### 選項 C：GitHub Actions（如果 repo 在 GitHub）

`.github/workflows/daily_publish.yml`：
```yaml
on:
  schedule:
    - cron: '0 1 * * *'  # UTC 01:00 = 台灣 09:00
jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: |
          pip install -r requirements.txt
          python -m openclaw run seo-master-orchestrator --workflow daily_publish
        env:
          AHREFS_API_TOKEN: ${{ secrets.AHREFS_API_TOKEN }}
          WP_USERNAME: ${{ secrets.WP_USERNAME }}
          WP_APP_PASSWORD: ${{ secrets.WP_APP_PASSWORD }}
```

---

## 疑難排解

### 問題：今天沒排文章
可能 30 天規劃已滿。跑 `onboard_new_client` 重新規劃。

### 問題：稽核一直失敗
- 看 `content/audit_logs/` 最新報告
- 看違規集中在哪條規則
- 可能是 `health.md` 的 prompt 沒說清楚，或 audit.py 規則太嚴
- 把常見違規回報給維護者，調整規則

### 問題：WordPress 發文失敗 401
- Application Password 可能被撤銷
- 重新產一個、更新 `.env`

### 問題：想暫停幾天
- 修改 `01_keyword_research/topics-30.yaml` 的 `scheduled_date`
- 或把 cron 暫停（`crontab -r` 清空）
