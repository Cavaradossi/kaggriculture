# Kaggriculture Research Portfolio

## 1. 当前状态

2026-09-08：研究控制线仍是冻结 King `56079669`。根 `main.py` 是可维护的 King 单文件策略；冻结源码在
`tests/fixtures/submissions/manifest.json`。Tschinkel restore `56079695` 是安全锚，不是对照。
Hungarian `src/agent/` 不是上传控制。

K-MARKET-01、K-CASH-ANIMAL-01 均为 `DECIDED_REJECT`。`CARD-PUBLIC-PACKAGE-HUNT` 为 `DECIDED`。
补丁未合入 `main`。本分支 `exp/win/public-package-hunt-2026-09-08` 在狩猎卡决后停止，不在此开生产卡、不 Wilson、不上传、不 push。

固定 seeds 0–7 是整理回归探针，不是未见 Wilson 样本。

## 2. 路线组合看板

**下一步：隔离整包生产卡（slug=`salemali7/kaggriculture-2900`）。必须新分支 `PRODUCTION_CANDIDATE`。**

依据：狩猎 `recommended_next_slug=salemali7/kaggriculture-2900`（seed-0 vs PASS digest `e60a9812…`，reward 157087，≠ King `2861fa46…` / Tschinkel `a26889f3…` / 已上传 yamakawanin multi-route）。公开窗 `named_unique_change=null`，不能一句话点名 King 单一可执行节点。整包优先于 King 单节点。

不要做：King 单节点生产卡；本分支续开诊断或生产；再 pull 同族第 N 份；未隔离安全门就上传。

## 3. 关键实现与证据边界

King 依据商店阶段选择预存动作序列，再用公开状态做局部覆盖。它不是统一最优规划器。
对 PASS / Tschinkel 的成对胜率不能证明对冻结 King 有改善。动作指纹相同不是策略收益。
公开 BT 分必须带 `captured_at`。被替代细节见 `EXPERIMENT_HISTORY.md`。

## 4. 当前研究卡片

### K-MARKET-01 公开状态下的销售变现门控（DECIDED_REJECT）

- **class**: DIAGNOSTIC; **submission_capable**: no
- **分支**: `exp/win/market-gating-diagnostic`（不合并）
- **实现**: `market_tail` 在 `shed>=90` 且 `price>1` 时追加最多 2 件尾部 SELL
- **证据**: 8 局公开窗 SELL 次数胜负几乎相同；对 PASS / 自对弈探针动作等价；对 Tschinkel seed 0 略差
- **停止**: 不晋级、不开 holdout、不上传。禁止再做加减 SELL / `shed>=90`

### K-CASH-ANIMAL-01 BUY_ANIMAL 次日储备门控（DECIDED_REJECT）

- **class**: PRODUCTION_CANDIDATE; **submission_capable**: no
- **分支**: `exp/win/cash-animal-gate`（不合并）
- **实现错误**: 补丁写在只于 step 1 运行的 `_opening_capital_guard`，且 `reserve` 未定义，外层 except 退回原动作
- **证据**: vs 冻结 King seeds 0–3 双座位 8 局 `margin_sum=0`（动作未分离）。vs PASS / Tschinkel 的 Wilson 不是晋级证据。seeds 0–3 不是未见样本
- **停止**: 不晋级、不开 holdout、不打包上传。`main` 保持干净 King

### CARD-PUBLIC-PACKAGE-HUNT 新 provenance 公开整包狩猎（DECIDED）

- **class**: DIAGNOSTIC; **submission_capable**: no; **distance_to_upload**: BLOCKED
- **Problem IDs**: EVAL-01, POLICY-01
- **分支**: `exp/win/public-package-hunt-2026-09-08`（本卡 DECIDED 后停止）
- **假设**: 本轮新采集（新 `captured_at`）的公开 notebook 中，至少一份可抽取 `agent` 的 seed-0 vs PASS 摘要 ≠ 冻结 King `2861fa46…`、≠ Tschinkel `a26889f3…`、≠ 已上传 yamakawanin multi-route slug
- **采集**: `captured_at=2026-09-08T13:31:50.439373+00:00`；`kaggle.exe kernels list --search kaggriculture`（继承用户代理，无 `NO_PROXY`）。列出 60 slug，本轮拉取 10 个非冻结-14 的新 kernel。kernel-metadata 无 license 字段
- **证据**: King 探针 digest 仍为 `2861fa46…` / reward 149105 / 720 DONE。`salemali7/kaggriculture-2900` 可抽取 `writefile_main`，seed-0 vs PASS digest `e60a9812e61e7ea8bfad5b950d04c49c721ac6c28b995b8ec61644c68f60dc86`，reward 157087，720 DONE。其余 9 份为 `skip_no_agent` 或 `skip_ctypes_or_so`
- **门**: `recommended_next_slug=salemali7/kaggriculture-2900`。本卡不上传、不 Wilson、不在本分支开生产卡
- **对照**: 冻结 King `tests/fixtures/submissions/king/main.py`；Tschinkel `tests/fixtures/submissions/tschinkel/main.py`
- **产物**: `src/agent/experiments/prereg/public_package_hunt.json`；`src/agent/experiments/results/public_package_hunt/{scan,decision}.json`；`replay_catalog/references/public-package-hunt-listing.json`

### WORK-KING-PUBLIC-WINDOW 56079669 API 窗口分层（卫生项，非研究卡）

- **采集**: `captured_at=2026-09-08T13:28:19.776821+00:00`；source=`kaggle.exe competitions episodes 56079669 -v`；当前 API 窗口 183 ids，`listed_ids ⊆ cataloged_ids`。不是该提交的全部历史
- **公开非自对弈**: 182 局，116W / 66L
- **Q1 同钟**: 败局大多是 King 钟 land2 `(6,7,151)`（64/66）
- **Q2 另一盆**: 仅 2/66 显示更早买地或 t=1 `BUILD_PASTURE`（开环相关，非因果）
- **Q3 形态**: 主导开环败局形态是 `tape_or_cash_mismatch`（57），`asset_trajectory` 8，`market_occupancy` 1
- **硬停止**: `named_unique_change=null`。不能用一句话点名与冻结 King 的可执行机制差，本轨不授权 King 单节点生产卡
- **产物**: `replay_catalog/submissions/56079669.json`；`replay_catalog/references/king-public-window-56079669.json`

## 5. 滚动目标与计划模式

没有收益改进的自动续跑授权。seeds 见 `src/agent/experiments/prereg/seed_registry.json`。
公开窗分层是评测工作项，不单独占 DIAGNOSTIC 配额。本 DIAGNOSTIC 已决；下一张若开，必须是新分支上的整包生产卡，不得再开第三张诊断卡。

## 6. 维护规则

当前状态仅在本文维护；实现合同在 BLUEPRINT；验收在 TESTING；上传事实在 SUBMISSIONS。
每个外部观察必须带采集时间与来源。
