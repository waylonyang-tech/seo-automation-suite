# Industry-specific prompts

本目錄存放每個產業的撰寫指引。Writer 執行時會組合：

```
_base.md（共用規則）
  + {industry}.md（該客戶的產業）
  + topic_specific_context（該篇文章的關鍵字、outline）
= 最終 prompt
```

---

## 檔案狀態

| 檔案 | 狀態 | 說明 |
|------|------|------|
| `_base.md` | ✅ 完成 | 所有產業共用規則 |
| `default.md` | ✅ 完成 | 無法歸類時的通用版 |
| `health.md` | ✅ 完成 | 台灣 B2C 健康保健（YMYL 最高等級）|
| `finance.md` | 🚧 待寫 | 金融、保險、投資（YMYL 要特別小心）|
| `tech_b2b.md` | 🚧 待寫 | SaaS、API、開發工具 |
| `ecommerce.md` | 🚧 待寫 | 電商、零售、商品評測 |
| `legal.md` | 🚧 待寫 | 法律、合約、合規 |
| `local_services.md` | 🚧 待寫 | 地區服務 |
| `education.md` | 🚧 待寫 | 學習、課程 |

---

## 寫新產業 prompt 的模板

複製以下結構開始寫：

```markdown
# {產業名稱} 撰寫指引

## 產業特性
- 讀者是誰？（從業者、消費者、學生…）
- 他們搜尋時最在意什麼？（價格、安全、效率…）
- YMYL（Your Money Your Life）合規要求？

## 語氣與風格
- 專業度程度（1–5）
- 偏技術向還是消費向

## 必須引用的來源類型
- 例：health 必須引用 WHO/NIH/Wikipedia
- 例：finance 必須引用央行、金管會

## 禁止事項
- 例：health 禁止提供診斷
- 例：legal 禁止提供法律建議

## 結構特殊要求
- 例：ecommerce 需要優缺點對稱
- 例：tech_b2b 需要比較表格

## 範例開頭 / 範例結尾
- 給 2–3 個該產業典型的好開頭
```

---

## YMYL 產業的特別提醒

`health`、`finance`、`legal` 被 Google 歸為「Your Money Your Life」類別，審查標準比一般文章嚴格。寫這三個產業的 prompt 時必須加入：

1. 顯著的免責聲明區塊
2. 只引用頂級權威來源
3. 禁止絕對化用詞
4. 作者要有明確資歷
5. 定期更新（至少每 6 個月）

AutoSEO 那個網站的 peptide 文章開頭有「Your Money Your Life compliant content」提醒，就是因為這類文章風險高。

---

## 初期建立策略

你**不需要一次寫完 8 個**。建議順序：

1. 先用 `_base.md` + `default.md` 跑
2. 接到第一個客戶時，寫他所屬的產業（例如客戶是電商 → 寫 `ecommerce.md`）
3. 之後每接一個新產業的客戶才擴充
4. 累積到 5–6 個產業後，回頭優化前面寫的版本（因為那時你累積足夠經驗了）
