# Kaggriculture 赛事初探

> 文档作者：OpenAI Codex（GPT-5）  
> 调研日期：2026-08-04（Asia/Shanghai）；机制刷新复核：2026-08-06；页面信息复核：2026-08-10
> 赛事主页：<https://www.kaggle.com/competitions/kaggriculture>  
> 文档定位：供后续 coding agent 快速建立完整赛事上下文。本文优先记录官方页面与 Kaggle Staff 信息；社区发现会明确标为“待实测”。
> 当前机制基线：线上 replay 已观察 `module_version=1.32.7`；审计 wheel SHA-256 `2a1bb862ad2d6463080f80f6a766f46d94b53fd57168cfeddb9857fc3dbc4c8f`，其中 `kaggriculture.py` SHA-256 `bc8a54879ef02c7ea64b8b333d6a976f0ea65c4949149d01f463f23bccee653e`。历史 1.32.6 / `fb9215c5...2bcf` 只用于旧证据复现，不能授权当前 promotion。

## 1. 一页结论

Kaggriculture 不是传统的表格预测赛，而是 Kaggle Featured Simulation Competition。参赛者提交一个 Python 智能体，在共享市场、各自独立农场的双人 30 天经营模拟中自动行动。每局 720 回合（30 天 × 24 回合），局末银行余额更高者获胜。

真正的优化目标不是单局利润最大化本身，而是提高对不同对手的胜率：在线榜使用类似技能评级的对手持续配对，最终只看胜/负/平，不看两边币值差距。截止后还会继续跑约两周对局，再对这些 episode 做一次 Bradley-Terry tournament，产生最终排名。

这意味着一个有竞争力的方案至少需要同时处理：

- 长周期资本配置：种子、动物、雇工、土地扩张的回本期；
- 空间与调度：移动、浇水、喂养、采收、仓库搬运，每个单位每回合只能做一个动作；
- 动态共享市场：双方销售会共同改变价格，城镇需求也会消耗市场库存；
- 部分可观测博弈：双方农场公开，但仓库、种子和单位背包仅自己可见；
- 随机性与鲁棒性：随机杂草、匹配对手、动态价格以及可能存在的实现边界；
- 工程稳定性：线上 submission 先与自身进行验证局，超时、异常或打包错误会直接判 `Error`；默认 `actTimeout=1` 秒，整局初始 `remainingOverageTime=60` 秒。

1 秒的逐回合时限约束部署热路径：本仓禁止在线搜索、MCTS、模型拟合或大模型推理；规则、查表、已编译条件分支或轻量学习消费者都须实测冷启动、最坏回合和整局 overage。离线训练/搜索成本与部署成本分开评估，一次特定网络或调用实现的超时不能推出整个 ML/RL 方法族不可用。

参赛人数、团队数和提交数增长很快，应以比赛主页实时显示为准；历史快照只适合观察比赛热度，不应作为稳定赛事参数维护。

## 2. 基本信息与时间线

| 项目 | 内容 |
|---|---|
| 赛事赞助方 | Google LLC |
| 承办平台 / Competition Host | Kaggle |
| 类型 | Featured Simulation Competition |
| 总奖金 | USD 50,000 |
| 奖励结构 | 第 1 至第 10 名各 USD 5,000 |
| 开赛 | 2026-07-29 |
| 报名/接受规则截止 | 2026-09-23 23:59 UTC |
| 组队合并截止 | 2026-09-23 23:59 UTC |
| 最终提交截止 | 2026-09-30 23:59 UTC |
| 继续运行对局 | 2026-10-01 至约 2026-10-15，或直到排行榜收敛 |
| 最终定榜 | 上述运行期结束后，以 Bradley-Terry tournament 结果为准 |

组织方保留调整时间线的权利。北京时间为 UTC+8，因此页面所列 23:59 UTC 对应次日 07:59（北京时间）。正式操作前应再次查看 Kaggle 页面。

## 3. 对局、排名与提交机制

### 3.1 单局胜负

- 两名玩家各自经营一块农场，但共用市场和城镇需求系统。
- 默认开局资金为 3,000 coins。
- 每局 720 turns，24 turns/day，共 30 days。
- 局末银行余额更高者胜；允许平局。
- 未售出的仓库或背包物资不计入最终余额，因此最后必须考虑清仓。
- 评级更新只看胜/负/平，币值差距不影响评级变化。

### 3.2 在线匹配与榜单

- 每队每天最多提交 5 个 agent。
- 每次成功提交会先运行 validation episode：agent 对战自己的副本。
- 验证失败会标为 `Error`，可下载 agent logs 调试。
- 验证通过后以默认 rating 进入匹配池，通常对战 rating 相近的 bot。
- 新 bot 的 episode 频率更高；已提交 bot 会继续运行对局直到比赛结束。
- 为减少活跃 bot 数，只有最近 2 次提交被跟踪并用于最终评测。
- 排行榜只展示本队分数最高的 bot，但 Submissions 页可看所有提交。
- 击败高 rating 对手带来的 rating 增幅通常更大；平局倾向拉近两者 rating。

Evaluation 页面没有公开 rating 的数值初始值、内部更新系数、`mu`/`sigma` 展示口径或其他 Glicko/TrueSkill 参数。社区/回放中偶尔看到新 bot 约为 600 的分数，只能作为平台观测，不能写成官方初始常量。实时 ladder 更像持续的在线技能评级更新；官方没有说它本身就是 Bradley–Terry，也不能用实时分数反推出 BT 参数。

官方额度应以 CLI 实时查询为准，而不是根据历史提交数推算：

```python
from tools.kaggle_cli import run_kaggle

print(run_kaggle("competitions", "submission-limits", "kaggriculture", "--json").stdout)
```

该命令返回 `numToday`、`numTotal` 和 `numAllowedNow` 等字段。额度是上限，且
提交后会滚动最近两个被跟踪的 submission；连续实验可能把稳定版本挤出 active 槽位。

