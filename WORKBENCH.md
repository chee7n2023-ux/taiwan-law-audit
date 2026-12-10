# 台灣法規稽核工作台 v0.3.0

本版為 v0.2.0 的獨立延伸，原始成果保留，不新增 GitHub 儲存庫。使用者提供的法務部 XML 快照為 2026-11-27；SHA-256 與 v0.2 完全一致。原始 ZIP 不包含於發行包。

## 使用方式

解壓縮後，以 Chrome、Edge 或其他現代瀏覽器開啟 `Taiwan-Law-Audit.html`。這是內嵌資料的單一 HTML，不需要 API Key 或安裝套件；官方證據網址需要網路。若瀏覽器不允許 file:// 或手機檔案預覽器不執行 JavaScript，可在專案目錄執行 `python -m http.server 8000 --bind 127.0.0.1` 後開啟 `http://127.0.0.1:8000/Taiwan-Law-Audit.html`。不要在公用網路直接暴露開發伺服器。

| 功能 | 本版交付 | 限制 |
|---|---|---|
| 異常搜尋 | 394 引用候選、707 次級觀察，搜尋原文、類型、分流、官方網址、匯出 | 不是 1,101 件已確認錯誤；未新增獨立法律審查 |
| 修法影響 | 65,259 筆條文與區間關聯；附加 55 筆既有整部引用候選；反向查找、選擇第二層、匯出 | 僅既有解析圖；未完整辨識簡稱、前條、款目及所有整部引用；第二層僅線索，非因果或法律義務 |
| 制度模擬 | 全快照執行窄規則的固定費用級距抽取；7 組機械模型、1 組人工轉譯假設，共 8 組（兩部法規） | 非全國通用法規模型；僅非負整數、固定費用。複合條件、身分、新報備例外、實際收費及分數值未完整建模 |
| 版本比較 | 49,995 筆已解析公布／發布沿革事件，單條文文字比較，1 件教育法歷史案例，CLI 批次快照比較 | 沿革不是歷史全文；缺第二份全國真實快照。CLI 以條號比對而非自動推論條文移列或生效日；舊版案例為教育部網頁原文 |
| 審查紀錄 | 新增理由、代號、網址、結論類別、候選 ID 與證據雜湊；本機持久化（瀏覽器允許時）；匯出與匯入合併 | 未部署多人平台、未驗證身分、無中央資料庫或獨立簽章；匯入只核對快照、ID、雜湊與欄位，非驗證審查內容 |

## 真實範例與證據

* 規費法第10條：348 不同具名或歷史名稱外部來源紀錄，分屬348部法規。這是解析圖的下限線索，不代表全部需要修正。[官方原文](https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=G0340107)。
* 電業規費收費標準第2條第1項：499瓩對應10,000元，500瓩對應40,000元；合法分級也可有跳躍。整數模型只是研究工具。[官方原文](https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=J0030070)。
* 多層次傳銷保護機構設立及管理辦法第21條年費：依最後一級列舉兩類對象的假設，500萬元同時命中10,000及20,000元。新報備與停止繳納例外不建模，需法律複核；其他公開研究已報告此案例，不主張首創。[官方原文](https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=J0150020)。
* 國民教育法：2016-05-11[教育部歷史版本](https://edu.law.moe.gov.tw/LawContentHistory.aspx?hid=2500)第2條第2項規範強迫入學；沿革顯示2016-06-01未修第2條，2023-06-21全文修正後相關規範移至第3條。[新版國民教育法](https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=H0070001)、[強迫入學條例](https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=H0070002)。不推論條例失效。

8 組模型總計 43 個費用跳躍的區間起點、1 個重疊區間起點、0 個未覆蓋區間；另有9個其他覆蓋區間起點。這些不是43個漏洞、也不是43件獨立法規錯誤。完整模型證據與假設見 `results/interval_models.json`。各規則只有在設定的整數域內成立。

## 重建及測試

依 `REPRODUCE.md` 取得 v0.2 成果與固定快照後，在根目錄執行：

```sh
python workbench/engine.py build FalV.zip MingLing.zip
python workbench/render.py
python -m unittest -v test_v02 test_v03
```

若要比較真實的兩份 XML 快照，先各自匯出（兩個 ZIP 必須為同一快照；`--codes` 可限制完整法規）：

```sh
python workbench/engine.py export old/FalV.zip old/MingLing.zip --out old.json
python workbench/engine.py export new/FalV.zip new/MingLing.zip --out new.json
python workbench/engine.py diff old.json new.json --out delta.json
```

`workbench/engine.py diff` 對同一法規代碼、條號的文字、刪除註記及法規名稱/狀態進行比較；缺席與正式廢止分別標示，兩者不混用。不支援同日快照或只取得部分條文的法規匯出；兩份不完整法規集合只比較共同代碼。真實全國雙快照尚未測試，使用合成案例驗證比較器。

25項 Python 測試（15項 v0.2 + 10項 v0.3）通過。Chromium 操作測試包括全文、審查、下載及匯入篡改拒絕、影響分析、第二層、兩個費用情境、版本文字比對、390px 寬版面。此環境瀏覽器政策阻擋 file:// 和本機 HTTP 導覽，改用 Playwright `set_content` 載入完整 HTML 進行操作測試；實際 Android／Windows 直接開檔未測試。見 `docs/v03-tests.log`、`docs/v03-browser.log` 和實際畫面截圖。

審查匯出使用 `tw-law-review-v1`；請妥善保存 JSON，清除瀏覽器資料可能遺失本機紀錄。`stable_id` 取候選類型、來源、目標和命中文字的雜湊截短值；是跨快照追蹤輔助，不保證文字改變後仍相同。`evidence_hash` 是基準候選資料與快照的 SHA-256，非數位簽章。

資料與程式授權見 `SOURCES.md`、`LICENSE`。本版研究結果非法律意見，沒有獨立法律專家驗證。
