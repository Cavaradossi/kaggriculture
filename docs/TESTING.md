# Kaggriculture 测试与 Corner-Case 目录

> 适用基线：`kaggle-environments==1.32.4`；`kaggriculture.py` SHA-256 `9741c0470a8db98a70644491d5121ae6295413343d1a08ef9fcee35e0b76f2c5`。
> 职责：本文是详细测试目录；`BLUEPRINT.md` T0–T6 定义验收层级，`COMPETITION_OVERVIEW.md` 定义机制事实，`MODELING.md` 定义模型不变量。

## 1. 测试原则

1. **Error 优先于强度**：任何会抛异常、超时、返回非法 schema、破坏现金/shed/清算可行性的缺陷均阻塞提交。
2. **三种证据分离**：源码结论、引擎微测、agent E2E 分别记录，任何一种不能冒充另外两种。
3. **边界三点法**：容量、资金、数量、时间和索引至少覆盖 `limit-1 / limit / limit+1`；空值另测。
4. **顺序成对法**：凡依赖执行顺序的行为，至少测试 `A→B`、`B→A`、同回合并发和缺失一方。
5. **失败必须可控**：环境对非法动作的 no-op/部分成交不等于 agent 可以依赖失败兜底；安全层应提前拒绝并返回合法动作。
6. **ONLINE 永不抛异常**：任意解析、规划或调度异常均降级到当下 schema-valid、资源可行的动作；最末 fallback 为 `PASS`。
7. **不声称穷尽**：本目录通过明确案例 + 属性测试 + 有状态 fuzz + 多 seed 整局压力测试覆盖未知组合。

## 2. 记录格式与状态

每个测试记录：`id / layer / source_hash / seed / initial_state / actions / oracle / observed / status / regression_file`。

状态仅允许：

- `specified`：已定义 oracle，尚未实现；
- `implemented`：测试已实现但未绑定当前环境指纹；
- `passing`：在当前版本/哈希通过；
- `version_specific`：只对指定环境指纹成立；
- `blocked`：前提未满足；
- `quarantined`：仅允许非提交阻塞的外部不稳定测试，必须有原因和解除条件。

所有失败必须输出 `BUILD_ID`、环境版本/哈希、seed、step/day/hour、玩家编号、最小状态摘要和最后 N 个动作；私有状态只落本地测试产物。

## 3. 全局不变量

| ID | 不变量 |
|---|---|
| `INV-001` | `agent(obs, cfg)` 在任何可解析输入上返回对象；ONLINE 模式不向外抛异常。 |
| `INV-002` | 返回值始终满足 action schema；market 订单数 `<=10`，hands 动作数不越过公开 hand 数。 |
| `INV-003` | 计划订单每个执行前缀的预计现金均 `>= cash_reserve >= 0`。 |
| `INV-004` | `projected_shed + inbound + feed_reserve <= shedCapacity - safety_buffer`。 |
| `INV-005` | `SELL(item,n)` 的 n 不超过当前 shed 可售量；背包货先经过 shed。 |
| `INV-006` | 新种作物在种植日结束前必须被 WATER；否则该 PLANT 不得发出。 |
| `INV-007` | 有终局价值的动物不得达到连续两日未喂；无 wheat 时不创建虚假 FEED 任务。 |
| `INV-008` | 任务图资源消耗、单位位置和 deadline 在每次局部修复后仍可行。 |
| `INV-009` | provisional/unresolved/哈希不匹配的数据不能进入正式 quota；CAP 通过后仍须重建账本行。 |
| `INV-010` | 终局价值只计剩余回合内可完成 `HARVEST→背包→shed→SELL` 的数量。 |
| `INV-011` | 任意市场前缀模拟与 pin 后引擎在 money/inventory/price/shed 上一致。 |
| `INV-012` | 固定 seed、构建和玩家编号时输出可复现；交换玩家编号不产生 schema/Error 差异。 |
| `INV-013` | 普通回合不得触发全量日级规划；超时/预算不足时只降级复杂度，不移除 safety。 |
| `INV-014` | 非有限数、负数量、越界索引和未知枚举不得进入最终 action。 |
| `INV-015` | 任意完整 episode 最终状态不是 `ERROR`/`INVALID`，且无未记录 fallback 风暴。 |

## 4. T0：输入、Schema 与解析

