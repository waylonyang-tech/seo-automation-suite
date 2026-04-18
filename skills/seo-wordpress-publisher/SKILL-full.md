---
name: seo-wordpress-publisher
description: "Use this skill to publish or update WordPress articles via REST API. Handles two cases: (1) PUBLISH new drafts from content/drafts/; (2) APPLY updates from content/updates/ to existing posts. Pings sitemap after publish/update, records an update event in content/published/{slug}.md frontmatter (timestamps + reason), and writes post_id back for downstream Skills. Triggers: '發布文章', 'publish', '上架更新', 'apply update'. Status: SPEC (Phase 3)."
version: 0.2.0-spec
status: spec
---

# WordPress REST API Publisher — 發布與更新

> Phase 3 Skill。升級為雙模式以搭配 article-writer 的雙模式。

---

## Mode A：PUBLISH（新文章首發）

輸入：`content/drafts/*.md`
行為：`POST /wp-json/wp/v2/posts`（新增）
後續：檔案移到 `content/published/`，frontmatter 回填 `wordpress_post_id`、`published_at`

---

## Mode B：UPDATE（已發布文章的差異化更新）

輸入：`content/updates/*.md`（已通過人類審核的 diff）
行為：`POST /wp-json/wp/v2/posts/{id}`（更新）
關鍵：更新時**強制更新 `modified` 日期**，讓 Google 重新索引

後續：
1. 檔案移到 `content/published/`（覆蓋原本 post_id 對應的檔）
2. 原 `content/updates/` 檔案留 stub 紀錄更新事件
3. 在 `content/published/{slug}.md` frontmatter 追加 `update_history`：

```yaml
update_history:
  - date: "2026-04-17"
    reason: "S4: query 排名下降 + S2: 連結失效"
    sections_changed: 3
    commit: "abc1234"
  - date: "2026-01-10"
    reason: "S1: 超過 180 天未更新"
    sections_changed: 1
    commit: "def5678"
```

這段 `update_history` 是 meta-supervisor 計算「更新成功率」的關鍵資料。

---

## 共用步驟

1. 檢查 frontmatter 完整性（title / slug / meta_description / author）
2. Markdown → HTML 轉換（保留 schema.org 標記、FAQ JSON-LD）
3. 若有 `featured_image`，先上傳至 Media Library 取回 media_id
4. 呼叫 REST API：
   - 新增：`POST /wp-json/wp/v2/posts`
   - 更新：`POST /wp-json/wp/v2/posts/{id}`
5. 若 SEO plugin 為 RankMath/Yoast，用對應的 meta endpoint 寫入
6. **Ping sitemap**：
   ```
   GET https://www.google.com/ping?sitemap=https://{site}/sitemap.xml
   GET https://www.bing.com/ping?sitemap=https://{site}/sitemap.xml
   ```
7. 成功後 Git commit（檔案移動 + frontmatter 更新）

---

## 認證

**Application Passwords**（不是登入密碼）：
```python
from requests.auth import HTTPBasicAuth
auth = HTTPBasicAuth(os.environ["WP_USERNAME"], os.environ["WP_APP_PASSWORD"])
```

---

## 初期安全設定

MVP 強烈建議：
- Mode A 預設 `status: draft`，人工按發布
- Mode B 預設 `status: draft` 也行（但 WordPress 會覆蓋原文為 draft，不建議）——改成「先在 staging 站上發 → 確認 → 再上 production」

---

## 待實作

- `scripts/wp_client.py` — 核心 REST API 呼叫
- `scripts/publish_new.py` — Mode A
- `scripts/apply_update.py` — Mode B，含 update_history 寫回
- `scripts/md_to_html.py` — 含 schema 處理
- `scripts/ping_sitemap.py` — Google/Bing sitemap ping
- `scripts/rankmath_adapter.py` / `scripts/yoast_adapter.py`
