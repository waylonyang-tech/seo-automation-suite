---
name: seo-wordpress-publisher
description: "Publish articles to WordPress via REST API as draft or published. MANDATORY: for health industry, requires health-compliance-auditor PASS first. Triggers: 發文 上架 publish WordPress"
version: 0.4.1
status: active
---

# WordPress 發文（手動 / 半自動）

> 兩種路徑擇一。A 路徑最簡單、B 路徑較快。都是手動觸發，差別只在「用瀏覽器貼」還是「用 curl 指令」。

---

## 🛑 發文前強制關卡：稽核（health 類必經）

如果文章的 `brand.industry = health`，**絕對不能直接發文**。必須先通過 `seo-health-compliance-auditor`：

```bash
python skills/seo-health-compliance-auditor/scripts/audit.py \
  --article content/drafts/article-01.md \
  --rules-dir skills/seo-health-compliance-auditor/rules/ \
  --output content/audit_logs/

echo "Exit code: $?"
# 0 = PASS，繼續發文
# 1 = FAIL，退回 writer 修改
```

- Exit code **不是 0** → **停止發文流程**，把稽核報告丟給 writer 修改
- Exit code **是 0** → 在文章 frontmatter 加上 `audit_status: PASS` 欄位，進入發文

**這個關卡不是建議，是強制的**。任何試圖繞過的做法都違反合規原則。

---

## 發文前檢查清單（所有類別通用）

- [ ] **health 類**：`audit_status: PASS` 已寫入 frontmatter
- [ ] 標題含主關鍵字
- [ ] slug 是英文 kebab-case、≤ 60 字元
- [ ] meta description ≤ 158 字元、含主關鍵字
- [ ] 至少 3 個內連（連到客戶站內其他文章）
- [ ] 至少 2 個外連（政府網站 + 國際權威）
- [ ] 有特色圖片
- [ ] 所有圖片都有 alt text

---

## 路徑 A：wp-admin 後台貼文（新手推薦）

### 1. 登入後台
- 網址：`客戶網址/wp-admin`
- 點「文章」→「新增文章」

### 2. 填入欄位

| 欄位 | 來源 |
|------|------|
| 標題 | frontmatter `title` |
| 內文 | markdown 貼到區塊編輯器 |
| 網址（slug） | frontmatter `slug` |
| 分類 | 對應客戶的既有分類 |
| 標籤 | 2–5 個 |
| 摘要 | frontmatter `meta_description` |
| 特色圖片 | 上傳一張 |

### 3. SEO 外掛欄位（RankMath / Yoast）

- Focus Keyword：frontmatter `primary_keyword`
- Meta Description：frontmatter `meta_description`
- Schema：選「Article」（有 FAQ 的話再加「FAQ」）

### 4. 先存草稿，點「預覽」

**不要直接發**。點預覽看前台長什麼樣：
- 手機版顯示正常嗎？
- 圖片有載入嗎？
- 連結點得開嗎？
- 目錄（如果有）對嗎？

### 5. 都 OK 才按「發布」

### 6. 發布後

- 複製網址，記到 `03_published/list.md`
- 到 GSC 提交「網址檢查」請求 Google 索引
- 在 `notes.md` 記「花了幾分鐘、遇到什麼問題」

---

## 路徑 B：REST API 半自動發文（進階）

WordPress 5.6+ 內建 REST API，不需裝外掛。這個路徑等你熟悉 A 路徑後再用。

### B-1 前置設定（一次性）

**在 WordPress 建 Application Password**：
1. 後台 → 使用者 → 個人資料
2. 最下面找「應用程式密碼」（Application Passwords）
3. 輸入名稱（例：`SEO Automation`）點「新增應用程式密碼」
4. **複製出現的密碼**（格式像 `abcd efgh ijkl mnop qrst uvwx`，只出現一次）
5. 存到 `.env`：
   ```bash
   WP_USERNAME=你的帳號
   WP_APP_PASSWORD=abcd efgh ijkl mnop qrst uvwx
   WP_BASE_URL=https://你的客戶網址
   ```