`kaggle competitions submissions` 列出的 `date` 是 **UTC**，通常没有 `Z` 或时区后缀。
本机 Asia/Shanghai 为 UTC+8：CLI 时刻加 8 小时才是北京时间。把无后缀的 `06:59`
当成北京时间，会把等待窗口多算约 8 小时。页面截止同样是 UTC 口径：23:59 UTC
对应次日 07:59 北京时间（见上表）。记录 publicScore 时同时写下 CLI UTC 与换算后的
北京时间。

### 3.3 最终评测的特殊点

最终截止后不再允许新提交，但已有提交继续跑约两周，以降低估计不确定性，尤其是新 bot 的不确定性。之后，官方会基于这些 episodes 统一进行一次 Bradley-Terry tournament。Kaggle Staff 明确说明，此举是为了降低短期“hot streak”对最终结果的影响。

工程含义：不要只追求短期 leaderboard spike；应保存可复现版本，并评估对手分布上的稳定胜率。由于最后两版会进入最终评测，最后提交的版本管理非常关键。

### 3.4 评分机制的证据边界

可以确认的链条是：validation episode 只检查运行错误；通过后以默认 rating 加入相近 rating 的匹配池；后续 episode 按胜/负/平更新在线分数；截止后继续运行
并将 episode 统一放入 Bradley–Terry tournament。Bradley–Terry 是官方明确的
终评聚合模型，不等于已公开的实时 ladder 更新公式。当前没有公开接口提供完整
rating 历史、置信度或配对权重，因此只能用胜负、对手分层和 replay 做近似分析。

**官方 Evaluation 原文（2026-09-29T00:51:29Z 现读 `<https://www.kaggle.com/competitions/kaggriculture/overview/evaluation>`，页面渲染后逐字抄）：**

> "Each submission will play Episodes (games) against other bots on the ladder that have a similar skill rating. Over time, skill ratings will go up with wins
> or down with losses, and even out with ties. To reduce the number of bots playing and ensure high-quality matching, **only the latest 2 submissions are
> tracked. The latest 2 submissions are also used for final leaderboard evaluation.**"
>
> "Every bot submitted will continue to play episodes until the end of the competition, with **newer bots playing a much more frequent number of episodes**.
> **On the leaderboard, only your best-scoring bot will be shown**, but you can track the progress of all of your submissions on your Submissions page."
>
> "**The actual coin difference in a match does not affect the rating change—only the win, loss, or tie outcome matters.**"
>
> "At the submission deadline, additional submissions will be locked. Games will continue to run for approximately two weeks to continue to reduce
> uncertainty, especially for new agents. **A final Bradley-Terry tournament will be run on those episodes to produce the final leaderboard.**"

由此钉死三件此前只靠观测推断的事，和一条仍然留着的余地：

1. **队分口径＝两条里较强那条 bot**（"only your best-scoring bot will be shown"），不是两包合池。此前 §1 与台账里"取较大"的写法是观测，现在是官方语句。
2. ⇒ **把弱槽换成一支与强槽同水平的字节，对名次没有增量**（max 不变）；唯一能涨的动作是**放进一支严格强于当前最强 bot 的字节**。
   这条直接否掉了"用挑战者替掉 v53 本体槽位"这类安排的收益（`docs/RESEARCH.md` §4.43 的判定段已就地订正）。
3. **"新 bot 攒局快得多"**是官方说法，与我们实测的攒局衰减（前 4 小时 15-21 局/时、之后 2-7 局/时）同向。
4. **仍然留着的余地（2026-09-30 已缩窄一半）**：**公开榜的显示口径不再是留白**——现测（`docs/RESEARCH.md` §4.76，
   捕获 2026-09-30T01:42:53Z，全表 10,183 行）我方榜行 `Score 1585.1 / SubmissionCount 2`，恰等于槽内两条的较大值，
   而我们历史上 37 条更高的读数（最大 2,703.5）**一条都不显示**；全体队伍 9,266 队报 2、915 队报 1，只有 2 队超过 2
   ⇒ 公开榜就是"最近两条取较强"。仍然留白的是**终评那一次 BT 锦标赛怎么把两条 bot 的 episode 聚成队分**：
   Final Evaluation 那句只说"在这些 episode 上跑一次 BT 锦标赛"，没有重复"取较强 bot"，
   所以"终评按 bot 估分再取较大"仍是最有力、但非排他的读法。
   两种读法下的行动结论这次是一致的：弱槽不加分（max 读法）或加分很少（合池读法里换强一点也只是把负贡献变小），
   而**"金币差与评分变化无关、只看胜/负/平"**这条把目标从"每局多赚"明确改写成"**把薄负翻成胜**"。
   另记一条由这个口径直接否掉的动作：**把出槽的旧字节重新传上去并不能拿回它那个更高的榜分**——
   一次上传是一条新提交，它从零开始攒自己的评分，历史读数不会被继承。


具体 submission 分数、排名和 latest-two 状态属于动态观测，不在本文维护；实际操作前通过 CLI 查询，并将真实上传记录写入 `SUBMISSIONS.md`。

## 4. 世界、单位与资源

### 4.1 地图与土地

- 每名玩家拥有 10×10 的方形农场，分成四个 5×5 quadrant：`NW`、`NE`、`SW`、`SE`。
- 开局只解锁 `NW`；额外土地按固定顺序 `NE → SW → SE` 购买，不能自选象限。
- `BUY_LAND` 解锁新的 5×5 区块，三次扩张价格依次为 1,000、2,000、4,000。
- `tiles[y][x]` 是地图访问顺序。
- 未解锁格为字符串 `"LOCKED"`，空且已解锁格为 `None`。单位可以进入和穿过锁地，但所有 tile 操作在锁地为 no-op。
- 空格每日结束时有 0.005 概率生成杂草。

### 4.2 劳动力

