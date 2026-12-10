# Results schema｜結果資料字典

CSV 為 UTF-8（含 BOM）；`summary.json` 與 `triage_summary.json` 為統計。每個候選 ID 僅對當前資料快照與程式版本穩定，跨版本需以類型、來源代碼/條文、目標代碼/條文等去重鍵追溯。

- `candidates.csv` / `triaged_references.csv`：`id` 候選 ID、`kind` 偵測類型、`source_*` 來源法規、`target_*` 目標法規、`matched_text` 解析字串、`context` 正規化語境、`modes` 解析模式、`priority` 初步排序、`baseline_id` 初版 ID、`delta` 新增/保留；分流表額外含 `review_class`、刪除公布沿革證據等。
- `observations.csv` / `triaged_observations.csv`：`OBS-*` 次級觀察及分流；與引用候選可能重疊。
- `references.csv`：引用關聯明細；`mode` 包含 named、historical_title、shorthand、local、range_interior。offset 指向正規化後文字，不是原 XML 位址。
- `reviewed_cases.csv`：個案文字/狀態核對與反例，`review_result`、`review_note`、`online_sources`、`review_date`、`independent_legal_review` 明示限制。
- `law_index.csv`、`historical_names.csv`、`ambiguous_refs.csv`：索引、歷史名稱及未決指涉；`baseline_not_reproduced.csv`：未重現的初版候選。

`review_class` 為分流，不是法律判決或機率；`context` 正規化後的節錄不等同逐字原文，請以官方網站核對。完整欄位以各 CSV 表頭為準。
