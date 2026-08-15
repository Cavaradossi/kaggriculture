# Kaggriculture Research Index

> 状态快照：以最近一次 CLI 查询为准（Asia/Shanghai）。本文是当前研究索引，不是机制真理；所有数字必须回到 `replay_catalog/`、`src/agent/experiments/results/` 或提交 artifact 审计。

## 1. 当前状态

| 项目 | 当前事实 | 证据/边界 |
|---|---|---|
| 生产候选 | `staged_cap2=true`，三象限（`max_paid_land=2`），wheat cap 50、melon early cap 15、strawberry cap 34；routing=`hungarian`；opening book 保持开启；`terminal_sweep=true` 已上传为 `55519807`；其余研究层 OFF | `src/agent/params/strategy.json`；`terminal-sweep-001` 已过 train / validation / frozen-champion secondary / holdout 并完成上传后复核 |
| 最新提交 | `55519807`，`TERMINAL-SWEEP-001` day-29 dynamic crew challenger；上传时间 `2026-08-15T04:11:38.900000Z`，CLI 状态 `SubmissionStatus.COMPLETE`，2026-08-15T06:38Z CLI public score `911.8` | `replay_catalog/submissions/55519807.json` 当前 API 窗口 37 episodes（36 public + 1 validation/self-play），catalog audit 通过；上传包 gzip SHA 当前本地 `dist/` 未保留，已在 `docs/SUBMISSIONS.md` 显式标缺 |
| 线上安全 | latest-2 为 `{55519807,55514254}`，至少保留一个冻结 champion restore；`55519807` 已过 earliest review window，public `20W/16L`、mean margin `+2510.5`，无 catalog/status 问题，市场审计 final sellable units `0`、pre-market shortfall `0` | 该窗口不足以宣称 terminal_sweep 线上稳定优于冻结 champion：`55514254` 同为 36 public 时 `21W/15L`、mean margin `+5841.8`。结论是“可行动复核完成”，不是“线上新 champion 已证明” |
| 提交额度 / 最新列表 | `numTotal=20`，`numAllowedNow=4`；当前提交列表顶部为 `{55519807, 55514254}` | `kaggle competitions submission-limits kaggriculture --json`；`kaggle competitions submissions kaggriculture` |
| 近期线上锚点 | 冻结 champion lineage：`55475353` public `20W/16L`、mean margin `+4467.2`；重提 `55514254` public `21W/15L`、mean margin `+5841.8`；challenger `55498624` public `23W/19L`、mean margin `+4359.5` | `55514254` 只证明安全槽恢复稳定，不证明相对 `55475353` 有新策略优势或劣势；同策略不同 submission ID 的 public score 变化不得作为策略消融证据 |
| 榜首差距 | 当前榜首约 `3245.0`，我方 champion `931.4` | 约 3.5 倍 BT 分差说明仅靠 cap/清算微调不足以夺冠；研究目标必须回到强对手胜率与生产吞吐，而非单局余额 |
| 代码质量 | `terminal_sweep` 晋级后 release 复核通过：默认回归 `466 passed, 65 deselected`；release 标记 `38 passed, 493 deselected`；`BOUNDARY SCAN OK`；smoke720=`128672/3000`、719 个非空动作、双方 DONE；self-play seed0 DONE/DONE；PACKAGE OK、入口 `agent/2` | 本轮验证时间：2026-08-15 Asia/Shanghai；BUILD_ID 在提交前为 dirty，需在 Git 里程碑后重跑 `print_build_id.py` / `package.py` |
| 离线黑箱 lane | `bb-imported-crop-lanes-001` 已完成；三条导入的 crop architecture 在 paired train gate 上全部败给冻结 champion `55475353`，Wilson95 下界均为 `0.000`，且无 crash | `src/agent/experiments/results/bb_imported_crop_lanes.json`；`replay_catalog/references/bb-tokenized-single-farmer-001-train-vs-champion.json`、`bb-multiworker-crop-grid-001-train-vs-champion.json`、`bb-landrush-crop-factory-001-train-vs-champion.json` |
| 当前候选 | 无可上传策略候选。P1/P2 基座已建立；`supply-aware-macro-001` 和 richer-state `pressure-exec-macro-001` 均因 train matrix 相对 production control 全 0 delta 被拒绝。`option-consumer-001` 作为 P2/P3 coupled macro consumer 因 min delta `-14355.0` 拒绝；`herd-feed-oracle-001` 作为 joint feed/herd/crop guard 为 `8W/0D/2L`、mean delta `+5659.8`，但 min delta `-12838.0` 且 Wilson lower `0.490`，也按 train gate 拒绝；`option-consumer-v2-001` 作为 repair lane 因 train gate 全 0 delta（实为 no-op，joint-risk 守卫几乎总失败）归档 cooldown，生产行为未改 | `src/agent/experiments/results/supply_aware_macro.json`；`src/agent/experiments/results/top_tier_pressure_coverage.json`；`src/agent/experiments/results/pressure_exec_macro.json`；`src/agent/experiments/results/option_consumer.json`；`src/agent/experiments/results/herd_feed_oracle.json`；`src/agent/experiments/results/option_consumer_v2_train_gate.json` |

## 1.1 滚动研究优先级协议

本节约束后续多轮目标模式，不是单轮 prompt。每轮重启后先复核本节，再从当前证据中选择一个最小可证伪实验；不得把上一轮候选、单局 replay 归因或刚提交的 public score 当作下一轮默认方向。