- 主农夫永久存在；可用 `HIRE` 按天雇佣 farm hand。
- 当日连续雇更多 hand，价格按 `farmHandCostMult * fib(n)` 递增。默认倍率为 1，成本序列为 1、1、2、3、5、8、13、21……，每日重置。
- 主农夫与 hand 可以占据同一格。
- 每个 farmer/hand 每回合各执行一个动作；市场订单是另一个并行通道。
- hand 只为当天服务，因此雇佣策略必须以当天可完成的工作量衡量。新 hand 出现在仓库四个访问点，按占用数最少、再按 NWSE 破同分；主农夫每日从 `(4,4)` 开始，所以默认第一名 hand 出现在 `(5,4)`，即使 NE 尚未购买也不会被困。

### 4.3 作物与动物官方参数

| 对象 | 收获类型 | 成本 | 基准售价 | 首次产出 | 最大产出时间 | 后续产出 | 最大持有产量 | 动作成本 |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| Wheat | 一次性 | 10 | 25 | 2 天 | 4 天 | 无 | 6 | 1 |
| Carrot | 一次性 | 20 | 35 | 2 天 | 3 天 | 无 | 4 | 1 |
| Tomato | 持续 | 50 | 60 | 8 天 | 11 天 | 每天，共 4 次 | 4 | 1 |
| Strawberry | 持续 | 100 | 120 | 10 天 | 16 天 | 隔天，共 4 次 | 4 | 1 |
| Melon | 一次性 | 80 | 250 | 10 天 | 10 天达到 cap | 无 | 6 | 1 |
| Goose / Egg | 持续 | 300 | 50 | 4 天 | N/A | 每天 | 4 | 1 + 建 coop 1 |
| Cow / Milk | 持续 | 400 | 160 | 8 天 | N/A | 每两天 | 6 | 1 + 建 pasture 1 |
| Sheep / Wool | 持续 | 500 | 200 | 6 天 | N/A | 每三天 | 6 | 1 + 建 pasture 1 |
| Fertilizer | N/A | 100 | N/A | N/A | N/A | N/A | N/A | 1 |

注意：上表是 2026-08-06 复核后的官方口径。当前 “Yield / tile / day” 对 goose/cow/sheep 为 `1.00/0.50/0.33`，表示基础产出 `1 / interval`；不是含 CARE 的策略吞吐量。官方 environment（kaggriculture.py）每次计划产出的 base 恒为 1，CARE 在每日同时 fed+cared 时 bank `+1`，于下一次 fed 的计划产出整笔兑现并清零。

## 5. 动作协议

agent 返回一个字典，典型形式：

```python
{
    "farmer": ["PASS"],
    "hands": [],
    "market": []
}
```

### 5.1 单位动作

| 类别 | 动作 | 语义/约束 |
|---|---|---|
| 移动 | `NORTH/SOUTH/EAST/WEST` | 向对应方向移动一格 |
| 作物 | `PLANT <crop>` | 消耗已购种子；种子全局可供己方单位使用 |
| 作物 | `WATER` | 每天一次有效，同日重复为空操作 |
| 作物/动物 | `HARVEST` | 采收至当前单位背包；一次性作物采后移除 |
| 作物 | `FERTILIZE` | 未来 3 天提高有浇水日的收益 bonus |
| 动物 | `FEED` | 消耗 wheat，每天一次有效 |
| 动物 | `CARE` | 为下一次定期产出积累 bonus |
| 动物 | `COLLECT_FERTILIZER` | 收集动物产生的 1 个 fertilizer |
| 建设 | `BUILD_COOP` | 在空格建鹅舍 |
| 建设 | `BUILD_PASTURE` | 在空格建牛/羊牧场 |
| 放置 | `PLACE <item> [n]` | 在匹配结构上放动物，或在仓库邻格将物品放入仓库 |
| 清理 | `DIG` | 清除作物、杂草或空结构；有动物的结构为 no-op |
| 仓库 | `PICKUP <item> [n]` | 在仓库正交邻格，从仓库取到当前单位背包 |
| 仓库 | `DROP` | 在仓库正交邻格，将当前单位整个背包倒入仓库；溢出丢弃 |
| 其他 | `PASS` | 无动作，也是非法/缺省情况下应使用的安全动作 |

若同一回合多个单位尝试消耗不足的同类种子，官方示例说明会导致本次种植全部失败，因此动作规划必须预留资源并避免并发超卖。

种子占用独立 slot，不计入 shed 的 100 件非种子容量；所有己方 farmer/hand 都能直接使用己方种子。当前 wheel 未对单位背包设置容量检查，背包不是另一个 100 件仓库约束；`PICKUP` 永远不能取得种子，只有 `PLANT` 会直接消耗种子。`PLACE` 把动物放入匹配结构时忽略 `n`，一次只放一个动物。`PLACE` 向 shed 放货只移动可容纳部分，余量留在背包；`DROP` 和日终自动倒仓则丢弃溢出，三条路径不得混用。

### 5.2 市场动作

每回合最多处理 `maxMarketOrdersPerTurn=10` 个订单，超出部分静默丢弃。订单按列表顺序处理；双方订单逐单位并发推进：若双方首单都是 `SELL CARROT 10`，官方 environment先按当前价格各成交 1 个、市场库存增加 2，再重新定价并继续。订单顺序和对手订单因此都会影响结果。

1.32.7 只改变已审计源码中的稀缺侧价格：CARROT、TOMATO、EGG 在库存低于 `I0` 时使用 gain=8 的 hinge。关键锚点（1.32.6 -> 1.32.7）为 CARROT `P(I0-T): 42->70`、`P(I0-2T): 45->385`，TOMATO `P(I0-2T): 108->300`，EGG `P(I0-2T): 90->250`。所有高库存销售侧曲线逐项未变。

