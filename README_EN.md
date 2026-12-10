# Taiwan Law Audit

The development branch adds a reproducible screen for explicit statutory enabling citations in administrative orders. See the [method and examples](docs/ENABLING_LAW.md) and [review queue](results/enabling-law/candidates.csv).

[繁體中文](README.md) · [Methodology](docs/METHODOLOGY.md) · [Sources](SOURCES.md) · [Reproduction](REPRODUCE.md)

An independent, reproducible Python research prototype for auditing cross-references and structural anomalies in Taiwan (Republic of China) central legislation. It does **not** claim to formalize the law in Lean or prove legal contradictions.

## v0.2.0 — snapshot 2026-11-27

| Metric | Count |
| --- | ---: |
| Registered laws and orders | 11,809 |
| Article/item records | 222,172 |
| Records scanned in laws not marked repealed | 162,392 |
| Explicit or heuristically resolved article references | 60,233 |
| Cross-reference candidates | 394 |
| Secondary observations | 707 |
| Selected reviewed cases, including negative examples | 9 |

Candidates are **not confirmed legal errors**. The 707 observations are a separate class and must not be added to the 394 as a count of confirmed faults. Nine selected cases include five checks of text or target status, one exception context and three negative examples. No independent legal expert review or representative accuracy study has been completed.

See [candidate data](results/triaged_references.csv), [secondary observations](results/triaged_observations.csv), [case evidence](results/reviewed_cases.csv) and [summary](results/summary.json). Official sources are linked per record.

The system relies on a single official snapshot and heuristic parsing; temporal applicability, exceptions, historical article versions, scope and semantic contradictions require further work. Not legal advice.

## Reproduce

Python 3.10+; standard library only. Download `FalV.zip` and `MingLing.zip` from the Ministry of Justice datasets in [SOURCES.md](SOURCES.md) and verify hashes before running:

```sh
python audit_v02.py FalV.zip MingLing.zip --out results --baseline baseline
python triage.py FalV.zip MingLing.zip --out results
python build_review.py
python -m unittest -v test_v02
```

The selected case builder is specific to the released snapshot; do not apply its case IDs to a newer snapshot without rechecking. The tests can run against committed outputs alone.

Inspired by [lean-us-law](https://github.com/lexifina/lean-us-law) and [dvns-law](https://github.com/dg996/dvns-law). Related independent research includes [lean-cn-law](https://github.com/YinkaiYu/lean-cn-law) and [lean-tw-law](https://github.com/yu2001-s/lean-tw-law). No priority claim is made. Original code: MIT; government material retains source terms.