| 优先级 | 研究族 | 当前问题 | 下一步形态 | 防锚定规则 |
|---|---|---|---|---|
| P0 | 线上收敛与安全槽 | 已上传或待上传 challenger 是否真的改善 field 胜率 | 只做 replay/score 长窗口复核、SUBMISSIONS/RESEARCH 对齐、latest-2 保护 | 提交后等待多小时；未收敛前禁止新提交，初始分数不改研究排序 |
| P1 | 共享市场博弈 / 对手供给压力 | top-tier 是否通过公开成熟作物、单位可达性和价格窗口抢跑倾销；`supply-aware-macro-001` 和 `pressure-exec-macro-001` 都证明“有规则/状态”不等于“闭环触发差异” | 暂停继续写浅 pressure consumer。下一步若继续 P1，先让 scripted matrix 产出 per-turn trigger telemetry，证明 pressure state 在闭环中出现且 candidate动作不同；否则切到 P2 day-level option/plan compiler | 单场 `93197144` 只提供切面；必须用多 replay校准和闭环 opponent matrix复核；禁止调阈值重跑 MELON pressure 候选 |
| P2 | 离线 OR plan compiler + 在线小模型/查表 | 生产吞吐、土地/crew/动物/cohort/现金承诺是否能被更优 macro plan 统一；`option-consumer-001` 和 `herd-feed-oracle-001` 都有正 mean delta 但 lower-tail train 回退，说明浅层 invariant consumer 不足以替代真正 oracle | 停止继续写 planner_day 浅 consumer。下一步若继续 P2，应先做离线 daily resource oracle/DP 的机制等价测试和 oracle-vs-control closed-loop 证明；否则切到新的调度/空间架构 lane。不得调 herd/feed/crop 阈值重跑 | `1f74e63` 失败的是机制不等价实现，不是否定 OR 路线；新实现必须先过微型确定性机制测试；两个 P2/P3 shallow consumer/oracle train 失败后进入 cooldown |
| P3 | 日级资源约束 macro DP / beam | day5-24 的生产吞吐和资本周转是否仍是主缺口 | 日初选择土地、crew、herd、crop cohort、cash reserve 的小型 macro option；不逐回合深搜 | 两个候选连续未过 train 或 validation 即冷却，回到 P1/P2 重新取证 |
| P4 | 局部执行修补 | 只有当 P1-P3 指向明确局部瓶颈时才改 SELL、终局、单个 crop cap 或 animal mix | 小开关、唯一变化、严格 paired gate | 禁止为了“用满每日额度”提交局部旋钮；失败方向进入 cooldown，不跨轮反复重开 |

每轮完成后必须更新本表或对应 Q 条目：`promoted` 记录唯一变化和证据；`rejected` 记录反证和 cooldown；`inconclusive` 记录缺口和下一步需要的新证据。第三、第四轮应从本表的状态重算，而不是继承第二轮的候选名称。

## 2. 研究结论登记