- `BUY_SEED <crop> <n>`：买种子；
- `BUY_ANIMAL <animal> <n>`：逐单位买入 shed，shed 已满时订单停止；之后仍需搬运并放置；
- `BUY_PRODUCT <item> <n>`：只有 wheat 和 fertilizer 可买；逐单位进入 shed，shed 已满时该订单停止；
- `SELL <item> <n>`：只从 shed 逐单位卖出；单位背包不可直接出售；
- `HIRE`：雇佣当日 hand；
- `BUY_LAND`：扩张土地。

## 6. 生长、照料与失败条件

- 植物每天需要浇水；动物每天需要 wheat 喂养。新种植物以 `consecutive_unwatered=1` 开始，因此 planting day 当天未浇水会在当晚直接变 weed，没有宽限期。
- 连续两天未浇水，植物在日终变成 `WEED`；连续两天未喂，动物逃跑且不可恢复。
- 同一天重复 `WATER` 或 `FEED` 无额外收益。
- 一次性作物在产量窗口中继续浇水可增加最终产量；持续产出作物/动物不是同一套逻辑。
- fertilizer 的官方说明：未来 3 天把“每日产量 bonus”翻倍，但只有当天也浇水时生效。
- 存活动物每个日终提供 1 个 fertilizer 库存；`COLLECT_FERTILIZER` 消耗当前库存，次日日终再刷新。
- 动物每次计划产出的 base 为 1。若当日同时 fed+cared，日终向 `pending_care_bonus` bank `+1`；下一次 fed 的计划产出加入全部 bank 后清零。连续 CARE 因而会跨产出间隔累积，但最终仍受 `max_held` 限制。
- 产物受对象自身 `max_held`/`yield_units` 上限限制，若不及时 harvest，可能浪费后续产出。
- 所有 farmer/hand 在日终会把背包自动倒入 shed，然后 hand 消失；仓库满时溢出直接丢弃，不能靠单位背包跨日绕过 100 件上限。
- 一次性作物从 `ceil(max_yield_day / 2)` 开始进入奖励窗口：窗口内每个浇水日增加 1 单位，施肥有效时增加 2 单位。
- ongoing 作物在计划产出日基础产量为 1；若当天同时已浇水且处于施肥期，产量为 2。
- 植物超过最大寿命后，`yield_units` 每隔一回合减少 1，降至 0 时变成 weed。一次性作物在 `max_yield_day` 后一天开始衰减；ongoing 作物在累计计划生产次数达到 `max_yield` 后一天开始衰减，是否已经 harvest 不影响生产次数和寿命计数。
- 因此 strawberry 按第 10/12/14/16 天共计划生产 4 次，达到 `max_yield=4` 后进入衰减；melon 的奖励窗口仍覆盖 age 6–12，但基础 1 加 age 6–10 五次浇水奖励已达到上限 6，age 11–12 不再增产；施肥时 age 8 即达到 cap。两者都是官方上限/寿命规则的直接结果。

## 7. 动态市场与城镇需求

市场不是固定价格表。市场有共享库存；玩家卖货提高库存并压低价格，城镇消费降低库存并支撑价格。双方都能看到当前 `market.inventory` 和 `market.prices`，因此可以适应对手行为，也可能互相冲击价格。

种子和动物供应无限且购买价固定；收获产品的卖价动态变化。所有产品和 fertilizer 的市场库存从 `I0=10,000` 开始。卖价按卖出前库存报价，买价按买入后库存报价，因此在市场无其他变化时，对同一物品立即买入再卖出净收益严格为 0。价格最低为 1；在价格已经为 1 时，卖出的单位仍会被收购，但不会继续加入市场库存，从而保留价格对后续买入的响应。

### 7.1 官方默认价格参数

所有资源默认 `I0=10,000`。官方价格解析式为：

```text
price(inv) = base + sign * amp * f(abs(inv - I0))
sign = +1 if inv < I0 else -1 if inv > I0 else 0
amp = target * base / f(T)
f in {linear, sq, sqrt, log, log10}
log(x) = ln(1 + x)
```

低库存与高库存两侧各自使用独立的 `f` 和 `target`；结果四舍五入到整数且下限为 1。`T` 表示单个 5×5 田块在 24 天内、最优浇水且不施肥时的产能；动物的 `T` 已预先按 70% 计入 wheat 喂养开销。这个解析式允许 `mechanics_model` 直接逐单位模拟批量销售的边际价格，无需对采样点拟合。

官方特别指出，base > 100 的 premium resources（strawberry、melon、milk、wool）使用 `above_target > 1`，轻微过剩就可能跌至 1，因此分批、捆绑和销售择时对它们比对主粮更重要。

以 strawberry 为例，`above_target=1.60` 表示高库存侧价格下降很快，但这只描述市场冲击，不能单独推出“不生产”或固定生产上限。生产价值还取决于实际 town absorption、对手流量、生命周期、动作与清算能力，策略结论应在 `MODELING.md` 中联立并通过闭环实验验证。

| 资源 | Base | T | 低库存函数/目标 | 高库存函数/目标 | P(I0-T) | P(I0+T) | P(I0+2T) |
|---|---:|---:|---|---|---:|---:|---:|
| Wheat | 25 | 400 | sqrt / 0.80 | log / 0.20 | 45 | 20 | 19 |
| Carrot | 35 | 450 | log / 0.20 | sqrt / 0.70 | 42 | 10 | 1 |
| Tomato | 60 | 200 | linear / 0.40 | sqrt / 0.60 | 84 | 24 | 9 |
| Strawberry | 120 | 100 | sqrt / 0.70 | linear / 1.60 | 204 | 1 | 1 |
| Melon | 250 | 300 | log / 0.20 | sq / 3.60 | 300 | 1 | 1 |
| Egg | 50 | 332 | linear / 0.40 | log / 0.20 | 70 | 40 | 39 |
| Milk | 160 | 122 | sqrt / 0.60 | linear / 1.60 | 256 | 1 | 1 |
| Wool | 200 | 105 | log / 0.20 | sq / 3.20 | 240 | 1 | 1 |
| Fertilizer | 100 | 200 | linear / 0.40 | linear / 0.40 | 140 | 60 | 20 |

