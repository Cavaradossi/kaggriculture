# Kaggriculture Research Portfolio

## 1. 当前状态

2026-09-08：按用户明确授权，以 King 提交 `56079669` 作为 production 和后续研究 control。
根 `main.py` 是可维护的 King 单文件策略；冻结源码、提交标签及完整身份在
`tests/fixtures/submissions/manifest.json`。旧 Hungarian 位于 `src/agent/`，其参数不影响 King。
本次是基准迁移和整理，不是收益改进实验，不上传。此前 Tschinkel restore `56079695`
保留为历史安全 lineage；本次没有实时查询 latest-two，不能声称它仍在线。

当前工作项：King baseline cleanup 已完成。冻结身份、旧安全层、48 个组合的
完整等价回归（96 局前后对照）、66 项 release 和改名工具导入检查通过，验证记录归于
`src/agent/experiments/results/baseline_cleanup/`。

## 2. 路线组合看板

组合为 `STOP_AND_REPORT`，没有 `PLAN_READY` 研究卡。先完成用户授权的基准迁移，
下一张行为实验必须从可恢复 King control 创建新分支，重新明确数据划分和闭环门槛。
固定 seeds 0–7 是整理回归探针，不是未见样本，不用于 Wilson 推断或策略选择。
开源核血缘在 `replay_catalog/references/oss-families.json` 与 `docs/OPEN_SOURCE_COMPARISON.md`，不是研究卡，也不构成下一张 `PLAN_READY`。现榜走路普查若引用须带 `captured_at`，见 `top-tape-census-*.json`，禁止把名次写进本节当当前状态。

## 3. 关键实现与证据边界

King 依据商店阶段选择预存动作序列，再用公开状态特征选择市场订单，叠加固定条件修正。
它不是统一最优规划器。旧 Hungarian 的阶段目标、分配算法和性能降级不描述 King。
单个轨迹指纹相同不证明所有状态行为等价；本次采用完整轨迹比较及合成分支覆盖。
公开评分没有简单可验证的微优化上限；旧市场相关性或首次分叉位置不作为因果结论。
被替代的当前状态和已决实验细节保存在 `EXPERIMENT_HISTORY.md`，不在此复制。

## 4. 当前研究卡片

本次没有创建研究卡。后续卡必须参考 `PROBLEM_MAP.md` 的 EVAL-01，
声明 class、submission_capable、distance_to_upload、假设、划分和数值门槛。
尚未选择具体策略假设，因此当前无可执行研究范围或种子分配。

## 5. 滚动目标与计划模式

没有收益改进的自动续跑授权。当前工作项只接受行为等价；差异必须定位，不能修改预期掩盖。
种子注册表现名为 `src/agent/experiments/prereg/seed_registry.json`，历史记录中的
`e0_seed_registry.json` 是其旧路径。冻结历史文件和已消耗样本保持原记录。

## 6. 维护规则

当前状态仅在本文维护；实现合同在 BLUEPRINT；验收在 TESTING；上传事实在 SUBMISSIONS。
每个外部观察必须带采集时间与来源。本次没有新外部成绩或 replay 结论。