| ID | 假设/问题 | 结果 | 决策 | 证据 |
|---|---|---|---|---|
| Q1 | 迟到第四象限能稳定提高胜率 | 4 象限 public 长窗口不支持；土地多但回本窗口不足 | 纯 `LAND_4` 不重开 | `replay_catalog/submissions/55475353.json`, `55476302.json` |
| Q2 | 离线静态参数蒸馏可产生可上线增益 | crop-cap 轴 3/28 过 Gate B，`w50_m15_s34` 过 Gate C，但 `ci_low=0.508` 且选择/复验共用 seeds 0–23；线上由 1069.6 回落至 916.4 | v1 不替换 `55475353`；补独立 holdout 与对手分层后才可称稳健 | `gate_c_w50_m15_s34.json`, `crop_mix_p10_search.json`, `SUBMISSIONS.md` |
| Q7 | 连胜最后一局附近的动态分数近似该提交峰值 | 用户从多轮提交观察到该形状，`55498624` 当前轨迹与之相容 | 作为停止观察的经验特征；需用 episode 时间序列回测，不当作评分机制事实 | Kaggle submission 动态轨迹，待新增序列审计 |
| Q3 | 从 replay 图分歧直接蒸馏 IF 规则 | P8/P9 条件轴两套 harness 均 0/11；部分候选胜率高但 min 余额腰斩 | 条件规则轴关闭；不要把相关性当反事实价值 | `conditional_p8p9_winrate*.json` |
| Q4 | 公开 replay 可直接作为对手策略 oracle | replay 能校准状态、供给和动作形状，但不能识别“对手面对我方新动作会怎样” | 只作 forecast/压力输入；胜率必须用闭环对手矩阵验证 | `REPLAY_GOVERNANCE.md`, `MODELING.md §8.4` |
| Q5 | 中段路线/任务调度仍是主要差距 | Top-10 与我方 work/move 比例、扩张田变现和后半程任务时序存在差距；Hungarian 已接入但相关 challenger 未稳定晋级 | 优先做日级滚动调度与市场/扩地耦合，不先做端到端模型 | `MODELING.md §8`, `src/agent/routing.py`, routing A/B results |
| Q6 | Distilled v1 已完成提交前全量回归 | 参数晋级后未同步 3 个测试和 3 个实验工具的 seed0 golden；真实 seed0-vs-PASS `131569→127065` | 记录为验收遗漏和已知单 seed 回退；修复测试真源，不改 agent 行为 | `pytest -q` 2026-08-14 首跑；`tools/smoke720.py` |
| Q8 | `55498624` 的主要损失来自未清算库存或 SELL 挂单失败 | 43 episodes 中 1 场 self-play；42 场真实匹配为 `23W/19L`，我方/对手 mean=`87455.9/83096.4`；最终可售库存均值接近 0，预市场库存短缺为 0；胜/负局平均成交下界约 `891/870` | 否决“增加 SELL 次数/更早无条件清仓”作为直接候选；主要分离变量是共享市场报价，尤其草莓与羊毛 | `replay_catalog/submissions/55498624.json`, `55498624-market-audit.json` |
| Q9 | Windows core-planner v2 已实现机制等价的日级 MCF/资源约束 beam | scheduler train 对层 OFF 为 `0/8`、资本 beam 未过 tuning；代码审计还发现 precedence 未执行、跨日临时 hand/动物 cohort 状态转移不等价 | `1f74e63` 只作失败档案，不合并 hooks/规划器、不追加 seed；下一算法实现先过微型确定性机制测试 | 远端 `codex/windows-core-planner-v2@1f74e63` |
| Q10 | Windows scaling campaign 的大算力本身能稳定产生增益 | 资本 oracle validation 与 HEAD 同为 `23/1`，但 mean 仅 `+58`、CVaR10 更差约 `3000`；scheduler/market 更早淘汰 | 无 survivor；蒸馏思想未被否决，但教师没有独立价值时禁止继续蒸馏 | 远端 `codex/windows-scaling-campaign@77f747a` |
| Q11 | E7/E8 animal-mix、sell-hold 与 STRAWBERRY/WOOL 报价规则能独立改善 champion | 相对 `6ad08fe` 无独立增益；未读 holdout、未改生产、未上传 | 市场响应线停止，不拉取或合并实现；下一假设回到生产端 | 远端 `codex/windows-market-response-v1@60fbba9` 报告 |
| Q12 | 终局占用格可代表全局土地利用率、作物结构和单格产值 | 终局快照会遗漏已收获的一次性作物；`55498624` 42 场真实局实际共有 5,990 次 PLANT：WHEAT 3,887、STRAWBERRY 1,441、MELON 630、CARROT 32。Top-live 中 researchstudio/Suda/カワシギ平均 PLANT 约 `180/199/193`，平均峰值作物约 `63/62/65`，并非“近纯动物” | 废弃“57% 利用率”“100% 草莓”“纯 COW 引擎”和终局余额/终局格数比；改用时间积分占用、分品 PLANT/HARVEST、真实流量和配对胜率 | submission/top-live catalog 与 raw replay actions；Top-live 是小型选择样本，只作差距线索 |
| Q13 | `day_indexed_ledger["route"]` 可作为真实路线估计 | `ledger/timeline.py` 当前返回 `route_bounds(0, 1)` 占位值；热路径未消费 | 禁止实验读取该字段；若启用必须先接入真实 task/hand 参数并测试 | `src/agent/ledger/timeline.py` |
| Q14 | `staged_cap2.feed_pickup_batch` 是可独立改善的执行旋钮 | batch=1/3 在 corrected `stage2_verify` file-mode reset 语义下复跑仍因 mean/min 回退被拒；batch=4 在 PASS seeds 24–31 mean/min 也从 `125877/111187` 回退到 `125513/93687` | 无 survivor；生产保持 batch=2，不读 holdout、不上传 | `feed-pickup-batch-reset-recheck.json`, `feed-pickup-batch-vs-production-partial.json`, `feed-pickup-batch4-pass-screen.json` |
| Q15 | 已验证的 49-turn fertilizer-bootstrap opening book 能否提高稳定配对胜率 | `opening_book=false` vs current-production control 在 train seeds 0–7 为 7/8 clusters、Wilson95% `[0.529,0.978]`、0 crash；候选 mean/min=`82924.3/28345.0`，控制 mean/min=`78891.4/29667.0`，min 回退 `1322.0`；PASS safety 矩阵 0 crash、全部正收益 | 按预注册 lower-tail 门禁拒绝；不读 validation/holdout，不改生产默认，不上传。保留 opening book=true；seed 4 的归因只作为线索，不能单独调参 | `src/agent/experiments/prereg/opening_book.json`, `replay_catalog/references/opening-book-001.json`, `replay_catalog/references/opening-book-001-seed4-attribution.json` |
| Q16 | 只保留 opening book 前 24 turns、让动态 planner 接管，能否修复 Q15 的 lower-tail 回退 | train seeds 0–7 为 0/8 clusters、Wilson95% `[0.000,0.324]`、0 crash；候选 mean/min=`98.4/92.0`，控制 mean/min=`128892.0/100450.0` | 直接拒绝；24-turn cutoff 把 agent 留在动态 planner 无法恢复的中间状态。validation/holdout 不读，生产保持 `max_step=49`；不继续搜索 prefix 截止点 | `src/agent/experiments/prereg/opening_book_prefix.json`, `replay_catalog/references/opening-book-prefix-001.json` |
| Q17 | 同回合共享 WHEAT pickup budget 能否在不伤胜率的前提下修复 SCH-005 过领 | 实验层 `shared_pickup_budget=true` 使 SCH-005 确定性用例通过，但 train seeds 0–7 仅 1/8 clusters、Wilson95% `[0.022,0.471]`，candidate/control mean=`76351.1/77832.9`、min=`30822/30375`，0 crash | 直接拒绝；validation/holdout 不读，生产默认保持 `shared_pickup_budget=false`。资源修复改变节奏，不能脱离闭环门禁晋级 | `src/agent/experiments/prereg/sch005_pickup_budget.json`, `replay_catalog/references/sch005-pickup-budget-001.json` |
| Q18 | 导入的 blackbox crop lane 家族能否在冻结 champion 之外找到 survivor | 三个行为上不同的候选都在 train gate 败北；该 lane 家族无 survivor，继续只会重复同一失败面 | 停止 imported crop lanes；若继续搜索，必须换真正不同的 architecture family，而不是 crop-grid 变体 | `src/agent/experiments/results/bb_imported_crop_lanes.json`；对应 replay_catalog 参考文件 |
| Q19 | 重提冻结 champion `55514254` 是否稳定并证明新优势 | catalog 状态 COMPLETE；36 public 为 `21W/15L`、mean margin `+5841.8`，市场审计显示 pre-market shortfall `0`、final sellable units `0` | 作为安全槽恢复成功；不视为相对 `55475353` 的策略改进证据，不触发新上传 | `replay_catalog/submissions/55514254.json`, `replay_catalog/references/55514254-market-audit.json` |
| Q20 | 单独启用 staged cohort-control 承诺风险门能否改善稳定配对胜率 | train seeds 0–7 对当前 production 为 2/8 clusters、Wilson95 `[0.071,0.591]`，mean/min=`75410.6/39380.0`，0 crash | 未过 train；validation/holdout 不读，生产保持 `cohort_control=false`。该草莓承诺门单独不足以修复 lower-tail | `src/agent/experiments/prereg/cohort_control_standalone.json`, `src/agent/experiments/results/cohort_control_standalone.json`, `replay_catalog/references/cohort-control-standalone-001-train.json` |
| Q21 | state-dependent maintenance fallback 能否在过载时冻结浅品新承诺并改善 lower-tail | train seeds 0–7 对当前 production 为 1/8 clusters、Wilson95 `[0.022,0.471]`，mean/min=`66820.3/28421.0`，0 crash | 直接拒绝；这条更强的 fallback 也无法修复 lower-tail。validation/holdout 不读，生产保持 `maintenance_fallback=false`，并切换到全新架构 lane | `src/agent/experiments/prereg/maintenance_fallback.json`, `src/agent/experiments/results/maintenance_fallback.json`, `replay_catalog/references/maintenance-fallback-001-train.json` |
| Q22 | phase-aware sell cadence / liquidation pacing 能否在不改其他生产默认的前提下改善 lower-tail | train seeds 0–7 对当前 production 为 1/8 clusters、Wilson95 `[0.022,0.471]`，mean/min=`75495.4/39435.0`，0 crash | 直接拒绝；只调 SELL slot / per-turn cap 的 phase lane 也无法修复 lower-tail。validation/holdout 不读，生产保持 `phase_policy=false` | `src/agent/experiments/prereg/phase_policy.json`, `src/agent/experiments/results/phase_policy.json`, `replay_catalog/references/phase-policy-001-train.json` |
| Q23 | phase-aware expanded-board macro crop mix 能否把 MELON 过剩转向 STRAWBERRY/CARROT/TOMATO | train seeds 0–7 对当前 production 为 4/8 clusters、Wilson95 `[0.215,0.785]`，mean/min=`81180.2/37763.0`，0 crash | 未过 train；validation/holdout 不读，生产保持 `macro_mix=false`。该方向比 sell-cadence 更接近但仍无严格证据 | `src/agent/experiments/prereg/macro_mix.json`, `src/agent/experiments/results/macro_mix.json`, `replay_catalog/references/macro-mix-001-train.json` |
| Q24 | 放松 macro_mix 的 MELON 收敛能否修复 Q23 lower-tail | train seeds 0–7 复现 Q23：4/8 clusters、Wilson95 `[0.215,0.785]`，mean/min=`81180.2/37763.0`，0 crash | 未过 train；validation/holdout 不读。两个 macro_mix 局部候选均未过门禁，下一步必须换新架构 family | `src/agent/experiments/prereg/macro_mix_relaxed.json`, `src/agent/experiments/results/macro_mix_relaxed.json`, `replay_catalog/references/macro-mix-relaxed-001-train.json` |
| Q25 | deadline-aware scheduler 能否通过优先维护已拥有资产改善 lower-tail | train seeds 0–7 对当前 production 为 1/8 clusters、Wilson95 `[0.022,0.471]`，mean/min=`79458.1/41490.0`，0 crash | 直接拒绝；validation/holdout 不读，生产保持 `deadline_sched=false`。该调度规则过度延后扩张，不能晋级 | `src/agent/experiments/prereg/deadline_sched.json`, `src/agent/experiments/results/deadline_sched.json`, `replay_catalog/references/deadline-sched-001-train.json` |
| Q26 | value-aware SELL slot ordering 能否改善市场清算 lower-tail | train seeds 0–7 过门禁：7/8 clusters、Wilson95 `[0.529,0.978]`、candidate/control mean=`75988.1/75811.8`；validation seeds 8–15 失败：4/8 clusters、Wilson95 `[0.215,0.785]`、candidate/control mean=`84011.8/84120.4`，0 crash | validation 未过，holdout 不读，生产保持 `market_priority=false`。简单按即时可兑现现金重排 SELL 槽是 train 信号但不能证明稳定泛化 | `src/agent/experiments/prereg/market_priority.json`, `src/agent/experiments/results/market_priority.json`, `replay_catalog/references/market-priority-001-train.json`, `replay_catalog/references/market-priority-001-validation.json` |
| Q27 | day-29 动态终局雇工能否在不改中段策略的前提下改善清仓下界 | train、validation、frozen-champion secondary、holdout 四个 gate 均为 `8/8` clusters、Wilson95 lower `0.676`、0 crash；holdout mean/min=`86548.7/46581.0`；release gate 与 package audit 通过 | 可以作为 challenger 上传：latest-2 当前含冻结 champion lineage `55514254`，额度 `numAllowedNow=5`；上传后至少等待多小时和足够真实对局再判断 | `src/agent/experiments/prereg/terminal_sweep.json`, `src/agent/experiments/results/terminal_sweep.json`, `replay_catalog/references/terminal-sweep-001-train.json`, `replay_catalog/references/terminal-sweep-001-validation.json`, `replay_catalog/references/terminal-sweep-001-train-vs-champion.json`, `replay_catalog/references/terminal-sweep-001-holdout.json` |
| Q28 | 与 top-tier 实盘 `93197144` 的差距来自哪里 | 代表性对局 `Hoo Woo` vs `Vaibhav Gupta` 终局 `19605/65607`。静态上看关键分叉在 day10 现金窗口；博弈上更重要的是对手可能基于公开成熟 MELON、单位可达性和共享价格窗口抢跑倾销，把 MELON 价格从约 `272` 压到我方 day11 出货时的 `192/169` | 该 replay 只证明“共享市场供给压力”是高价值切面，不证明固定 MELON 抢卖规则。下一步应优先做 opponent supply pressure 的多 replay 校准和闭环消费门禁；局部 shed/MELON 物流只能作为被 P1 触发的执行子问题 | `replay_catalog/references/93197144-top-tier-gap-summary.json`；raw 临时文件 `93197144.json`, `93197144-0.json` 本地保留、分析完再删 |
| Q29 | 能否不改目标模式 prompt 而让后续 agent 优先考虑对手建模、离线 OR + 在线小模型、以及中期供给/物流博弈 | 可以；当前文档基座已把优先级固定为滚动研究族，而不是下一轮单点候选：P1 共享市场博弈/对手供给压力，P2 离线 OR plan compiler + 在线小模型/查表，P3 日级资源约束 macro DP/beam，P4 局部执行修补 | 不改目标模式 prompt；以后每轮从 §1.1 重算优先级。第二轮的结果只能更新某个研究族的状态，不能自动成为第三、第四轮的默认方向 | `docs/RESEARCH.md §1.1`；`docs/MODELING.md §8.4, §D.1`；`docs/BLUEPRINT.md §3, §8` |
| Q30 | 上传 `55519807` 后是否可以开启下一轮研究 | 可以行动但不作为 terminal_sweep 线上稳定优势证明：已过 2 小时，当前窗口 36 public + 1 validation/self-play，catalog audit 通过；public `20W/16L`、mean margin `+2510.5`，清算审计 final sellable units `0`、pre-market shortfall `0` | P0 等待解除，latest-2 保护成立；下一轮必须从 §1.1 重算，优先 P1/P2，不锚定 terminal_sweep 或短期 score | `replay_catalog/submissions/55519807.json`；`replay_catalog/references/55519807-market-audit.json`；`docs/SUBMISSIONS.md` |
| Q31 | 可见对手近端供给 front-run SELL 能否改善稳定配对胜率 | train seeds 0–7 对当前 production 为 `3W/2D/3L` clusters、Wilson95 `[0.215,0.785]`，mean/min=`76589.7/39455.0`，0 crash | 未过 train；validation/holdout 不读，生产保持 `opponent_supply_pressure=false`。简单基于可见成熟供给提高同品 SELL 优先级/上限不足以形成稳定闭环优势 | `src/agent/experiments/prereg/opponent_supply_pressure.json`；`src/agent/experiments/results/opponent_supply_pressure.json`；`replay_catalog/references/opponent-supply-pressure-001-train.json` |
| Q32 | 晚季动物 capex payback cutoff 能否改善稳定配对胜率 | train seeds 0–7 为 `7W/1D/0L`、Wilson95 `[0.598,0.993]`、mean/min=`79876.3/39455.0`、0 crash；validation seeds 8–15 为 `3W/5D/0L`、Wilson95 `[0.356,0.898]`、mean/min=`86492.9/72568.0`、0 crash | validation 未过，holdout 不读，生产保持 `capital_payback=false`。该 P3 宏承诺方向有 train 信号但未证明稳定泛化；若重开必须换更明确的资本回本模型或扩大 opponent matrix，不能只调 cutoff day | `src/agent/experiments/prereg/capital_payback.json`；`src/agent/experiments/results/capital_payback.json`；`replay_catalog/references/capital-payback-001-train.json`、`capital-payback-001-validation.json` |
| Q33 | 按动物种类、剩余可兑现产出周期和当前报价裁剪新增动物目标，能否改善稳定配对胜率 | 使用未在 Q31/Q32 调参的新 split，train seeds 24–31 为 `5W/3D/0L`、Wilson95 `[0.467,0.955]`、mean/min=`84442.4/46441.0`、0 crash | 未过 train；validation/holdout 不读，生产保持 `animal_roi_guard=false`。机制化回本模型比固定 cutoff 更稳但证据仍不足；下一轮不应继续只做动物 capex guard，应转向 P2 的显式 day-level option/plan compiler 或扩大 opponent matrix 后再研究资本模型 | `src/agent/experiments/prereg/animal_roi_guard.json`；`src/agent/experiments/results/animal_roi_guard.json`；`replay_catalog/references/animal-roi-guard-001-train.json` |
| Q34 | existing staged planner 的第三块付费土地 option 能否在严格前置条件下改善稳定配对胜率 | 使用新 split，train seeds 48–55 对当前 production 为 `0W/3D/5L`、Wilson95 `[0.045,0.533]`、mean/min=`83265.6/57766.0`、0 crash | 未过 train；validation/holdout 不读，生产保持 `staged_cap2.max_paid_land=2`。这反证“只打开已实现第三地 option”不足以形成 P2/P3 级别增益；下一轮若继续 P2，应实现真正的离线 day-level option/plan compiler 或扩大 opponent matrix，而不是单独放开土地上限 | `src/agent/experiments/prereg/third_land_option.json`；`src/agent/experiments/results/third_land_option.json`；`replay_catalog/references/third-land-option-001-train.json` |
| Q35 | 当前共享市场价格能否作为浅作物新承诺风险信号，冻结低价 MELON/STRAWBERRY 新种植以改善稳定配对胜率 | 新增默认 OFF 的 `market_commitment_guard`，train seeds 72–79 对当前 production 为 `0W/8D/0L`、Wilson95 `[0.215,0.785]`、mean/min=`82332.7/42497.0`、0 crash | 未过 train；validation/holdout 不读，生产保持 `market_commitment_guard=false`。当前价格冻结规则在镜像 production 矩阵中没有形成可行动优势；下一轮 P1 不应只做同类当前价格阈值，应优先做多 replay 供给 forecast 校准或引入非镜像 opponent matrix | `src/agent/experiments/prereg/market_commitment_guard.json`；`src/agent/experiments/results/market_commitment_guard.json`；`replay_catalog/references/market-commitment-guard-001-train.json` |
| Q36 | 日级维护 backlog 驱动的 crew target 能否改善稳定配对胜率 | 新增默认 OFF 的 `backlog_crew`，train seeds 120–127 对当前 production 为 `2W/0D/6L`、Wilson95 `[0.071,0.591]`、mean/min=`78831.9/47865.0`、0 crash | 未过 train；validation/holdout 不读，生产保持 `backlog_crew=false`。简单“看到 backlog 就多雇人”多数 seed 回退，说明 crew 需要和现金、任务价值、市场/扩地承诺联合规划；下一步应停止单旋钮 crew 修补，转向真正 P2/P3 plan compiler 或扩大 opponent matrix 后再筛 | `src/agent/experiments/prereg/backlog_crew.json`；`src/agent/experiments/results/backlog_crew.json`；`replay_catalog/references/backlog-crew-001-train.json` |
| Q37 | 能否先建立 top-tier replay diagnostic suite，为 P1 供给压力 forecast 和 P2 scripted opponent matrix 提供数据基座 | `tools/top_tier_diagnostics.py` 已从 tracked `top-live.json` + 本地 raw replay 生成 `top-tier-diagnostics-001.json`：10 个 top-tier seat、day0-15 共 3840 条 turn-level labels，含未来 6/12/24 回合 self/opponent SELL volume、cash delta、land delta、当前市场状态、作物/动物计数和成熟作物可达性 | 基座完成；不授权任何策略上传或生产参数变化。下一步应做 scripted opponent matrix：melon front-run、fertilizer/wheat dump、early land2 capital、top-tier 10 cow / 4 sheep profile bot，然后再预注册组合型 `SUPPLY-AWARE-MACRO-001` | `src/agent/experiments/prereg/top_tier_diagnostics.json`；`src/agent/experiments/results/top_tier_diagnostics.json`；`replay_catalog/references/top-tier-diagnostics-001.json` |
| Q38 | 能否建立 scripted opponent matrix，让候选先面对非镜像 replay-derived archetype 压力 | 新增 offline-only `tools/scripted_opponents.py` 与 `tools/scripted_opponent_matrix.py`。4 个 deterministic production-derived archetype：`melon_front_run`、`fertilizer_wheat_dump`、`early_land2_capital`、`top_tier_cow_sheep_profile`。seeds `0,1` 双座位 smoke 共 16 局，candidate 总体 `6W/0D/2L` clusters、0 crash；其中 `melon_front_run` 对当前 production 为 `2W/0D/0L`（opponent 胜），显示该压力形态可用于后续 SUPPLY-AWARE-MACRO 门禁 | P2 基座完成；不授权策略上传或生产参数变化。下一步才允许预注册 `SUPPLY-AWARE-MACRO-001`，其 train/validation/holdout 必须显式包含该矩阵或其扩展版 | `src/agent/experiments/prereg/scripted_opponent_matrix.json`；`src/agent/experiments/results/scripted_opponent_matrix.json` |
| Q39 | `SUPPLY-AWARE-MACRO-001` 能否在 day9-11 可见对手 MELON 供给压力下，通过冻结新 MELON 承诺并 front-run 自己 MELON 销售改善稳定配对表现 | 新增默认 OFF 的 `supply_aware_macro` 层和矩阵 runner override/control 对比。预注册 train seeds `2..5` × 4 scripted opponents × 双座位，candidate 裸矩阵为 `12W/0D/4L` clusters、0 crash；但相对 production control 的 margin-delta gate 为 `0W/16D/0L`、Wilson95 `[0.280,0.720]`、mean/min delta `0.0/0.0` | `REJECTED_TRAIN_GATE`；validation `6..9` 未读，holdout `10..13` 保持封印，生产保持 `supply_aware_macro=false`，不打包、不上传。失败原因是当前触发/执行链没有在闭环 train 中产生行为差异；下一步若继续 P1，应先用 diagnostic labels 查真实触发覆盖，或把 matrix opponent 暴露的 pressure feature 接入可观测 shed/harvest state，而不是调阈值重跑同一候选 | `src/agent/experiments/prereg/supply_aware_macro.json`；`src/agent/experiments/specs/supply_aware_macro.json`；`src/agent/experiments/results/supply_aware_macro.json`；`src/agent/experiments/results/supply_aware_macro_train.json` |
| Q40 | day9-11 top-tier MELON visible-pressure 是否同时具备未来卖出标签和我方可执行覆盖 | 新增 offline-only `tools/top_tier_pressure_coverage.py`，从 `top-tier-diagnostics-001` 加本地 raw replay private shed 派生 coverage：720 scoped rows；visible-pressure rows 181；future-sell label-positive rows 315；visible true-positive 165；false-visible 16；missed label-positive 150；precision `0.912`、recall `0.524`；visible rows day9/day10/day11 为 `111/70/0`，且 actionable-over-visible 为 `1.0` | P1 基座完成；不授权生产变化、打包或上传。结论是 visible MELON reachability 是高精度但低召回信号，且 self executable coverage 不是缺口。下一候选必须把 self shed/reachable、opponent reachable、price、day/hour 放进状态，并确保 scripted matrix 暴露 pressure state；禁止只调 `supply_aware_macro` 阈值 | `src/agent/experiments/prereg/top_tier_pressure_coverage.json`；`src/agent/experiments/results/top_tier_pressure_coverage.json`；`replay_catalog/references/top-tier-pressure-coverage-001.json` |
| Q41 | richer-state `pressure-exec-macro-001` 能否通过 MELON harvest-bias + shed SELL front-run 改善 scripted pressure matrix | 新增默认 OFF 的 `pressure_exec_macro` 层，触发状态包含 opponent reachable MELON、self shed/reachable MELON、价格、day/hour；触发后冻结新 MELON、给 MELON harvest task 负 bias，并前置 MELON SELL。矩阵新增 `melon_pressure_probe`。train seeds `14..17` × 5 opponents × 双座位，candidate 裸矩阵为 `15W/0D/5L`、Wilson95 lower `0.531`、0 crash；但相对 production control 为 `0W/20D/0L`、Wilson95 `[0.299,0.701]`、mean/min delta `0.0/0.0` | `REJECTED_TRAIN_GATE`；validation `18..21` 未读，holdout `22..25` 保持封印，生产保持 `pressure_exec_macro=false`。第二个 MELON pressure consumer 仍无闭环行为差异；下一步不要调阈值，应先加 per-turn trigger telemetry 或切换 P2 plan compiler | `src/agent/experiments/prereg/pressure_exec_macro.json`；`src/agent/experiments/specs/pressure_exec_macro.json`；`src/agent/experiments/results/pressure_exec_macro.json`；`src/agent/experiments/results/pressure_exec_macro_train.json` |
| Q42 | P2 day-level option / plan compiler 能否在接入线上策略前，用显式状态转移生成可审计且满足引擎约束的宏 option 标签 | 新增 offline-only `tools/day_option_compiler.py`，固定输出 `maintain/expand_land/production_push/liquidate` 四类 option；8 个预注册 synthetic boundary scenarios 覆盖 exact cash、土地上限、day window、shed capacity、终局可达成熟作物。所有可行 option 的 transition 均保持 `cash>=0`、`0<=paid_land<=3`、`shed_used<=100`，结果 `FOUNDATION_PASS` | 基座实验通过；不授权线上 hook、策略参数、胜率结论、打包或上传。下一步只能在独立 train/validation/holdout 与 scripted opponent matrix 上验证 option consumer；若闭环 oracle 无增益，立即淘汰该 lane，不蒸馏失败规划器 | `src/agent/experiments/prereg/day_option_compiler.json`；`src/agent/experiments/results/day_option_compiler_001.json`；`tests/t0_contract/test_day_option_compiler.py`；`src/agent/experiments/fixtures/day_option_compiler_001.json` |
| Q43 | `option-consumer-001` 能否把 P2 day-boundary option 标签接成一个可运行的 coupled macro consumer，并改善 scripted opponent train matrix | 新增默认 OFF 的 `option_consumer` 层，常数级读取 day/cash/paid-land/herd/crop/shed 状态；当前置满足时联合切换第二 paid land、max-day-hand envelope、WHEAT/STRAWBERRY production push、MELON cap 和 telemetry。train seeds `30,31` × 5 scripted opponents × 双座位，相对 production control 为 `9W/0D/1L`、Wilson95 `[0.596,0.982]`、mean delta `+1189.1`、0 crash，但 `min_reward_delta=-14355.0`，负簇为 `top_tier_cow_sheep_profile-s30` | `REJECTED_TRAIN_GATE`；validation `32,33` 未读，holdout `34,35` 保持封印，生产保持 `option_consumer=false`，不打包、不上传。该方向显示 coupled option 有胜面，但 lower-tail 风险未受控；不得调阈值重跑同一候选，下一步需先做 option telemetry/attribution 或更强 oracle | `src/agent/experiments/prereg/option_consumer.json`；`src/agent/experiments/specs/option_consumer.json`；`src/agent/experiments/results/option_consumer.json`；`src/agent/experiments/results/option_consumer_train.json` |
| Q44 | `option-consumer-001` train artifact 的 lower-tail 回退集中在哪里 | 新增 offline-only `tools/option_consumer_attribution.py`，只聚合既有 train artifact，不运行新 episode、不读 validation/holdout。20 行 paired delta 中 mean reward delta `+1189.1`、min reward delta `-14355.0`、negative reward rows `8`、negative margin rows `5`；唯一负 margin cluster 为 `top_tier_cow_sheep_profile-s30`（margin sum `-56`），worst reward row 为 `top_tier_cow_sheep_profile` seed31 candidate_first，candidate/control reward `118120/132475`，delta `-14355`。按对手聚合，`early_land2_capital` mean reward delta `-3125.8`，cow/sheep `-4152.8`，但 melon/fertilizer pressure 对手为正 | 归因完成；不授权策略修改。结论是 option consumer 的风险不是单一 cow/sheep seed 的孤立异常，而是“margin 改善可伴随 absolute reward tail 回退”。下一步必须记录 per-day activation/resource trajectories，或换 oracle；不得调 option_consumer 阈值重跑 | `src/agent/experiments/results/option_consumer_attribution.json`；`tools/option_consumer_attribution.py`；`tests/t0_contract/test_option_consumer_attribution.py` |
| Q45 | `option-consumer-001` 的 lower-tail 是未触发、触发太晚，还是触发后的资源轨迹失衡 | 新增 train-only `tools/option_consumer_trajectory.py`，只重跑已用 train 子集：cow/sheep seeds `30,31` 双座位和 early-land2 seed `30` 双座位，共 12 局，不读取 validation/holdout。最差行（cow/sheep seed31 candidate_first）candidate 在 day11-18 全部触发 option；day15 起 candidate/control 作物为 STRAWBERRY `40/34`、WHEAT `0/6`，day19 后 candidate 动物由 `10COW/8SHEEP` 漂到 `9COW/8SHEEP`，day27-29 为 `7COW/11SHEEP` vs control `10COW/8SHEEP`，现金差从 day19 的约 `-578` 扩大到 day29 的约 `-16080` | 归因完成；不授权策略修改。结论：失败不是未触发，而是 coupled crop push 消耗 WHEAT/feed/herd 稳定性，造成 cow/sheep profile 下 tail 风险。下一轮若继续 P2/P3，必须把 feed reserve、herd retention 和 crop cap 纳入同一 oracle；禁止只调 option_consumer 的 cash/day/herd 阈值重跑 | `src/agent/experiments/results/option_consumer_trajectory.json`；`tools/option_consumer_trajectory.py`；`tests/t0_contract/test_option_consumer_trajectory.py` |
| Q46 | `herd-feed-oracle-001` 能否用 joint feed reserve + herd retention + crop cap invariant 修复 P2/P3 lower-tail | 新增默认 OFF 的 `herd_feed_oracle` 层，day10-24 且 high herd / low WHEAT runway 时提高 WHEAT cap/priority，并冻结 STRAWBERRY/MELON/CARROT/TOMATO 到当前 exposure。train seeds `40,41` × 5 scripted opponents × 双座位，相对 production control 为 `8W/0D/2L`、Wilson95 `[0.490,0.943]`、mean delta `+5659.8`、0 crash，但 `min_reward_delta=-12838.0`；负簇为 `early_land2_capital-s41` 和 `melon_pressure_probe-s40` | `REJECTED_TRAIN_GATE`；validation `42,43` 未读，holdout `44,45` 保持封印，生产保持 `herd_feed_oracle=false`，不打包、不上传。第二个 P2/P3 shallow resource consumer 仍有 tail 回退；该 lane 进入 cooldown。下一步必须是更强离线 resource oracle/DP 或新架构，不得调 feed_days/min_wheat_cap/freeze_crops 重跑 | `src/agent/experiments/prereg/herd_feed_oracle.json`；`src/agent/experiments/specs/herd_feed_oracle.json`；`src/agent/experiments/results/herd_feed_oracle.json`；`src/agent/experiments/results/herd_feed_oracle_train.json` |
| Q47 | `option-consumer-v2-001` 能否用机制性 joint-risk 回退（maintain）修复 `option-consumer-001` 的 lower-tail 同时保留其 train 均值胜面 | 新增默认 OFF 的 `option_consumer_v2` 层（strategy.py / planner_day.py / strategy.json），与 v1 相同 push（WHEAT 50→56、STRAWBERRY 34→40、CARROT 4→8、MELON cap 10），但仅在 joint-risk 谓词（维护 + 现金储备 + shed 余量 + 终局可清算 + COW 线资本预留 + crop 上限）全满足时施加，否则回退 maintain（null transform，与 v1-OFF 逐字节一致）。train seeds `30,31` × 5 scripted opponents × 双座位，相对 production control 为 `0W/10D/0L`、Wilson95 `[0.237,0.763]`、mean delta `0.0`、min delta `0.0`、0 crash | `REJECTED_TRAIN_GATE` + 归档 cooldown；validation `32,33` / holdout `34,35` 不读，不打包、不上传，生产保持 `option_consumer=false` 与 `option_consumer_v2=false`。v2 确实高频触发（每局 400+ 次）但 joint-risk 谓词在绝大多数触发日失败（主因 `shed_headroom`：push 增量 ~76 shed 单位超过中期可用余量；次因 `cow_capital`/`cash_reserve`），仅间歇 push 且不复制 v1 的 marginal win → 与 control 无差异。seat/matchup 不稳定性（seed30/seed31 触发日状态相同却在 day19+ 分叉，Q44/Q45）非 plan-time 状态守卫可修。下一步必须换离线 resource oracle/DP 或新架构 lane，不得调 v2 阈值重跑 | `src/agent/experiments/prereg/option_consumer_v2.json`；`src/agent/experiments/specs/option_consumer_v2.json`；`src/agent/experiments/results/option_consumer_v2_train_gate.json` |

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