episode 可用 `env.configuration["marketParams"]` 稀疏覆盖每个资源的 `base`、`I0`、`T`、函数和目标参数，但线上正式配置应以 episode observation/官方环境为准，不要假设自定义本地参数会出现在比赛中。

### 7.2 城镇商店

`townShopUnlockInterval=3` 明确规定首家商店在官方 environment `day == 3` 时解锁；之后每隔 3 天从全部商店中**有放回**随机抽取一个解锁（同一商店可重复出现，每个副本独立消费），新商店永久生效。日终 `_end_of_day` 先对两边空地 `_spawn_weeds`（每个 `None` 格消耗一次 `rng.random()`），再用**同一随机流** `rng.choice` 抽商店。因此对固定 episode seed **且空地轨迹相同**时可复现；策略改变空地数量，可能改变后续商店。seed 不暴露给 agent，因此只可用于本地 benchmark，线上不可提前知道未来顺序。配对种子仍有价值，分析必须记录实际 `town.unlocked_shops`。每 4 回合所有已解锁商店发生一次消费；一家普通 wheat 商店每天消耗 \(24/4=6\) 件，单品商店每次消费 2 件即每天 12 件。town center 每 **24** 回合（每天 1 次）消费除 fertilizer 外的每种产品，**固定每种 1 件，全程无阶梯增量**。day 边界仍应按 observation 的 0-based 字段和当前官方 environment微测确认。

| 商店 | 增加需求的商品 |
|---|---|
| Bakery | eggs, wheat |
| Pizza Shop | milk, tomatoes, wheat |
| Brunch Spot | eggs, wheat, strawberries |
| Yarn Store | wool（2×） |
| Ice Cream Shop | strawberries, milk, wheat |
| Pet Cafe | carrots（2×） |
| Smoothie Shop | strawberries, milk |
| Farmers Market | wheat, carrots, tomatoes, strawberries |

策略上应把 `town.unlocked_shops`、当前库存和当前价格作为销售时机输入，而不是只按固定日程清仓。

注：以上 town center（每 24 回合、固定每种 1 件）与商店（有放回抽取、上限 `MAX_SHOP_INSTANCES=8` 个副本）机制自 PR #1394「Kaggriculture town rebalance」起生效；历史 1.32.6 与当前审计的 1.32.7 在这部分源码逐字节一致。更旧版本为每 12 回合且第 10/20 天后 2×/4× 递增、商店不放回。

## 8. 回合结算顺序

官方给出的高层顺序为：

1. Action validation：验证动作合法性；
2. Player actions：记录并执行双方单位动作，视为同时发生；
3. Market actions：按双方订单队列推进；
4. Town buy actions：town center 与 shops 消耗库存；
5. Update observations：必要时执行 day refresh、market refresh、income update、farm update。

任何依赖“买入后同回合立即使用”“收获后同回合立即卖出”“价格刷新前后顺序”的策略，都必须写最小本地测试确认，不应仅凭自然语言推断。

## 9. Observation 数据结构

顶层 observation：

```python
{
    "player": int,             # 0 或 1
    "step": int,               # episode 当前回合，0-based，由框架提供
    "day": int,                # 0-based
    "hour": int,               # 当天内 0-based turn
    "remainingOverageTime": float,  # 初始 60 秒的整局额外超时储备
    "farms": [farm, farm],     # 双方公开状态
    "market": {
        "inventory": {"WHEAT": int, ...},
        "prices": {"WHEAT": int, ...},
    },
    "town": {"unlocked_shops": [...]},
    "private": {              # 只有本玩家可见
        "shed": {"WHEAT": int, "GOOSE": int, ...},
        "seeds": {"WHEAT": int, ...},
        "inventories": [farmer_inv, hand_inv, ...],
    },
}
```

公开 `farm`：

```python
{
    "money": float,
    "tiles": [[tile, ...], ...],
    "farmer": [x, y],
    "hands": [[x, y], ...],
    "unlocked_quadrants": ["NW", ...],
    "hires_today": int,
}
```

植物 tile 关键字段：`kind="PLANT"`、`crop`、`planted_day`、`watered_today`、`consecutive_unwatered`、`yield_units`、`max_lifespan_step`、`fertilized_until_day`。杂草是 `{"kind": "WEED"}`。

动物结构 tile 关键字段：`kind="COOP"|"PASTURE"`、`animal`、`placed_day`、`yield_units`、`fed_today`、`consecutive_unfed`、`cared_today`、`fertilizer_available`、`pending_care_bonus`。

重要的博弈信息边界：对手的余额、地图、位置、hand 和土地公开；对手的 shed、seeds 和 inventories 不公开。

## 10. 默认环境配置

| 参数 | 默认值 | 含义 |
|---|---:|---|
| `episodeSteps` | 720 | 总回合数 |
| `actTimeout` | 1 | 单回合 agent 动作超时（秒） |
| `boardSize` | 10 | 农场边长 |
| `startingMoney` | 3000 | 开局资金 |
| `maxMarketOrdersPerTurn` | 10 | 每人每回合最大市场订单数 |
| `turnsPerDay` | 24 | 每天回合数 |
| `shedCapacity` | 100 | 仓库非种子物品容量 |
| `weedSpawnChance` | 0.005 | 日终空地生杂草概率 |
| `townShopUnlockInterval` | 3 | 商店解锁间隔（天） |
| `townShopSellInterval` | 4 | 商店消费间隔（回合） |
| `townCenterSellInterval` | 24 | town center 消费间隔（回合），默认每天 1 次、固定每种 1 件 |
| `seed` | null | 可选确定性 episode seed；读取后从配置清除，不暴露给 agent |
| `farmHandCostMult` | 1 | Fibonacci 雇工成本序列的倍率 |
| `marketParams` | `{}` | 按资源稀疏覆盖市场曲线；缺失值继承 `MARKET_PARAMS` |