**驗證能連線**：
```bash
source .env
curl -u "$WP_USERNAME:$WP_APP_PASSWORD" \
  "$WP_BASE_URL/wp-json/wp/v2/users/me"
```
應該回傳你的使用者資料 JSON。

### B-2 準備要發的資料（JSON）

把 markdown 轉成 HTML（下面 `md_to_html` 章節有做法），然後組成：

```json
{
  "title": "文章標題",
  "slug": "english-kebab-case",
  "content": "<p>轉好的 HTML...</p>",
  "excerpt": "meta description 內容",
  "status": "draft",
  "categories": [1],
  "tags": [2, 3]
}
```

⚠️ **強烈建議 `status` 先設 `draft` 不要設 `publish`**，貼上去還是先進後台預覽，確認沒問題再按發布。

### B-3 發文指令

```bash
source .env

curl -X POST "$WP_BASE_URL/wp-json/wp/v2/posts" \
  -u "$WP_USERNAME:$WP_APP_PASSWORD" \
  -H "Content-Type: application/json" \
  -d @post.json
```

回傳會有 `id`（post_id）、`link`（網址）、`status` 等資料。

### B-4 更新既有文章

```bash
POST_ID=1234

curl -X POST "$WP_BASE_URL/wp-json/wp/v2/posts/$POST_ID" \
  -u "$WP_USERNAME:$WP_APP_PASSWORD" \
  -H "Content-Type: application/json" \
  -d '{"content": "新的 HTML 內容"}'
```

### B-5 SEO 外掛的 meta 欄位

**RankMath**（需要 REST API 擴充，預設沒開放）：
```json
{
  "meta": {
    "rank_math_focus_keyword": "主關鍵字",
    "rank_math_description": "meta description"
  }
}
```

**Yoast**（類似）：
```json
{
  "meta": {
    "_yoast_wpseo_focuskw": "主關鍵字",
    "_yoast_wpseo_metadesc": "meta description"
  }
}
```

**注意**：RankMath / Yoast 的 meta 欄位**預設不能從 REST API 寫入**，需要在 WordPress 裝一個小外掛開放（例如 `REST API Meta Support`）。手動階段建議先不用這條，focus keyword / meta description 到後台手動填就好。

### B-6 特色圖片上傳

特色圖片要分兩步：
1. 先 POST `/wp-json/wp/v2/media` 上傳圖片 → 拿 `media_id`
2. 再 POST `/wp-json/wp/v2/posts` 時帶 `"featured_media": {media_id}`

### B-7 Markdown → HTML 的簡易做法

如果不想寫 Python，用命令列工具：
```bash
# 安裝：brew install pandoc（Mac）或 apt install pandoc（Linux）
pandoc article.md -o article.html --from=markdown --to=html
```

或用線上工具：`https://markdowntohtml.com/`（但客戶資料不要貼上去）。

---

## 發文後（A 和 B 都適用）

- 複製發出去的網址，記到 `03_published/list.md`
- 到 Google Search Console 提交「網址檢查」→「要求索引」
- 在 `notes.md` 記「花了幾分鐘、遇到什麼問題」

---

## 路徑選擇建議

| 情境 | 建議路徑 |
|------|---------|
| 完全沒用過 WordPress REST API | A |
| 發 1–3 篇 | A（太少不用 API） |
| 發 10 篇以上 | B（節省重複動作時間） |
| 要排程自動化 | 先把 B 練熟，再考慮寫 Python |
| 多客戶多網站 | B（每個客戶的 WP 都用同樣指令） |

---

## 手動跑完後回來問自己

- 用 A 還是 B？為什麼？
- 每次發文真正卡時間的步驟是什麼？
- 哪些欄位「每次填法都一樣」？（這些最適合自動化）
- 哪些欄位「每次都要判斷」？（這些保留人工）
- 稽核腳本有沒有誤擋？（假陽性 false positive）

答案記到 `notes.md`。

---

## 安全提醒

- ❌ 不要把 `WP_APP_PASSWORD` commit 到 git
- ❌ 不要在公開的程式碼範例裡留真實密碼
- ✅ Application Password 可以隨時在 wp-admin 後台撤銷，萬一外洩能快速止損
- ✅ 建議為每個自動化工具建一個獨立的 Application Password，方便追蹤
