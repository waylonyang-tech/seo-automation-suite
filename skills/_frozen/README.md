# Frozen Skills（暫時凍結的 Skill）

這個目錄存放**手動階段用不到、要進入自動化階段才啟用**的 Skill。

## 為什麼凍結？

2026-04-18 的決策：先手動跑一次完整流程，驗證規格合理性之後再寫程式。
手動階段只需要三個核心 Skill：

```
skills/
├── seo-keyword-research     ← 手動做關鍵字選題（用 GSC + AWT）
├── seo-article-writer       ← 手動餵 prompt 給 Claude/ChatGPT
└── seo-wordpress-publisher  ← 手動貼到 WordPress 後台
```

## 凍結的三個 Skill

| Skill | 什麼時候解凍 |
|-------|------------|
| `seo-content-detector` | 當你累積 ≥ 30 篇文章，開始需要自動偵測過時內容時 |
| `seo-performance-analyzer` | 當你想自動產週報、追蹤 GSC/GA4 資料時 |
| `seo-meta-supervisor` | 當前五個 Skill 都穩定運作、有 8+ 次執行紀錄可分析時 |

## 解凍方式

```bash
# 單一 Skill 解凍
mv skills/_frozen/seo-content-detector skills/

# 一次全部解凍（不建議）
mv skills/_frozen/* skills/
```

## 為什麼不直接刪掉？

因為規格都寫完了，砍掉可惜。之後自動化階段會回來用，
只是現在讓它們靜靜待在這裡，不干擾你手動跑流程。