`remainingOverageTime=60` 位于 observation schema 而不是 configuration 表中：agent 在超过单回合 `actTimeout` 后会消耗整局 overage 储备。实现应监控该字段，并避免把 60 秒误当成每回合可用时间。

## 11. 正式比赛规则摘要

本节来自登录并接受条款后可见的正式 Rules 页。它不是法律意见；需要参赛、组队、发布代码或申领奖金时，应以 Kaggle 当前 Rules 原文为准。

### 11.1 身份、团队与提交

- 禁止使用多个 Kaggle 账户报名或提交。
- 每队最多 5 人；允许在 Team Merger Deadline 前合并。
- 合并后全队累计 submission 数不能超过“每日限额 × 比赛已运行天数”。
- 通用 Rules 写有“每队每天最多 5 次 submission，可选择最多 2 个 Final Submissions；未手动选择时 Kaggle 可自动选择”。但本赛 Evaluation 明确说明只有最近 2 次提交被跟踪并用于最终评测，因此实际操作应以 Evaluation 的 latest-2 机制为准，不应假设可以任意指定更早版本。若截止前页面口径发生变化，应再次以 Evaluation 页面和 Kaggle Staff 说明核验。
- Simulation competition 没有传统意义上的 Private Leaderboard；排名由 episode 表现按 Evaluation 页面说明聚合。
- episode replay（包括 agent 的动作）可能公开并可下载，因此不能把策略保密建立在动作不可见之上。

### 11.2 数据与外部资源

- Competition Data 可用于商业或非商业目的、参赛、Kaggle 论坛、学术研究和教育。
- 参赛者必须采取合理措施，防止未接受规则的人访问 Competition Data；不能向未参赛方传输、复制、发布、再分发或提供受规则约束的数据。
- 允许使用外部数据、预训练模型、LLM 和工具，但必须免费公开且对所有参赛者同等可得，或满足主办方的“Reasonableness”标准：成本低、地域和获取限制合理，不能实质排除其他参赛者。
- 允许使用 AML/AutoML 工具，但参赛者必须拥有足以遵守比赛规则的授权。

### 11.3 线上 agent 的封闭性

正式规则的 `NO INGRESS OR EGRESS` 非常关键：episode 评测期间，submission 不得从 Submission 和 Environment 之外拉取或使用任何信息，也不得向外发送任何信息。因此：

- 线上推理不能访问网络 API、远程模型、云数据库、时间服务或外部状态；
- 所需代码、参数、静态数据和模型权重必须随 submission 打包；
- 不应设计跨 episode 的外部记忆、遥测、回传或协作通道；
- 外部数据/模型“可用于开发”不等于线上可以动态调用其服务。

### 11.4 获奖复现义务

- 潜在获奖者需提供可复现的方法说明，可能包括架构、预处理、损失、训练细节、超参数、完整代码仓库和详细运行说明。
- Sponsor 可要求通过录制电话或 panel 讨论结果，并要求签署资格、免责声明和税务文件。
- 团队奖金默认在合格成员间平均分配，除非全队一致同意其他方案并在发奖前通知 Kaggle。

### 11.5 其他重要条款

- Competition Sponsor 是 Google LLC；争议默认适用 California law，并由 Santa Clara County 的州或联邦法院管辖。
- 外部单位的员工等可能允许参赛，但可能没有获奖资格；一般资格还受年龄、居住地、制裁和当地法律限制。
- 潜在获奖者必须及时响应通知、完成资格与合规审查；不响应、作弊或破坏比赛可导致取消资格。
- 奖金税费由获奖者承担。

## 12. 2026-08-06 机制勘误与剩余版本风险

2026-08-04 更新后的官方 README/AGENTS 与 upstream 官方 environment已经收敛。以下不再作为竞争假设：

1. 动物计划产出 base 恒为 1；每日同时 fed+cared 时 `pending_care_bonus += 1`，在下一次 fed 的计划产出兑现。
2. 所有产品（包括 fertilizer）均可 `SELL`；`SELL` 只从 shed 取货。
3. `DIG` 可清作物、weed 和空结构，对仍有动物的结构为 no-op。
4. planting day 从 `consecutive_unwatered=1` 开始，当天不浇水会在当晚变 weed。
5. 动物 `Yield / tile / day` 为 `1/interval`，即 goose/cow/sheep 的 `1.00/0.50/0.33`；不包含 CARE bonus。
6. Shed 四个访问点固定为 `(4,4)`、`(5,4)`、`(4,5)`、`(5,5)`。
7. 锁地可通行，tile 操作为 no-op；额外土地顺序固定为 `NE → SW → SE`。
8. 官方 environment接受 `DROP`；其溢出会丢弃。`PLACE` 只移动可容纳部分，余量留在背包。
9. `HARVEST` 一次取走 tile 当前全部 `yield_units`。
10. `BUY_PRODUCT` 与 `BUY_ANIMAL` 逐单位进入 shed；shed 满时对应订单停止。

上述机制已绑定到当前 PyPI wheel `1.32.7` 及其源码哈希，历史 1.32.6 只用于复现旧证据，详见 `MODELING.md` B.3。线上 replay 已观察 `module_version=1.32.7`，但版本号不等于精确源码哈希证明；每次 submission 的实际后端构建仍须由 replay/log 证据确认。Notebook UI 与 CLI submission artifact 的差异也仍需通过空目录打包冒烟确认。

商店解锁在官方 environment内部对固定 seed **且空地轨迹相同**时可复现；杂草生成与商店抽取共用日终 RNG（pin 1.32.7，`kaggriculture.py` `_end_of_day`）。seed 从 configuration 读取后被清除，不暴露给 agent。因此可用于本地 deterministic benchmark，不能让线上 agent 预知未来商店；在线仍只能依据已经公开的 `town.unlocked_shops` 更新计划。

