# Taiwan Law Audit｜台灣中央法規自動稽核

開發分支的母法授權稽核已提供[方法、核對案例與重現指令](docs/ENABLING_LAW.md)及[105 筆待複核關係](results/enabling-law/candidates.csv)。

**v0.3.0 法規稽核工作台已加入。** 開啟 `Taiwan-Law-Audit.html` 使用五項工具；完整操作、驗證與限制見 [WORKBENCH.md](WORKBENCH.md)。以下保留 v0.2 的研究基準。

[English](README_EN.md) · [研究報告](REPORT.md) · [方法與限制](docs/METHODOLOGY.md) · [重現流程](REPRODUCE.md) · [資料來源](SOURCES.md)

一項獨立、可重現的開源研究，將台灣中央法規視為可檢查的規則網絡，尋找失效引用、疑似文字異常及修法連動問題。現階段以 Python 結構分析為核心，**未使用 Lean，也不宣稱已證明法律矛盾或經律師認證**。

## 首次公開版 v0.2.0

資料快照：**2026-11-27**（法務部全國法規資料庫）；研究紀錄日期：2026-12-10。

| 法規總數 | 條文／點次紀錄 | 引用候選 | 次級觀察 |
| ---: | ---: | ---: | ---: |
| 11,809 | 222,172 | 394 | 707 |

實際掃描 8,282 部未標記廢止法規、162,392 筆條文／點次紀錄（含刪除紀錄）；解析 60,233 次明確或推定條號引用。另有 5,026 筆區間內已存在條號關聯。未標廢止不等於現行有效。

**394 筆是待審查候選，707 筆是性質不同的次級訊號；不可合計宣稱已確認 1,101 個錯誤。** 9 件選定案例含 5 件原文或目標狀態交叉核對、1 件例外語境及 3 件反例，沒有獨立法律專家複核，也不是代表性抽樣。

| 引用候選類型 | 筆數 |
| --- | ---: |
| 廢止法規的特定條文 | 191 |
| 已刪除的其他法規條文 | 71 |
| 不存在的其他法規條號 | 58 |
| 整部廢止法規 | 55 |
| 自身已刪除條文 | 13 |
| 自身不存在條號 | 6 |

## 代表案例

- [人體生物資料庫管理條例第 25 條](https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=L0020164)：仍列有違反第 29 條的罰鍰規定，但第 29 條已刪除（2012-08-08 公布）。實際裁罰效果須另行研究。
- [強迫入學條例第 1 條](https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=H0070002)：引用國民教育法第 2 條第 2 項；2023 年全文修正後，現行第 2 條只一項，相關強迫入學規定見 [第 3 條](https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=H0070001)。仍須核對修法沿革及適用效果。
- [優秀運動選手培養辦法第 4 條](https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=H0120073)：資料庫出現「或或」字樣；原始發布公報尚未核對。

更多案例與反例請見 [reviewed_cases.csv](results/reviewed_cases.csv)。以上不表示法律當然無效。

## 公開資料

| 檔案 | 內容 |
| --- | --- |
| [triaged_references.csv](results/triaged_references.csv) | 394 筆引用異常候選、證據、官方網址與分流 |
| [triaged_observations.csv](results/triaged_observations.csv) | 707 筆次級觀察與分流 |
| [reviewed_cases.csv](results/reviewed_cases.csv) | 9 件個案核對及反例 |
| [summary.json](results/summary.json) | 資料規模、分類與原始資料 SHA-256 |
| [triage_summary.json](results/triage_summary.json) | 分流統計 |
| [references.csv](results/references.csv) | 65,259 筆引用及區間關聯 |
| [historical_names.csv](results/historical_names.csv) | 1,871 筆更名沿革事件 |
| [SCHEMA.md](results/SCHEMA.md) | 資料欄位與判讀規則 |

## 快速開始

Python 3.10+，僅使用標準函式庫。將法務部兩份 ZIP 放到根目錄，依序執行：

```bash
python audit_v02.py FalV.zip MingLing.zip --out results --baseline baseline
python triage.py FalV.zip MingLing.zip --out results
python build_review.py
python -m unittest -v test_v02
```

舊快照才能重現本版固定 ID 及個案。新版資料不可直接執行 `build_review.py` 沿用舊案例，須重新核對。已公開的輸出可直接執行最後一行測試，不需下載 ZIP。

## 研究方向

1. 引用的版本、生效時間與過渡適用，並排除合法例外。
2. 法條移列與語意錯引、罰則及母法授權關係。
3. 獨立法學複核、公開標註集與精確率／召回率評估。
4. 修法影響分析、政策計算邊界與形式化規則；未完成項目不計入已交付成果。

## 相關研究

受 [Lexifina](https://github.com/lexifina/lean-us-law)、[dvns-law](https://github.com/dg996/dvns-law) 的法律稽核方向啟發。另有 [lean-cn-law](https://github.com/YinkaiYu/lean-cn-law) 與 [lean-tw-law](https://github.com/yu2001-s/lean-tw-law) 等相關公開研究。本專案為獨立 Python 實作，不主張首創，不使用其程式或定理充作自身成果。

## 授權與免責

專案原創程式碼採 MIT 授權；引用政府資料保留原來源與適用授權（見 [SOURCES.md](SOURCES.md)）。研究用途，非官方錯誤清單、法律意見或個案適用判斷。歡迎透過 Issue 提供官方證據、反例或修正建議；請勿提交個人敏感資料。

## 開發與封存紀錄

[專案歷史與決策](docs/PROJECT_HISTORY.md) · [後續研發路線圖](docs/ROADMAP.md) · [封存版本清單](docs/ARCHIVE_MANIFEST.json)
