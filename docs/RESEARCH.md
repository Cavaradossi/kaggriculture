# Kaggriculture Research Index

> 状态快照：2026-08-14 Asia/Shanghai。本文是当前研究索引，不是机制真理；所有数字必须回到 `replay_catalog/`、`src/agent/experiments/results/` 或提交 artifact 审计。

## 1. 当前状态

| 项目 | 当前事实 | 证据/边界 |
|---|---|---|
| 生产候选 | `staged_cap2=true`，三象限（`max_paid_land=2`），wheat cap 50、melon early cap 15、strawberry cap 34；routing=`hungarian`；其余研究层 OFF | `src/agent/params/strategy.json`；线上包 BUILD_ID `0.1+t068924b.07ad3a03.8b39324d.c1660af2.edf789dc` |
| 最新提交 | `55498624`，Distilled v1；artifact 构建于 commit `3382e86`，其后至 `e09cdc2` 的 `main.py/src` 无差异；当前 publicScore `1069.6`（2026-08-14 查询） | 分数尚未满足长窗口收敛条件，禁止据此晋级或回退 |
| 线上安全 | 今日额度查询为 `numToday=1,numAllowedNow=4`；不得为了“用满额度”提交 | `.venv/bin/kaggle competitions submission-limits kaggriculture --json` |
| 近期线上锚点 | `55475353` 三象限长窗口最高；`55476302` 四象限原样重提低约 35 分（上一快照） | `SUBMISSIONS.md`、对应 catalog；不同对手池不能作精确因果估计 |
| 代码质量 | 首次全量回归为 `436 passed / 8 failed`：7 项是 distilled-v1 后 stale golden，1 项 import 性能抖动；修复 stale oracle 和非确定性墙钟断言后最终 `444 passed`，`BOUNDARY SCAN OK`，smoke720=`127065/3000`、714 个非空动作、双方 DONE | 这是提交前验收遗漏，不得把更新 oracle 或修复 flaky assertion 表述为策略改善 |

## 2. 研究结论登记

| ID | 假设/问题 | 结果 | 决策 | 证据 |
|---|---|---|---|---|
| Q1 | 迟到第四象限能稳定提高胜率 | 4 象限 public 长窗口不支持；土地多但回本窗口不足 | 纯 `LAND_4` 不重开 | `replay_catalog/submissions/55475353.json`, `55476302.json` |
| Q2 | 离线静态参数蒸馏可产生可上线增益 | crop-cap 轴 3/28 过 Gate B，`w50_m15_s34` 过 Gate C，但 `ci_low=0.508` 且选择/复验共用 seeds 0–23 | `55498624` 仅作 challenger，必须等待线上长窗口；补独立 holdout 后才可称稳健 | `gate_c_w50_m15_s34.json`, `crop_mix_p10_search.json` |
| Q3 | 从 replay 图分歧直接蒸馏 IF 规则 | P8/P9 条件轴两套 harness 均 0/11；部分候选胜率高但 min 余额腰斩 | 条件规则轴关闭；不要把相关性当反事实价值 | `conditional_p8p9_winrate*.json` |
| Q4 | 公开 replay 可直接作为对手策略 oracle | replay 能校准状态、供给和动作形状，但不能识别“对手面对我方新动作会怎样” | 只作 forecast/压力输入；胜率必须用闭环对手矩阵验证 | `REPLAY_GOVERNANCE.md`, `MODELING.md §8.4` |
| Q5 | 中段路线/任务调度仍是主要差距 | Top-10 与我方 work/move 比例、扩张田变现和后半程任务时序存在差距；Hungarian 已接入但相关 challenger 未稳定晋级 | 优先做日级滚动调度与市场/扩地耦合，不先做端到端模型 | `MODELING.md §8`, `src/agent/routing.py`, routing A/B results |
| Q6 | Distilled v1 已完成提交前全量回归 | 参数晋级后未同步 3 个测试和 3 个实验工具的 seed0 golden；真实 seed0-vs-PASS `131569→127065` | 记录为验收遗漏和已知单 seed 回退；修复测试真源，不改 agent 行为 | `pytest -q` 2026-08-14 首跑；`tools/smoke720.py` |

## 3. 蒸馏路线复盘

“离线搜索 → 紧凑线上策略”本身没有被证伪。已证伪的是当前实现的三个前提：

