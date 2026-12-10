## 開發中｜母法授權稽核第一階段

- CI 涵蓋全部 25 項封存測試，並另跑母法授權稽核測試。
- 新增明示制定依據的解析器、可重現關係表、候選證據、時間分流與未解析清單。詳見[方法及案例](docs/ENABLING_LAW.md)。

## v0.3.0 — 2026-12-10

- 新增單檔瀏覽器工作台、反向引用索引、整數級距模擬、沿革及版本比對、離線審查交換。
- 保留 v0.2 的全部候選與統計，不宣稱新增已確認法律錯誤。
- 25項 Python 測試及 Chromium 操作測試通過；無公開部署。

# Changelog

## v0.2.0 — public release candidate, 2026-12-10
- Repackaged the independently developed v0.2 research prototype for public review.
- 394 reference candidates, 707 secondary observations, 9 selected case reviews, 15 regression tests.
- Added bilingual README, reproducibility instructions, methodology, attribution, schema, contribution policy and CI configuration.
- Publication date is not established until this package is actually pushed to GitHub.

## v0.1 — internal prototype
- 352 structural cross-reference candidates; retained in `baseline/` for regression comparison.
