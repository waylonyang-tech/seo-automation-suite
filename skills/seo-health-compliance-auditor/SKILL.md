---
name: seo-health-compliance-auditor
description: "Audit Traditional Chinese health articles against Taiwan regulations. Scans for banned phrases, checks required sections, validates sources. Hard-blocks publishing on any violation. Triggers: '稽核', '療效檢查', 'health audit'."
version: 0.1.1
status: active
---

# 健康文章稽核機制

> **這個 Skill 是 health 類文章發布前的強制關卡。**
> 只要 `brand.industry = health`，從 writer 出來的每一篇文章必須通過這個 Skill 才能進入 publisher。

---

## 為什麼要獨立成一個 Skill

健康文章違規的後果嚴重：
- **法律責任**：《食品安全衛生管理法》最高罰 400 萬、《醫療法》最高罰 25 萬
- **品牌傷害**：一次違規被檢舉，客戶信任立刻崩潰
- **Google 懲罰**：YMYL 類違規會整站被降權

因此稽核不能跟撰寫混在一起——**writer 的目標是產出好內容，auditor 的目標是確保不會出事**。兩者目標不同，責任分開才能各自做好。

---

## 三層稽核機制

### Layer 1：人工檢查清單（手動階段立刻可用）

見 `rules/manual_checklist.md`。稽核人員對照文章逐項打勾，任一項不過就退回給 writer。

### Layer 2：自動腳本掃描（自動化階段）

`scripts/audit.py` 執行三類掃描：
- **禁用詞詞典比對**（`rules/banned_phrases.yaml`）
- **必備結構偵測**（免責聲明、就醫提醒、引用來源）
- **權威來源檢查**（至少 1 個政府網站、至少 1 個國際權威）

### Layer 3：發文硬閘門

```
writer 產出草稿 → audit.py 執行
    ↓
  ┌───有違規?───┐
  ↓             ↓
  YES           NO
  ↓             ↓
擋下發文    → publisher
寫入 audit_log
通知 writer 修改
```

**任何一項違規都擋下**——不是警告，是阻擋。writer 修改後要重新跑稽核。

---

## 執行時機

- **新文章發布前**：必須跑
- **文章更新時**：如果動到敏感段落（療效描述、禁用詞邊界），必須重跑
- **batch 文章產出**：每篇都要個別稽核，不能 batch 通過

---

## 輸出

### 通過

```yaml
audit_status: PASS
audit_date: 2026-04-18T14:32:00+08:00
audit_version: 0.1.0
rules_checked: 28
violations_found: 0
warnings: 2  # 非阻擋性提醒
reviewer: "audit.py (automated)"
```

寫入文章 frontmatter，publisher 讀到 `PASS` 才會發文。

### 不通過

```yaml
audit_status: FAIL
audit_date: 2026-04-18T14:32:00+08:00
violations:
  - rule_id: R001
    severity: HARD
    line: 42
    matched: "有效改善睡眠品質"
    reason: "違反《食品安全衛生管理法》第 28 條——食品不得宣稱療效"
    suggestion: "改為「許多人反映規律作息後睡眠狀況有改善」"
  - rule_id: R003
    severity: HARD
    line: 118
    matched: "作為營養師"
    reason: "違反《營養師法》——客戶無營養師證照不得使用此稱謂"
    suggestion: "改為「整理公開資料」或「我們團隊研究後」"
```

寫到 `content/audit_logs/YYYY-MM-DD-{slug}-audit.md`，publisher 看到 `FAIL` 會直接退回。

---

## 檔案結構

```
seo-health-compliance-auditor/
├── SKILL.md                       # 本文件
├── rules/
│   ├── manual_checklist.md        # 人工檢查清單（手動階段立刻用）
│   ├── banned_phrases.yaml        # 禁用詞詞典（腳本讀取）
│   ├── required_sections.yaml     # 必備結構定義
│   └── authoritative_sources.yaml # 權威來源白名單
└── scripts/
    └── audit.py                   # 自動稽核腳本（待實作）
```

---

## 跟其他 Skill 的分工

```
keyword-research → (產選題)
    ↓
article-writer → (產草稿，含 health.md 規則)
    ↓
🟥 health-compliance-auditor → (稽核，必經)
    ↓
    ├── PASS → wordpress-publisher
    └── FAIL → 退回 article-writer 修改
```

**article-writer 的 `prompts/health.md` 已經把規則寫進去，為什麼還要稽核？**

因為 LLM **不保證每次都遵守指令**。尤其是：
- 長文產出時後段忘了前段規則
- 使用者追問改寫時引入新違規
- Prompt injection（使用者無意中給的主題字眼讓 LLM 破戒）

Writer 的規則是「預防」，Auditor 的稽核是「把關」——兩者缺一不可。

---

## 手動階段怎麼用

1. writer 產出草稿存到 `02_article_drafts/`
2. 打開 `rules/manual_checklist.md`
3. 對著文章逐項打勾
4. 任何一項打 ❌ → 退回 writer
5. 全部 ✅ → 在文章 frontmatter 加上 `audit_status: PASS`
6. 進入發文流程

## 自動化階段怎麼用

```bash
python skills/seo-health-compliance-auditor/scripts/audit.py \
    --article content/drafts/article-01.md \
    --rules-dir skills/seo-health-compliance-auditor/rules/ \
    --output content/audit_logs/
```

Exit code：
- `0`：PASS
- `1`：FAIL（有硬違規）
- `2`：腳本錯誤

publisher 會看 exit code，非 0 就拒絕發文。

---

## 版本紀錄

- v0.1（2026-04-18）：初版，納入台灣《食安法》《健康食品管理法》《醫療法》《營養師法》《心理師法》《化粧品衛生安全管理法》六部法規紅線
