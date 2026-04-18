---
name: seo-article-writer
description: "Write 2,500-word SEO articles in Traditional Chinese following industry-specific prompts (health, finance, etc.). Outputs markdown with frontmatter. Triggers: 寫文章 產草稿 write article"
version: 0.3.1
status: active
---

# SEO 文章撰寫（手動模式）

> 手動階段用 Claude.ai 或 ChatGPT 對話介面，不呼叫 API。
> 完整版規格在 `SKILL-full.md`。

---

## 你需要的兩個檔

- `prompts/_base.md`（所有文章共用規則）
- `prompts/{industry}.md`（對應客戶產業，例：`health.md`）

---

## 操作步驟

### 1. 組裝 prompt

打開 Claude.ai 或 ChatGPT，**在對話開頭先貼兩件東西**：

```
[貼 _base.md 的全部內容]

---

[貼 health.md 的全部內容]

---

我要寫一篇文章，資訊如下：

主題：（從 topics.md 貼過來）
目標 query：...
大綱：
- ...
- ...

請遵照上面的指引產出完整文章。繁體中文、2,500 字左右、含 FAQ。
```

### 2. 拿到草稿後的人工檢查

用 `prompts/health.md` 最後的**「寫完前的檢查清單」**逐項確認。

**最容易出事的是禁用詞**。優先檢查這幾個：
- ❌ 治療、治癒、療效、預防疾病
- ❌ 最、唯一、保證、100%
- ❌ X 天瘦 X 公斤、燃脂、局部瘦身
- ❌ 治療憂鬱/焦慮/失眠（如果是身心靈題材）
- ❌ 作為營養師、我的臨床經驗（你沒證照不能用）

發現違規 → 貼違規那句給 LLM 說「這句違反 XX 規則，請改寫」。

### 3. 加個人經驗

LLM 寫的有「罐頭感」，加一段你或客戶團隊真實經驗。

```
去年我們團隊嘗試 XXX，過程中發現 YYY。這個經驗不是每個人都適用，
但如果你也是 {族群}，可以參考看看。
```

這段能提升 E-E-A-T 分數。

### 4. 存檔

存到 `02_article_drafts/article-XX-{slug}.md`，頂部加 frontmatter：

```yaml
---
title: "文章標題"
slug: "english-kebab-case"
meta_description: "158 字元內摘要，含主關鍵字"
primary_keyword: "主要關鍵字"
category: "減肥運動"
draft_date: "2026-04-18"
status: "pending_review"
---
```

---

## 手動跑完後回來問自己

- LLM 第一次產出有幾項違規？
- 你改了多少段才滿意？
- 有沒有發現 `health.md` 沒列到的新禁用詞？

把答案記到 `notes.md`。這些是之後寫 `eeat_gate.py` 的素材。
