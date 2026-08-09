# SUBMISSIONS.md

| date | kaggle id | tag | git | caps/env | pool hash | 摘要 | 本地指标 | 已知缺口 | 线上状态 |
|------|-----------|-----|-----|----------|-----------|------|----------|----------|----------|
| 2026-08-09 | — | l2b-e6 | 9e2a67e | 1.32.4/9741c047 | — | WHEAT16+CARROT8+fert10+land1（E4 `param_grid` 胜出 + E5 `BUY_LAND` live + E6 对手追踪器，观测性挂载） | 216 passed, 720 OK, PACKAGE 37.2 KiB/41 | 见下「已知缺口」 | 待提交 |
| （回归基线） | — | baseline/v0.1 | 52d3abe | 1.32.4/9741c047 | — | pure-crop 16W+4C | 50 passed（历史） | 无 | 历史 |

## 已知缺口（提交前须知晓，不阻塞提交）
- `INV-004`：`check_shed_inequality` 已实现并单测，但生产路径零调用（未接线保护）。
- `INV-011` / `LED-001`：价格仅锚点断言，无针对官方 `kaggriculture.py:market_price` 的差分测试。
- `CAP-005` / `CAP-006`：版本特定哈希匹配与 schema 损坏**无测试覆盖**。
- `E2E-003` / `E2E-004`：标称 exact mirror / param perturbation，实为 agent vs `pass`（跨 seed），true mirror/perturbation 未覆盖。
- `A5`：melon 以 129.1/格·日为筛选锚点首位，但 E4 `param_grid`（`_E4_CROPS`）从未搜索（仅 WHEAT/CARROT）。
- `A4`：§A.1/A.3 的 hands 10–16 雇佣分析未经搜索；E4 实证 `hands ∈ {0,1,2}`、胜出 `hands=0`。
- `tools/ledger/build.py`：`ledger.pack` 序列化仍未建（逾期未兑现）。
- `η` replay 校准未执行（§4.1，状态 open）。