| ID | Corner case | Oracle |
|---|---|---|
| `ACT-001` | 标准 `farmer/hands/market` 三键 | 合法并保持语义。 |
| `ACT-002` | action 为 `None`、字符串、列表、空对象 | safety 输出默认合法 PASS；不抛异常。 |
| `ACT-003` | 缺 farmer/hands/market 中任一键或全部缺失 | 缺失项使用安全默认值。 |
| `ACT-004` | farmer op 为空列表、未知 op、参数缺失/多余、大小写错误 | ONLINE 清洗为 PASS；LOCAL_DEV 可记录明确错误。 |
| `ACT-005` | hands 为非列表、少于/等于/多于公开 hand 数 | 归一化为恰好公开 hand 数；不让环境索引越界。 |
| `ACT-006` | hand 位置重叠、位置为边界、锁地或 shed 访问点 | parser 保留合法公开状态；scheduler 不假定位置唯一。 |
| `ACT-007` | market 非列表；订单为空、未知、数量缺失 | 删除非法订单而不影响其余合法订单。 |
| `ACT-008` | market 订单 9/10/11 条 | 最多保留 10 条；裁剪后重新验证资源前缀。 |
| `ACT-009` | 数量 `-1/0/1`、浮点、字符串整数、极大整数、NaN/Inf | 仅接受有限正整数且设工程上限。 |
| `ACT-010` | observation 缺共享字段、私有字段或新增未知字段 | 缺必需字段走 fallback；未知字段向前兼容。 |
| `ACT-011` | farms/player/private 长度或索引不一致 | 不读取越界；返回 PASS 并记录解析告警。 |
| `ACT-012` | day/hour 与 step 不一致 | 以 pin 后契约的 step 派生值为校验，冲突时降级且记录。 |
| `ACT-013` | money/price/inventory 为负、超大或非有限 | 不进入 ledger/action；安全 fallback。 |
| `ACT-014` | `remainingOverageTime` 缺失、0、负数、非有限 | 使用最保守预算档，不抛异常。 |

## 5. T1：环境 Capability 边界

### 5.1 单位、地图和仓储

| ID | Corner case | Oracle |
|---|---|---|
| `UNIT-001` | 地图四边和四角移动出界 | 规划器不发越界移动；环境对照为 no-op。 |
| `UNIT-002` | 穿越锁定象限 | 移动可通过，tile 操作不可安排。 |
| `UNIT-003` | shed 四访问点逐一执行 PICKUP/PLACE/DROP | 四点等价可访问；其它坐标不可访问。 |
| `UNIT-004` | 多单位同一访问点同回合存取 | 按引擎 farmer→hands 顺序重放，结果守恒。 |
| `UNIT-005` | 单位背包 0/1/100/>100 件 | 当前 wheel 无背包容量截断；版本变化立即失败。 |
| `UNIT-006` | PICKUP 请求 0/现有量/超出现有量 | 非正数 no-op；超量最多取现有量。 |
| `UNIT-007` | PLACE 到 shed，剩余容量 0/1/n-1/n | 只放可容纳量，余量留背包。 |
| `UNIT-008` | DROP 到 shed，剩余容量 0/1/n-1/n | 可容纳部分入仓，所有背包余量被丢弃。 |
| `UNIT-009` | 日终自动倒仓，容量 99/100/101 | 最多保留 100，溢出丢弃；所有单位背包清空。 |
| `UNIT-010` | 多种物品共享 shed 容量 | 总和而非单品分别受 100 限制。 |
| `UNIT-011` | day boundary 后 hands 和 inventories | hands 消失，主 farmer 重生，inventories 重置。 |
| `UNIT-012` | HIRE 发生在 hour 0/23，连续 1/10/11 个 HIRE | 本回合不可行动；下一回合可用；日终清除；仅前 10 订单。 |

### 5.2 种植、作物与肥料