- 新实验只更新本文对应条目和证据链接；完成后可归档到 `EXPERIMENT_HISTORY.md`，不再向 Blueprint 追加施工日记。
- `MODELING.md` 只在机制模型、假设边界或长期排序改变时更新。
- `SUBMISSIONS.md` 每次实际提交一行；动态分数必须带查询时间和“未收敛/已收敛”状态。
- 远程机器必须从 commit SHA 构建并回传结果 JSON；实验完成后合并一个逻辑 Git commit，禁止碎片化 docs-only 记录。

## 7. Git 状态与收敛策略

- 当前集成分支为 `codex/strategy-cluster-research`；`master` 停在旧的 closed-experiment 状态，当前不能作为生产真源。
- 2026-08-13 之后该分支有 31 个提交，其中多次把同一 P11 实验拆成指令、修订、结果和复述。历史已被远程机器消费，不做 rebase/squash；从本治理提交起执行“一个实验一个里程碑”。
- 现有 `codex/crop-mix-mid`、`codex/live-recovery-terminal-logistics` 与本地 backup/worktree 保留作历史 fixture，不继续承载新工作。新实验从集成分支短分叉，结束时只合并一个审计完的逻辑提交。
- GitHub 私有仓只用于同步代码与可再生证据，不提交 `replay/`、`.venv/`、worktree、`dist/` 或密钥。本机 Codex 不再自行同步远端；需要同步集成分支时只向用户给出明确命令。Windows Cursor 例外：允许使用机器上已配置的 Git 凭据，把 campaign 代码和结果普通 push 到专用实验分支，禁止 force-push、禁止直接 push 集成分支或 submission tag。
- Windows Cursor 允许使用其本机 Kaggle 凭据读取 leaderboard/submissions、下载我方与公开榜首 replay、生成 catalog，并在**预注册质量门全部通过后**上传一个 challenger。原始 replay、凭据和打包产物不得进入 Git；只提交 catalog、派生摘要、结果 JSON、代码和文档。上传不是实验筛选步骤：同一 campaign 最多上传一个新 challenger，上传后至少等待 3 小时且累计足够真实对局再判断，等待期禁止继续上传分钟级修正版。

