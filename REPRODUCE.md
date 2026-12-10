# Reproduce｜重現研究

1. 下載 `SOURCES.md` 所列兩份 XML ZIP。核對 SHA-256 與 `results/summary.json`；如果已被更新，請勿宣稱重現了舊快照的結果。
2. 以 Python 3.10+ 在根目錄執行：

```sh
python audit_v02.py FalV.zip MingLing.zip --out results --baseline baseline
python triage.py FalV.zip MingLing.zip --out results
python build_review.py
python -m unittest -v test_v02
```

初版基準 `baseline/` 保留 352 筆候選等資料，用於檢查 v0.2 是否重現既有去重鍵。`audit.py` 也是 v0.2 的共用解析器。`build_review.py` 是固定個案整理程式，不是網路查核器；僅適用本次快照。新快照應輸出至另一目錄，重新核對個案、更新基準與測試後才公開。

測試：不下載原始 ZIP，直接執行 `python -m unittest -v test_v02` 即可檢查現有結果的一致性、特定解析規則及反例。通過測試不等同所有法律引用已正確解析，更不代表確認法律錯誤。

完整方法見 [docs/METHODOLOGY.md](docs/METHODOLOGY.md)；公開版測試執行紀錄見 `docs/release_tests.log`。