| ID | Corner case | Oracle |
|---|---|---|
| `CROP-001` | 同回合买 seed 并 PLANT | 单位动作先执行，不能使用当回合买入种子。【证据: microtest（interpreter 单位动作循环 kaggriculture.py:890-916 先于 `_process_market` :918）；探针: 同回合 PLANT+CARROT / BUY_SEED CARROT 1，step1 种子=1 但 tile(4,4) 仍 None，step2 PLANT 才成功】 |
| `CROP-002` | 同作物并发 PLANT 需求为 seeds-1/seeds/seeds+1 | 前两者成功；超出时该作物全部 PLANT 转 PASS。 |
| `CROP-003` | 不同作物中只有一种超卖种子 | 只阻断超卖的作物，另一种照常处理。 |
| `CROP-004` | 空地/已有作物/结构/weed/锁地上 PLANT | 仅解锁空地可种。 |
| `CROP-005` | planting day WATER/未 WATER | WATER 存活；未浇当晚变 weed。 |
| `CROP-006` | 连续未浇计数 0/1/2，跨日边界 | 达 2 时变 weed；重复 WATER 当日无额外效果。 |
| `CROP-007` | 一次性作物奖励窗口前一日/首日/末日/后一日 | 只在闭区间内增加 yield，受 max cap。 |
| `CROP-008` | melon age 8/10/11/12/13，施肥与否 | 验证提前触顶、死回合、衰减起点。 |
| `CROP-009` | ongoing 首产日前/当天/各 interval/超过 max_yield | 只在计划事件累积，事件数达到上限后停止。 |
| `CROP-010` | ongoing 同日 WATER+有效肥、缺 WATER、有 WATER但肥过期 | 分别 +2/+1/+1，且总 yield_units 截至 max_yield。 |
| `CROP-011` | FERTILIZE 未来 3 日边界及 day rollover | 生效日集合与 wheel 一致，无 off-by-one。 |
| `CROP-012` | HARVEST yield 0/1/max、成熟前/成熟日/衰减期 | 0 为 no-op；有效时一次全收；一次性作物移除。 |
| `CROP-013` | weed 上 DIG；结构占用时 DIG；锁地 DIG | weed 可清；占用动物的结构与锁地按引擎 no-op。 |
| `CROP-014` | harvest 后同回合尝试 PLANT/WATER | 单单位每回合仅一动作，调度器不得假定原子复种。 |

### 5.3 动物

| ID | Corner case | Oracle |
|---|---|---|
| `ANM-001` | BUILD_COOP/PASTURE 在空地、占用地、锁地 | 仅解锁空地成功。 |
| `ANM-002` | PLACE 正确/错误动物到结构，n=0/1/>1 | 匹配结构一次只放一个；错误类型 no-op。 |
| `ANM-003` | 同回合买动物并 PLACE | 市场后结算，不能当回合放置。【证据: source（同 interpreter 顺序：PLACE 为单位动作 kaggriculture.py:449，BUY_ANIMAL 为市场单 :581，单位动作循环 :890-916 先于 `_process_market` :918）。行为探针待 E3 脚手架——PLACE 需站在已有结构(如 COOP)且动物已在背包，step0 不可构造】 |
| `ANM-004` | FEED 时背包 wheat 0/1/>1，shed 有但背包无 | 仅从执行单位背包扣 1；重复 FEED 不再扣。 |
| `ANM-005` | 连续未喂 0/1/2 天 | 达 2 天逃跑，结构保留。 |
| `ANM-006` | CARE 但未 FEED、FEED 但未 CARE、两者都有 | 仅 fed+cared 日 bank +1。 |
| `ANM-007` | CARE bank 跨 goose/cow/sheep interval | 下一次 fed 的计划产出兑现全部 bank 后清零。 |
| `ANM-008` | 计划产出日未 FEED | base 仍按源码路径核对，care bank 不被错误兑现。 |
| `ANM-009` | yield_units 在 max_held-1/max_held，叠加 base+bonus | 截断到 max_held，不产生隐藏溢出。 |
| `ANM-010` | HARVEST 0/1/max_held 产物 | 一次取走全部当前 yield_units。 |
| `ANM-011` | fertilizer_available false/true，重复收集 | true 时收 1 后置 false；同日不可重复收。 |
| `ANM-012` | 未 FEED/CARE 的存活动物日终 fertilizer | 当前 wheel 仍刷新 true；不累积超过 1。 |
| `ANM-013` | 动物逃跑当日 fertilizer/CARE/yield 处理 | 逃跑后只留结构，不产生幽灵产物或任务。 |
| `ANM-014` | 最后可产日前后停止维护 | terminal value 为 0 时可停；仍可清算时不得误停。 |

### 5.4 市场、资金和土地

