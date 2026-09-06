# 开源方案与本地实现比较

本文记录公开实现的结构级审计和本地代码卫生边界。公开分数只作为带时间的外部观察，不作为机制证明或生产授权。

## 留存与更新规则

应当拉取代码，但采用分层留存：

1. **临时副本**：用 `kaggle kernels pull <owner>/<slug> -p .research/open_source/<slug> -m` 获取源码和元数据，只用于静态审计；目录保持 ignored，不进入 submission package。
2. **长期证据**：提交 notebook 的 owner、slug、精确拉取命令、`captured_at`、页面更新时间、版本/commit（若有）、源码包 SHA-256 和审计结论。不把没有明确许可证的第三方代码复制进生产源码。
3. **可移植实现**：只有经过本地重写、许可证确认、disjoint seed 验证和研究卡门禁后，才进入 `src/agent`；移植代码必须保留来源注释和与原实现的差异说明。

外部页面会变化，因此每次复查都新建一条带时间的记录，不覆盖旧结论。页面分数只记录为当时快照；结构结论只有在源码再次拉取、哈希变化检查和本地复现实验后才能升级。每次新 notebook 出现、源码 hash 改变、赛事引擎 pin 改变或当前研究卡切换时更新本文；单纯分数波动不触发生产改动。

当前建议留存的首批来源是：`destbreso/97-predictable-extracting-decision-trees`、`paiky1995/inside-the-kaggriculture-market-machine`、`thomastschinkel/kaggriculture-public-state-router-74-5-win-rate`、`flexonafft/kaggriculture-adaptive-farm-intelligence` 和 `prvsiyan/where-the-wheat-remembers-tomorrow-kaggriculture`。Apex 已完成一次源码留存与结构审计；其余来源在网络可用时按同一规则拉取。

2026-09-06 批量审计结果保存在 ignored manifest `.research/open_source/manifest.json`：Adaptive Farm、Apex、800 paired 成功并记录文件 SHA-256；Decision Trees、Market Machine、Public State Router、Wheat 拉取因 Kaggle API 连接重置失败，manifest 保留了错误和时间戳，不能视为已审计源码。

## 当前结论

本地实现的主要优势是可验证性：引擎 1.32.7 已 pin，`ledger` 统一经济推导，`state_parser`/`safety_layer` 提供异常降级，Hungarian 路由处理单位任务分配，回放 catalog 对 raw、哈希和派生指标 fail-closed。生产配置只启用 `staged_cap2` 与 `terminal_sweep`，研究层默认关闭。

本地实现的主要短板是上层决策仍以固定规则和大量 feature flag 组合表达，跨天意图、资金约束和销售节奏没有一个清晰的可观测“宏观决策 -> 执行器”接口。大量历史实验模块是有意保留的离线证据，不应仅因文件名含 `e6`、`q56`、`v2` 等标识而删除。

## 已审计的公开结构

### Apex V7 God Emperor

来源：Kaggle Kernel `avioon/kaggriculture-apex-v7-god-emperor`，通过 `kaggle kernels pull` 于 2026-09-06（Asia/Shanghai）成功获取；本地审计副本为临时目录，未纳入提交。

可验证亮点：

- C++ submission 采用离线生成的固定 action tape，运行时只做数组查找和少量状态分支，适合 1 秒 turn budget。
- 以 72 turn segment 为单位计算未来购买/雇佣需求，在 segment 边界运行 `six_day_budget_guard`，只出售超过静态储备的库存来筹资。
- 在 step 360 根据公开商店、市场肥料库存和对手作物数量选择路线；其余回合保持 tape 行为，降低在线策略抖动。

可借鉴部分：把离线计划、滚动现金可行性检查和在线执行明确分层；将跨天资金缺口变成可测试的 guard，而不是散落在 crop cap 条件中。

不可直接移植部分：C++ ABI、编译期 tape 和外部 runtime 类型不适合直接进入当前 Python submission；固定 tape 也可能把隐藏 seed 和对手变化过拟合，必须先在本地 disjoint seed 上验证。

## 与本地实现的差距矩阵

| 维度 | 公开方案常见做法 | 本地现状 | 建议 |
|---|---|---|---|
| 宏观决策 | 分段 tape/路线选择 | `planner_day` 内多层条件 | 提取显式日级 intent 数据结构，保持执行器不变 |
| 现金流 | segment budget guard | ledger 有推导，在线约束分散 | 复用 ledger 建立只读 feasibility guard，先做 FOUNDATION 卡 |
| 销售时机 | 训练/规则预测卖出窗口 | 市场层多为 OFF，卖出由 planner 触发 | 先做 open-loop measurement，禁止直接以 replay 相关性宣称胜率 |
| 执行与移动 | 固定动作或 BFS/Hungarian | Hungarian + safety 已生产验证 | 保留并作为不可替换执行底座 |
| 评估 | 大量 paired games | 有严格分层测试与 catalog | 保留 fail-closed 审计和最新两版治理 |

## 代码卫生边界

已确认不应删除：`e6_consumer`、`market_impact`、`meta_controller`、`opening_book` 等按 feature flag 延迟加载或被测试/离线工具引用；`l0_starter` 是显式测试入口；`ledger` 和 `replay_catalog` 是证据源。实验编号和 P0/P1/P2 严重级别属于治理标识，不按普通命名问题处理。

可继续清理的低风险对象：只被离线调试脚本引用的临时工具、重复的历史生成脚手架、以及没有任何 import/test/catalog 引用的缓存文件。每项删除前必须用 `rg` 和 `git grep` 证明引用为空，并运行完整测试和 package audit；不得删除带 provenance 的结果文件。

## 下一步研究接口

下一张研究卡应围绕“日级 intent + 可行性 guard + 销售时机观测”定义输入、输出、预算和 disjoint seeds。它通过 `planner_day` 产生意图，由现有 `scheduler_turn`、`market_planner` 和 `safety_layer` 执行；在获得 paired gate 前不得开启生产 flag 或上传。
