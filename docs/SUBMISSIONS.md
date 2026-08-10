# SUBMISSIONS.md

| date | kaggle id | tag | git | caps/env | pool hash | 摘要 | 本地指标 | 已知缺口 | 线上状态 |
|------|-----------|-----|-----|----------|-----------|------|----------|----------|----------|
| 2026-08-10 | 55397849 | sub/2026-08-10-a | fbd29c3 | 1.32.6/fb9215c5 | — | WHEAT16+CARROT8+land1（E4 `param_grid` 胜出候选 `WHEAT16+CARROT8+fert0/hands0/seed_cost320/buy_land:1`，`winner_terminal=20914.0 ≥ baseline=13645.0` + E5 `BUY_LAND` live + E6 对手追踪器，观测性挂载）；**本轮将引擎从 1.32.4 重钉至 1.32.6（upstream `1fa13d78`，逐字节一致），重建吸收账本（center_interval=24），接线 INV-004，补 CAP-005/006/INV-002/crop-lifecycle 测试；E4/E5/E6 已基于 1.32.6 重验翻回 `done`** | 266 passed, 720 OK, PACKAGE 39.0 KiB/38 | 见下「已知缺口」 | 已提交 PENDING（2026-08-10 05:41，待评分；replay 复核线上引擎==1.32.6 待 scoring 完成后执行） |

> **命名说明**：本次不打 `final/*`——截止 09-30 尚有 5 个开放缺口（INV-011/LED-001、E2E-003/004、A5、A4、η），且 Kaggle 终评取**最后 2 次**提交进 Bradley-Terry，故用蓝图既有 `sub/YYYY-MM-DD-a` 普通提交命名；`bt/1`/`bt/2`（Bradley-Terry 入围提交）留待截止日前锁定末两次时再打。详见 BLUEPRINT §11。
| （回归基线） | — | baseline/v0.1 | 52d3abe | 1.32.6/fb9215c5 | — | pure-crop 16W+4C | 50 passed（历史，已按 1.32.6 重跑） | 无 | 历史 |

## 已知缺口（提交前须知晓，不阻塞提交）

### 本轮已关闭（2026-08-10 引擎重钉 1.32.6）
- `INV-004`：已接线进 `market_planner.py`（:70、:157）生产路径，不再"零调用"；覆盖见 `tests/t3_consumption/test_consumption.py`。
- `CAP-005` / `CAP-006`：已补测试（`tests/t3_consumption/test_consumption.py` cap005/cap006），版本特定哈希匹配与 schema 损坏 fail-closed 均覆盖。
- `INV-002`（Top-10 市场截断 `MAX_MARKET_ORDERS=10`）：已接线（`market_planner.py:170`）并覆盖（`tests/t0_contract/test_schema.py`）。
- `tools/ledger/build.py`：经证据关闭——`budget.json` 无 size-cap 键、代码中无 pack 依赖、既有 `LEDGER_SHA8` 用源码树哈希已满足版本治理，无需新建序列化（BLUEPRINT §7）。

### 仍开放
- `INV-011` / `LED-001`：价格仅锚点断言，无针对官方 `kaggriculture.py:market_price` 的差分测试。
- `E2E-003` / `E2E-004`：标称 exact mirror / param perturbation，实为 agent vs `pass`（跨 seed），true mirror/perturbation 未覆盖。
- `A5`：melon 以 129.1/格·日为筛选锚点首位，但 E4 `param_grid`（`_E4_CROPS`）从未搜索（仅 WHEAT/CARROT）。
- `A4`：§A.1/A.3 的 hands 10–16 雇佣分析未经搜索；E4 实证 `hands ∈ {0,1,2}`、胜出 `hands=0`。
- `η` replay 校准未执行（§4.1，状态 open）。
- ~~`E4/E5/E6` 下游结论**待重验**~~：**已于 2026-08-10 基于 1.32.6 重建账本重验并翻回 `done`**（E4 `winner_terminal=20914.0 ≥ baseline=13645.0` 非回归成立；E5 seed0 reward=5135.0 > 基线且 `land_delta > land_cost`；E6 `coverage=1.000`/`mean_width=24.0`/`p99=0.0353ms` 全达标）。见 BLUEPRINT §15 E4后/E5后/E6后、MODELING §B.4。