## 8. Windows 自主算力 Campaign

目标不是“一次把所有规划混进生产”，而是用一个 prompt 让 Cursor 无人值守地完成多个**隔离实验 lane**，每条 lane 独立实现、筛选、淘汰，最终最多晋级一个组合。生产默认在最终 holdout 通过前保持不变。

`77f747a` 与 core-planner v2 `1f74e63` 均已判定无 survivor。两条远端分支保留为失败档案，禁止合并其 agent hooks、继续追加 seed 或把“存在 MCF/beam 类”写成“机制模型已成立”。后续给 Cursor 的 prompt 必须显式携带这一负面约束。

Cursor 的线上权限采用两阶段提交协议：先查询额度和 latest-2；若 latest-2 不含冻结 champion，先从 `6ad08fe` 重建、完整验收并重提 champion。只有 train/validation/一次性 holdout、全量回归、boundary、720-turn smoke、package audit 全通过的唯一 challenger 才能随后上传，使 latest-2 保持 `{challenger, champion}`。门禁至少要求双座位 paired cluster Wilson 下界 `>0.5`，mean 不回退、CVaR10 不回退、disaster 不增加、0 crash/illegal、p99 合规，并同时相对 champion 与层 OFF HEAD 证明独立增益。每日剩余额度不是必须消耗的 KPI。

