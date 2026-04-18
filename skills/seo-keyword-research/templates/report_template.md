# SEO 關鍵字研究報告 — {{site}}

**產出日期**：{{date}}
**資料來源**：{{data_source}}
**分析者**：seo-keyword-research skill v{{skill_version}}
**競品對照**：{{competitors}}

---

## 一、Executive Summary

> 本節是給人看的 3 段摘要，其他部分是給 agent / 追蹤用的結構化資料。

**現況**：{{summary_current}}

**機會**：{{summary_opportunity}}

**下一步**：{{summary_next_step}}

---

## 二、現有文章健檢（Top {{audit_count}} by traffic）

| URL | 主要 query | 排名 | 月搜量 | 標籤 | 建議 |
|-----|-----------|------|--------|------|------|
{{audit_table}}

---

## 三、本週 Quick Wins（建議立刻執行）

### QW-1：{{qw1_title}}
- **文章**：{{qw1_url}}
- **動作**：{{qw1_action}}
- **預期效益**：{{qw1_impact}}
- **預估工時**：{{qw1_effort}}

### QW-2：...

### QW-3：...

---

## 四、30 篇新題目規劃

> 依 priority 排序。P0 = 本月完成，P1 = 下月，P2 = 之後。

### P0（本月 10 篇）

{{topics_p0_yaml}}

### P1（下月 10 篇）

{{topics_p1_yaml}}

### P2（之後 10 篇）

{{topics_p2_yaml}}

---

## 五、下個月行動建議

1. {{action_1}}
2. {{action_2}}
3. {{action_3}}

---

## 六、附錄：資料來源與方法

- **資料時間**：{{data_date}}
- **分析腳本**：`scripts/{{script_name}}`
- **原始資料**：`data/{{raw_data_path}}`
- **執行日誌**：`logs/{{log_path}}`

---

<!-- 以下區塊給 meta-supervisor 讀取，請勿手動修改 -->
<!-- META_BEGIN -->
```yaml
skill: seo-keyword-research
skill_version: {{skill_version}}
run_id: {{run_id}}
duration_seconds: {{duration}}
api_units_used: {{api_units}}
topics_generated: 30
audit_items: {{audit_count}}
data_source: {{data_source}}
errors: {{error_count}}
```
<!-- META_END -->