1. 用 24 个固定 seed 直接从 27 个 crop-cap 组合挑选，再在同一 seed 集合 Gate C，不能估计选择后的泛化误差；`ci_low=0.508` 应视为边际探索信号，而不是强证据。
2. replay 图分歧是相关性标签，不是 counterfactual advantage。规则可能在榜首状态下出现，却在脆弱 seed 的真实闭环中破坏现金或维护约束。
3. 当前搜索主要是 PASS/冻结池/同策略对照，尚未覆盖足够的真实对手强度和市场供给形态；它优化的是局部 surrogate，不是最终 Bradley–Terry 分布。

因此下一版蒸馏必须先有独立的 train/validation/holdout seed 与对手分层，再从闭环 rollout 生成带 outcome 的状态—决策样本。小模型若没有反事实标签，只会把 replay 的相关性压缩得更快，不会自动获得博弈能力。

## 4. Replay × 对手建模路线

可行的组合方式是“预测对手供给，不预测对手意图”：

- 从公开 replay/提交回放按 day boundary 提取可观测特征：现金、土地、作物/动物占用、市场库存、town shops、近一日净流量区间。
- 标签用未来 1 天的产品供给、土地购买、雇工和价格冲击；模型只输出区间或 archetype 概率，不直接决定动作。
- 在线只在三个可审计决策点消费预测：作物承诺、扩地/crew 融资、卖出节奏；预测不确定或价格触底时回退生产策略。
- 评测必须使用闭环 opponent matrix：旧 champion、reactive champion、市场冲击 bot、self-play 和至少一组 replay-derived archetype。开放环 replay 只能测 forecast calibration，不能算胜率。

这条路线把问题拆成常见算法任务：

| 子问题 | 算法形式 | 线上形态 |
|---|---|---|
| 单日任务分配 | 带 deadline 的二分匹配/最小费用流 | 小窗口滚动求解，超时使用缓存计划 |
| 作物空间布局 | 带 shed 距离和生命周期权重的 assignment/facility location | 仅在种植/扩地事件重算 |
| 现金、土地、动物承诺 | 资源约束项目调度 + 小型 DP/beam | 日初选择 archetype，不逐回合搜索 |
| 销售与库存 | 分段价格曲线上的有限库存 DP / marginal-revenue policy | O(产品数) 的卖出上限与清算护栏 |
| 对手未来供给 | 区间滤波/小型树模型/校准分类器 | 只给市场与承诺层风险信号 |
| 稳健选择 | 配对 cluster 胜率 + bootstrap/Wilson + CVaR 下界 | champion/challenger，失败即回退 |

## 5. 下一轮验收协议

任何新实验在编码前登记：候选、唯一变化、train/validation/holdout seeds、对手层、样本上限、晋级/淘汰边界、超时和库存安全门。先在 train 筛选，再在 validation 复核，最后一次性读取 holdout；不得根据中间分数换 seed 或改指标。

`STRICTLY_BETTER` 需要同时满足：cluster 胜率下界越过预注册阈值、validation/holdout 不回退、mean 与风险下界不回退、0 crash/非法动作、p99 在预算内。公开 LB 只作长窗口外部证据，不能替代 holdout。

## 6. 维护规则

- 新实验只更新本文对应条目和证据链接；不再向 `BLUEPRINT §16` 追加施工日记。
- `MODELING.md` 只在机制模型、假设边界或长期排序改变时更新。
- `SUBMISSIONS.md` 每次实际提交一行；动态分数必须带查询时间和“未收敛/已收敛”状态。
- 远程机器必须从 commit SHA 构建并回传结果 JSON；实验完成后合并一个逻辑 Git commit，禁止碎片化 docs-only 记录。

## 7. Git 状态与收敛策略

- 当前集成分支为 `codex/strategy-cluster-research`；`master` 停在旧的 closed-experiment 状态，当前不能作为生产真源。
- 2026-08-13 之后该分支有 31 个提交，其中多次把同一 P11 实验拆成指令、修订、结果和复述。历史已被远程机器消费，不做 rebase/squash；从本治理提交起执行“一个实验一个里程碑”。
- 现有 `codex/crop-mix-mid`、`codex/live-recovery-terminal-logistics` 与本地 backup/worktree 保留作历史 fixture，不继续承载新工作。新实验从集成分支短分叉，结束时只合并一个审计完的逻辑提交。
- GitHub 私有仓只用于同步代码与可再生证据，不提交 `replay/`、`.venv/`、worktree、`dist/` 或密钥。当前 Codex 进程的 SSH `origin` 无法读取本机 key；HTTPS remote 可 fetch，推送时优先使用已验证凭据，不修改用户 SSH 配置。