## 13. 数据、公开代码与社区资源

### 13.1 Competition Data

Competition Data 提供赛事说明文件；文件集合与大小应在使用时重新查询并记录哈希，不能把页面快照当作长期版本标识。当前仓库基线使用：

- `AGENTS.md`
- `README.md`

登录并接受规则后已读取两份正文。`README.md` 是完整游戏规则、价格函数、城镇需求和结算顺序；`AGENTS.md` 是面向 agent 作者的入门规范，明确了 observation/action 协议、本地测试、CLI、打包、回放与日志流程。本文第 4 至第 10 节已吸收其关键内容。

```python
from tools.kaggle_cli import run_kaggle

print(run_kaggle("competitions", "download", "kaggriculture", "-p", "kaggriculture-data").stdout)
```

### 13.2 官方与社区公开资源

官方 Getting Started notebook 负责演示接口，不代表竞争基线。Competition Code 包含完整 agent、评测工具、方法演示和派生包装；当前清单与版本由捕获索引维护，不能把旧作者名单当作当前候选集合。Discussion 中的评测和算法说法只作为带来源的假设，除非已由官方规则或可复核测试支持。

标题中的分数、排名和“top”均为作者声明或动态观测，不是质量认证。使用前固定 owner/slug、可取得的 kernel/version ID、捕获时间与源码/载荷哈希。机制归因使用冻结 mechanism control；是否值得替换线上方案使用现查 latest-two 的 promotion control，并加入多样可执行考官，具体合同见 `TESTING.md §1.2`。根 production 或旧回归考官不能自动替代在槽对照。

所有 Kaggle CLI 调用优先通过 `tools/kaggle_cli.py` 的 `run_kaggle()`；不在 shell 手写 `NO_PROXY` 或绕过封装。该模块既可 `import` 也可当转发器用（`python tools/kaggle_cli.py competitions submissions kaggriculture --csv`），但**必须先 `import` 侧确认存在 `main()`**：2026-09-22 之前它没有入口点，转发一条查询会静默返回空输出，而空输出与"查无结果"不可分辨。当前列表可用以下查询重新发现，并为输出记录准确捕获时间和命令：

```python
from tools.kaggle_cli import run_kaggle

print(run_kaggle("kernels", "list", "--competition", "kaggriculture",
                 "--search", "kaggriculture", "--sort-by", "dateRun", "--csv").stdout)
print(run_kaggle("competitions", "topics", "list", "kaggriculture", "--format", "json").stdout)
# 官方每日公开局数据集：清单只有 manifest.csv（日期、当日局数、当日字节、当日双方平均评分）。
print(run_kaggle("datasets", "files", "kaggle/kaggriculture-episodes-index", "--csv").stdout)
# 某一天的逐局列表带 name/size/creationDate，是"哪个 episode id 属于哪一天"的唯一公开来源；
# --page-size 上限 200，翻页要回传 --page-token。
print(run_kaggle("datasets", "files", "kaggle/kaggriculture-episodes-2026-09-26",
                 "--csv", "--page-size", "200").stdout)
# 下载单个文件用 `-p`（目录）与 `-f`（文件名）。`-d` 不是有效参数，`-w` 的含义是
# "下到当前工作目录"而不是"覆盖"，且不带 `--unzip` 时 `datasets download` 会落一个整包 zip。
# 2026-09-27 实测踩过这三处，记录以免重复。
```

每日数据集的**构造口径**由官方说明（论坛 731215，Kaggle staff）给出：当日所有局按"两个参赛 agent 当时的平均评分"排序，然后**截断到 20 GB**。因此 `top_avg_score`／`median_avg_score` 是**选手评分**而不是局内金币，且每日局数由体积决定（实测 59 天里 58 天 ≥ 19.9 GiB，单局平均体积 15.8 MB → 37.2 MB 使局数从 864 掉到 596）。把这两条当作"日期不是免费质量轴"的依据使用，不要当作强度证据。

不要盲目复制公开 notebook。其 score 是动态匹配结果，且可能依赖当时对手池；应抽取机制、做消融，并在本地对多种 opponent/seed 评测。

## 14. 本地运行、打包与提交

### 14.1 本地环境

```bash
python tools/bootstrap_env.py
./.venv/bin/python tools/verify_engine.py --expect current
```

当前官方 agent 规范支持三种 Kaggle CLI 鉴权方式：将 API token 保存到 `~/.kaggle/access_token`（Unix 下可执行 `chmod 600 ~/.kaggle/access_token`）、运行 `kaggle auth login`，或设置 `KAGGLE_API_TOKEN` 环境变量。Windows 不使用 `chmod`，应采用等价的用户私有文件权限；token 不得写入日志、提交包或公开 notebook。已有登录会话优先复用，不读取凭据内容。竞赛页面正文可通过 `run_kaggle("competitions", "pages", "kaggriculture", "--content")` 查询，具体命令以当前 CLI 版本的 `--help` 为准。

```python
from kaggle_environments import make

env = make("kaggriculture", configuration={"episodeSteps": 720}, debug=True)
env.run([my_agent, "random"])  # 也可写成 env.run(["main.py", "random"])

for i, state in enumerate(env.steps[-1]):
    print(i, state.reward, state.status)
```

内置对手名称：`pass`、`random`、`starter`。`env.run()` 可直接接收函数对象，也可接收 `.py` 路径。可用 `env.toJSON()` 保存 replay，并用 `env.render(mode="ipython", ...)` 可视化。需要脚本化拉取对局时，可使用 `kaggle competitions episodes <SUBMISSION_ID> -v` 输出 CSV 形式的详细结果。