| ID | Corner case | Oracle |
|---|---|---|
| `MKT-001` | SELL 数量 0/1/shed/shed+1 | 非正数被安全层拒绝；超量只成交至 shed 清零后停止。 |
| `MKT-002` | 背包有货、shed 无货时 SELL | 不成交；agent 不应发出。 |
| `MKT-003` | BUY_PRODUCT/BUY_ANIMAL 在 shed 总量 99/100 | 99 可买 1；100 立即停止。 |
| `MKT-004` | BUY_SEED 在 shed 满时 | seeds 独立，不受 shed 100 限制。 |
| `MKT-005` | money 为 price-1/price/price+1 | 分别失败/成功/成功；每个订单前缀均验证。 |
| `MKT-006` | 一个批量订单中途现金耗尽或 shed 填满 | 已成交前缀保留，订单随后停止，其它订单按列表继续。 |
| `MKT-007` | 9/10/11 个市场订单，合法与非法混排 | 环境只看前 10；agent 先清洗再裁剪并重算资源。 |
| `MKT-008` | BUY/SELL 跨 `I0-1/I0/I0+1` | 双侧公式、四舍五入和下限与引擎逐单位一致。 |
| `MKT-009` | 售价恰为 1 | 成交并收 1，但市场 inventory 不再增加。 |
| `MKT-010` | 双方同品同量同方向订单 | 每单位使用相同 pre-commit quote，随后共同更新。 |
| `MKT-011` | 双方同品异量、反向 BUY/SELL、异构订单列表 | ledger 按真实 lockstep 与订单索引顺序一致。 |
| `MKT-012` | BUY 后立即 SELL（净收益 0）；SELL 后立即 BUY（净损失，非 0） | BUY→SELL：引擎对 BUY_PRODUCT 用 post-buy 库存 `inv-1` 报价（kaggriculture.py:578），无变化市场下往返净收益 0，且仅对 WHEAT/FERTILIZER 成立（二者在 PRODUCTS 可 SELL）。SELL→BUY：SELL 用当前库存报价、BUY 用 `inv-1` 报价，方向相反不抵消，净为负（探针实测 WHEAT：-26.0）。BUY_SEED/BUY_ANIMAL 为固定价且不可 SELL，不适用本断言。【证据: microtest（WHEAT BUY step1/SELL step2 net=0.0；SELL step1/BUY step2 net=-26.0）】 |
| `MKT-013` | fertilizer 无 town 消费；wheat/fertilizer 可回购 | 共享库存变化正确，不虚构自然恢复。 |
| `MKT-014` | HIRE 边际成本、余额刚好不足、日内 hires_today | Fibonacci 成本与失败前缀一致；日终重置计数。 |
| `MKT-015` | BUY_LAND 余额边界及超过全部象限 | 按 NE→SW→SE；无钱或全解锁时 no-op。 |
| `MKT-016` | 同回合 HIRE/BUY_LAND 与其它订单的位置交换 | 原子订单按订单索引处理，现金路径随顺序改变。 |

### 5.5 Town、日界和随机性

| ID | Corner case | Oracle |
|---|---|---|
| `TOWN-001` | step 0、hour 0/23、day rollover | day/hour/step 映射无 off-by-one。 |
| `TOWN-002` | town tick 前一回合/当回合/后一回合 | 玩家市场先执行，town 后消费，价格刷新顺序一致。 |
| `TOWN-003` | day 9/10/19/20 的 center multiplier | 精确确认阈值及 observation day 口径。 |
| `TOWN-004` | 商店解锁日 day 3/6/9/12/15/18/21/24（每 3 天，首店 day 3，共 8 家；day 0 无店） | 与 wheel 一致。实测（PASS vs PASS，默认 seed）：解锁序列 PIZZA_SHOP(day3)→BRUNCH_SPOT(6)→PET_CAFE(9)→BAKERY(12)→FARMERS_MARKET(15)→SMOOTHIE_SHOP(18)→ICE_CREAM_SHOP(21)→YARN_STORE(24)，之后稳定。 |
| `TOWN-005` | 普通店、单品店、无关产品 | 每 tick 分别 1/2/0 件。 |
| `TOWN-006` | 市场库存不足 town 消费量 | 允许库存降至引擎定义范围，价格同步刷新。 |
| `TOWN-007` | 同 seed 重跑、不同 seed、玩家编号交换 | 同 seed 解锁序列可复现；线上 agent 不读取隐藏 seed。 |
| `TOWN-008` | 最后一家商店已解锁后继续到解锁日 | 列表不重复、不越界。 |
| `TOWN-009` | weedSpawnChance=0/1/default，固定 seed | 0 不生成、1 对可用空地生成、default 可复现。 |