远端交接分支固定为 `codex/windows-scaling-campaign`。Cursor 从集成分支创建/续跑该分支，每完成 Phase 0、每条 lane 和最终决策，形成一个完整里程碑 commit 并普通 push；不得 rebase/force-push，不得合并回 `codex/strategy-cluster-research`。若临时网络失败，继续本地运行并在最终报告给出待执行 push 命令。

### 8.1 评测先行

- 冻结 champion=`55475353`/commit `6ad08fe` 与 distilled-v1；生成不可重叠的 train/validation/holdout seed manifest。
- opponent matrix 至少覆盖 champion、distilled-v1、cap1、reactive market bot、glut/withhold bot；开放环 replay 只训练 forecast，不计闭环胜率。
- train 可反复看；validation 只比较每条 lane 的单一 winner；holdout 只读取一次。搜索规模、停止条件和风险阈值在开跑前写 JSON。
- 风险门使用 paired win rate + CVaR10 + disaster floor，替代容易被单个宿主/seed 扰动的裸 min；仍要求 0 crash、0 非法动作、p99 合规。

### 8.2 三条隔离 Lane

1. **调度 lane**：日级 deadline-aware min-cost flow/滚动匹配，解决未来 24 回合的 WATER/FEED/CARE/HARVEST/运输，而不是只做当前回合 Hungarian。
2. **资本 lane**：日初资源约束 DP/beam，联合土地、crew、动物、作物 cohort、现金 reserve；输出少量 macro option，在线只查表和回退。
3. **市场/对手 lane**：从 replay 训练未来一日供给/扩地/雇工 forecast；结合有限库存销售 DP，只在作物承诺、融资和卖出三个决策点消费预测。

每条 lane 必须放在默认 OFF 的独立层中，先证明 oracle/规划器本身在闭环 rollout 中有增益，再蒸馏。oracle 不增益则立即淘汰，禁止训练模型粉饰失败规划器。

### 8.3 真正的 Scaling-law 蒸馏

- 在 day-boundary 状态上枚举 macro actions，用 2–4 天闭环 rollout + terminal value 标记 counterfactual winner，而不是模仿 replay 动作。
- 训练浅 CART/规则树（depth 2–6，纯 Python 导出）预测 macro action；在线推理目标 p99 <5ms。
- 计算量按 `1k→2k→4k→8k→16k→32k` rollout 几何增长，在 validation 上画 win-rate/fidelity 对 log(compute) 曲线；连续两档边际提升低于预注册阈值即判 knee。
- 总预算默认 ≤60k games（7945HX 约 6–8h 模拟，加开发/验证可无人值守一夜）；holdout 不参与 scaling 曲线。
- 最终最多选择一个 lane winner 或一个通过消融的组合进入 holdout。无 survivor 也是完整成功结果：保留 `55475353`，提交一份 evidence commit，不改生产、不打包、不上传。