官方仓库还提供 `kaggriculture_beginner` 简化环境，适合先跑通 agent 接口、脚手架和 CI：5×5 农场、启动资金 150、固定价格，无动物、town、warehouse/inventory、farm hand 或土地扩张；只有买种子和作物移动/种植/浇水/采收，采收成功后按固定价立即自动卖出。它同样默认 720 回合、`actTimeout=1`、`remainingOverageTime=60`，但不能替代正式环境的策略评估。

```python
beginner = make("kaggriculture_beginner", configuration={"episodeSteps": 200})
beginner.run([my_agent, "random"])
```

### 14.2 submission 契约

- submission 根目录必须有 `main.py`；
- 本仓入口暴露名为 `agent` 的函数；pin 后 Kaggle loader 实际选取模块最后绑定的 callable 并按参数数截参，因此还必须通过 `TESTING.md` 的 `SUB-001` loader 检查，不能只按函数名导入验证；
- 单文件可以直接提交 `main.py`；
- 多文件需打成 `tar.gz`，并确保 `main.py` 位于压缩包根目录；
- 线上文件位于 `/kaggle_simulations/agent/`，相对导入必须按此设计；
- submission 最大 100 MiB；资源约为 8 GiB HDD、6.5 GiB RAM、1.6 vCPU。
- 最终截止前不要用未经充分本地验证和线上回放检查的实验版本覆盖最近两个 submission 槽位；Evaluation 明确说明 latest 2 会被跟踪并用于最终评测。最后两次提交前应保留一版冻结 incumbent，避免两个槽位同时变成未经验证的 challenger。

以下只展示 CLI 语法，不构成上传授权；先完成 `SUBMIT_CHECKLIST.md`，默认 production 用 `tools/package.py` 构建，隔离候选须审计其实际上传包。

```python
from tools.kaggle_cli import run_kaggle

result = run_kaggle("competitions", "submit", "kaggriculture",
                    "-f", "submission.tar.gz", "-m", "reviewed candidate")
print(result.stdout)
```

常用诊断命令：

```python
from tools.kaggle_cli import run_kaggle

print(run_kaggle("competitions", "submissions", "kaggriculture", "--csv").stdout)
print(run_kaggle("competitions", "episodes", "<SUBMISSION_ID>", "--csv").stdout)
print(run_kaggle("competitions", "leaderboard", "kaggriculture", "-s").stdout)
```

回放下载与日志查询优先使用 `REPLAY_GOVERNANCE.md` 的同步/审计工具，以保留目录、来源、哈希和容量护栏。

提交前必须先在网页点击 `Join Competition` 接受规则；报名截止后不能再接受规则进入比赛。

## 15. 工程与评测边界

官方资料规定 observation/action、运行约束、本地测试和打包接口，但不规定本仓的模块拆分、晋级统计或研究流程。早期版本在此列出的 `state_parser`、planner、routing、economy、opponent、safety 和 simulation harness 是 Codex 的工程建议，不是官方要求；当前实现契约由 `BLUEPRINT.md` 管理，验证和发布协议由 `TESTING.md` 与 `SUBMIT_CHECKLIST.md` 管理。

## 16. 尚未核实与下一步

登录授权已经确认 Rules 页和 Competition Data 正文。以下动态信息或实现行为仍未核实：

- Daily Top Episodes Dataset 的字段；
- Rules 中通用资格限制对当前参赛者个人情况的适用性；
- Kaggle 线上 replay 已观察 `module_version=1.32.7`，但线上评测后端是否与本地审计的 1.32.7 源码哈希完全相同仍需通过 submission replay 与日志验证；不得从版本字符串单独推出字节级等价。
- 页面文档、下载 kit、本地 PyPI wheel 和线上评测后端是否完全同版本。

环境或官方资料更新时，应重新下载 kit、记录版本与哈希、重验受影响 capability，并由 `BLUEPRINT.md` 的依赖关系确定需要重建的账本和策略组件。

## 17. 来源

官方页面：

- <https://www.kaggle.com/competitions/kaggriculture/overview/description>
- <https://www.kaggle.com/competitions/kaggriculture/overview/timeline>
- <https://www.kaggle.com/competitions/kaggriculture/overview/evaluation>
- <https://www.kaggle.com/competitions/kaggriculture/overview/prizes>
- <https://www.kaggle.com/competitions/kaggriculture/overview/how-to-play>
- <https://www.kaggle.com/competitions/kaggriculture/overview/getting-started-test-locally-submit>
- <https://www.kaggle.com/competitions/kaggriculture/overview/quick-start-agent>
- <https://www.kaggle.com/competitions/kaggriculture/overview/frequently-asked-questions>
- <https://www.kaggle.com/competitions/kaggriculture/data>
- <https://www.kaggle.com/competitions/kaggriculture/code>
- <https://www.kaggle.com/competitions/kaggriculture/discussion?sort=hotness>
- <https://www.kaggle.com/competitions/kaggriculture/leaderboard>
- <https://www.kaggle.com/competitions/kaggriculture/rules>
- <https://github.com/Kaggle/kaggle-environments/blob/master/kaggle_environments/envs/kaggriculture/kaggriculture.json>
- <https://github.com/Kaggle/kaggle-environments/blob/master/kaggle_environments/envs/kaggriculture/README.md>
- <https://github.com/Kaggle/kaggle-environments/blob/master/kaggle_environments/envs/kaggriculture/AGENTS.md>
- <https://github.com/Kaggle/kaggle-environments/blob/master/kaggle_environments/envs/kaggriculture_beginner/README.md>
- <https://github.com/Kaggle/kaggle-environments/pull/1381>

Kaggle Staff / 社区补充：

- 最终评测官方说明：<https://www.kaggle.com/competitions/kaggriculture/discussion/731587>
- 文档与官方 environment差异讨论（社区报告，Staff 正在调查）：<https://www.kaggle.com/competitions/kaggriculture/discussion/732450>

引用格式：Bovard Doerschuk-Tiberi, Domino Weir, and María Cruz. *Kaggriculture*. Kaggle, 2026. <https://kaggle.com/competitions/kaggriculture>.