## 6. T2/T3：账本和 Capability 门禁

| ID | Corner case | Oracle |
|---|---|---|
| `LED-001` | 每个产品库存位于 `I0±{0,1,T,2T}` | 解析价格与引擎完全一致。 |
| `LED-002` | 批量 0/1/小量/跨曲线锚点/触底 | 逐单位积分等于引擎模拟；不使用 `base×q`。 |
| `LED-003` | 双方买卖 + town 同回合 | inventory、money、price 状态方程守恒。 |
| `LED-004` | 现金恰好够总额但不够中间高价前缀 | 按真实顺序判不可行，不用平均价放行。 |
| `LED-005` | shed 峰值恰为 buffer 边界及超 1 | 边界可行，超 1 拒绝。 |
| `LED-006` | 生产可行但无法在终局前搬运/出售 | 超出部分 terminal value=0。 |
| `LED-007` | 同候选集中销售 vs 滴卖 | 相同数量/对手/解锁路径比较，避免口径漂移。 |
| `LED-008` | wheat 自产/采购/对手采购区间 | shared procurement cost path 覆盖真实引擎结果。 |
| `CAP-001` | provenance 为 provisional/unresolved | `can_score` 与 `can_enter_param_grid` 均拒绝。 |
| `CAP-002` | ledger-derived + score_only | 可 score，不可进入 param_grid。 |
| `CAP-003` | ledger-derived + quota_allowed | 两接口均放行。 |
| `CAP-004` | CAP verified 但账本行未重建 | 仍拒绝。 |
| `CAP-005` | version_specific 哈希匹配/不匹配 | 匹配才允许重建；不匹配回 unresolved。 |
| `CAP-006` | caps/ledger schema 版本未知或内容哈希损坏 | 构建失败；ONLINE 使用最保守内置 fallback。 |

## 7. T4：调度、安全层与终局

| ID | Corner case | Oracle |
|---|---|---|
| `SCH-001` | 候选/计划/任务图为空 | 合法 PASS，不异常。 |
| `SCH-002` | 同一单位多个同 deadline 任务 | 稳定确定性排序；资源只消耗一次。 |
| `SCH-003` | 单位路径被 weed、结构或新锁地状态破坏 | 局部修复或 PASS，不发不可达动作。 |
| `SCH-004` | 新种后剩余动作不足以 WATER | 取消 PLANT，而不是种下后死亡。 |
| `SCH-005` | FEED deadline 与 harvest/shed 冲突 | 依据 terminal value 排序且保持生存不变量。 |
| `SCH-006` | shed 90/99/100 与 inbound 同时出现 | 触发周转；不再买入导致溢出/饿死。 |
| `SCH-007` | market planner 合并/排序订单后 | 重新验证现金、shed、数量和 Top-10 前缀。 |
| `SCH-008` | 事件触发切换但新 archetype capability 不满足 | prune 后留在旧可行计划或 fallback。 |
| `SCH-009` | planner 抛异常、超时、返回半成品/非法动作 | safety 返回 cached feasible action；无缓存则 PASS。 |
| `SCH-010` | cached plan 与最新状态漂移 | 每回合轻量校验；失效任务局部删除，不盲执行。 |
| `END-001` | step 718/719 背包有货、shed 有/无空间 | 只安排仍可完成入仓和销售的数量。 |
| `END-002` | 最终回合 shed 多产品且订单种类 9/10/11 | Top-10 选择最大可清算价值，未入选货价值为 0。 |
| `END-003` | 最终销售价格为 1 | 仍出售，严格优于持有归零。 |
| `END-004` | 最后生产事件发生但无运输回合 | 不计虚假 terminal value。 |
| `END-005` | 维护已无后续可清算产出 | 可停止 WATER/FEED/CARE，释放动作。 |
| `END-006` | 日终自动倒仓与 episode 结束同边界 | 以真实 interpreter 顺序决定能否再 SELL，不作乐观假设。 |

## 8. T5/T6：整局、镜像、性能与打包

| ID | Corner case | Oracle |
|---|---|---|
| `E2E-001` | agent vs PASS，固定 seed 集 | 720 回合、0 Error、所有全局不变量成立。 |
| `E2E-002` | agent vs starter/random/冻结版本 | 交换玩家编号均跑满；不以环境失败制造胜局。 |
| `E2E-003` | exact mirror | 不出现双方共同 shed 溢出、不可清算囤货或异常价格自毁。 |
| `E2E-004` | 参数轻微扰动 mirror | 策略切换不振荡，风险指标在预注册阈值内。 |
| `E2E-005` | 对手极端早卖/晚卖/不卖/大量买 wheat | 己方仍保持现金、shed、feed 和清算可行。 |
| `E2E-006` | 多 seed 覆盖所有首店及解锁排列代表 | 不依赖隐藏 seed；观测驱动承诺正确。 |
| `PERF-001` | step 0 冷启动 | import、初始化和首动作在预算内；不在线建大表/JIT。 |
| `PERF-002` | 普通/日界/事件触发回合 | 分别记录 p50/p95/p99/max；普通回合无全量重算。 |
| `PERF-003` | overage 60/阈值/0 | 按固定顺序降级，safety 永不被关闭。 |
| `PERF-004` | 人工注入慢 ledger/planner | 超时返回 cache/PASS，episode 不 Error。 |
| `PKG-001` | tar.gz 根目录 main.py、大小边界、无父目录依赖 | 空目录解压后可导入和调用。 |
| `PKG-002` | 禁网络、只读 cwd、无项目环境变量 | 720 回合可运行且零写盘。 |
| `PKG-003` | 仅提交白名单依赖 | 无本地 `.venv`、绝对路径或隐式 site-packages 依赖。 |
| `PKG-004` | caps/ledger/budget 缺失或损坏 | BUILD 阻断；ONLINE artifact 冒烟不得静默带坏文件。 |

## 9. 属性测试与有状态 Fuzz

### 9.1 生成域

- 数值：`-1, 0, 1, limit-1, limit, limit+1, large, NaN, ±Inf`；
- 时间：`step 0/1/22/23/24`、day 3/10/20 边界、step 718/719；
- 库存：每品 0/1、shed 总量 99/100/101、市场 `I0±1` 和价格地板；
- 地图：四角、四边、shed 四入口、锁定/解锁、空地/作物/结构/weed；
- 动作：合法、未知、缺参、超参、乱序、重复、跨资源冲突；
- 对手：PASS、同订单、反向订单、异构列表、极端供给/采购；
- capability：每种 provenance/usage/status/hash 组合。

### 9.2 必测属性

1. 任意生成 observation 经 parser/safety 不抛异常并返回 schema-valid action。
2. safety 是幂等的：`safe(safe(action)) == safe(action)`。
3. 增加不可用资源不能增加可执行任务；增加合法资源不能使原可行计划无故变非法。
4. 市场逐单位模拟前后 money + inventory 变化与引擎一致，价格始终为有限整数且 `>=1`。
5. 调度器每一步只移动到相邻合法坐标或执行当前位置动作。
6. 任意局部修复后重新满足 `INV-002` 至 `INV-010`。
7. 同 seed/同构建重放动作轨迹得到同一公开状态与终局 reward。
8. 任意异常注入仅增加 fallback/告警，不产生 Error 或越过 safety。

Fuzz 失败必须自动保存 seed 与动作轨迹，并执行 shrinking，固化为具名回归用例后才能关闭。

## 10. 覆盖门槛

- **每次修改**：受影响模块的确定性案例 + 全局不变量 + 最小 E2E。
- **E2 前**：`ACT/UNIT/CROP/MKT/TOWN/LED/CAP/SCH/END` 中与纯作物相关的 P0 全部 passing；至少一组随机状态 fuzz 和多 seed 720 回合。
- **E3 前**：全部 `ANM-*` passing；动物 mirror 与 wheat 紧缺压力局通过。
- **E4 前**：`TOWN-*`、共享市场账本和解锁路径代表集通过。
- **任何提交前**：T0–T6 对应强制集、step0 冷启动、只读/无网络打包冒烟、完整 720 回合、exact mirror、玩家编号交换全部通过。

代码覆盖率只作漏测信号，不作唯一门槛；关键分支必须以测试 ID 明确覆盖。新增机制、状态字段、fallback 或市场分支时，必须先在本文新增/更新测试 ID，再实现代码。

