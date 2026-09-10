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

### 2026-09-06 手动下载补充审计

本地登记时间 `2026-09-06T07:43:01Z`（不是浏览器下载时间）。用户提供此前失败的四个原始 notebook，并补充同作者的 `destbreso/x-ray-your-agent`。五份文件均可解析为 nbformat 4，原始字节保留在 ignored `.research/open_source/<owner>__<slug>/`；静态代码单元提取到其下 `extracted/<notebook-sha256>/cells.txt`。未执行第三方 notebook、安装依赖或运行其评估。以下 owner/slug 来自用户给定页面和文件名映射，页面版本、更新时间与完整许可证仍待页面核验；papermill 的运行时间不能代替页面更新时间。

| 来源（Kaggle owner/slug） | 原始 ipynb SHA-256 |
|---|---|
| `destbreso/97-predictable-extracting-decision-trees` | `1828304ca3883006402ab82adec5d6da0a15a096c77fbb31bf1a4405ced94a6e` |
| `paiky1995/inside-the-kaggriculture-market-machine` | `ceed330ba7da3cbf16ee9a90fad08a69b9188e456cd8be0ad917dd1fa6be19de` |
| `thomastschinkel/kaggriculture-public-state-router-74-5-win-rate` | `10fdff92519130f3224a1e252725e374fca8c2e4abcc2add787a4106ea8d8803` |
| `prvsiyan/where-the-wheat-remembers-tomorrow-kaggriculture` | `e1e2d32103f31993ce3bce732a33d140e943541ad065e98c4084bb9df97997f1` |
| `destbreso/x-ray-your-agent` | `fcab9f5bf5d83fd6ec5b4becb8cf2883ba78ff189c99fc5d93a48305398b1ec1` |

登记命令为 `python tools/audit_open_source.py --local`（可用 `--source <owner>/<slug>` 限定）。它不伪造浏览器下载命令，保留 notebook metadata，使用明确的本地登记时间。旧版工具单来源重跑曾覆盖其他来源的 manifest；被覆盖的原始失败日志无法从当前 manifest 恢复，早期“失败证据完整保留”的表述撤回。旧条目中由本地重建写入的 API 命令和时间也不能当作真实抓取日志；以 `kind=local_notebook_inventory` 新记录及原始文件哈希为准。工具现将旧 manifest 按内容哈希备份，追加新记录，API 新下载使用独立时间目录。

| 来源 | 静态源码/文本实际内容 | 本地对应与边界 |
|---|---|---|
| Decision Trees | 分支点提取、可见特征 decision stump、置换检验和 leave-one-out；上述登记版本声称 123/126 个留出分支预测正确 | 映射 replay fingerprint / `OPP-01`。不是环境或全部动作的 97% 可预测率；不是策略胜率，不能直接产生反事实 oracle |
| X-ray | PLAN/WHOLE 动作一致性、日级 barcode、按商店 world 分组、经济/行动分布、分支诊断；含在线 replay 获取代码 | 映射离线 replay catalog 工具。必须替换为本地审计输入；其 crater 损失是数量乘价差的一阶相关性估计，不是因果收益 |
| Market Machine | `price_at`、`sell_series`、价格跌至 floor 的量与需求恢复；`market_aware_sell` 按边际单价阈值限制数量 | 映射 `ledger` / `market_planner`。示例在线导入引擎并有 fallback 参数，不直接复制；缺现金缺口、饲料储备、容量、终局约束及对手成交后的调整 |
| Public State Router | `_switch_ok` 比较全部历史动作前缀；`future_sells` 后缀销售表；同回合 DROP/PLACE 入库预估、卖单数量夹紧、余货清理和杂草修复 | 映射 intent / `market_planner` / `safety_layer`。前缀相同不能保证经过在线修复后的实际状态完全相同；原 notebook 胜率图为内嵌数字，没有随 notebook 提供完整基准原始局 |
| Wheat | 文本说明固定公开轨迹的开局从 buy 53 / sell 48 改成 buy 45 / sell 40；嵌入 Base64 agent，执行单元会物化、exec 和打包 | 更接近开局资金/共享市场扰动，而非通用跨日记忆。尚未解码审计 payload；本轮不执行，也不认定其模拟大样本等价于精确引擎验证 |

同次静态复核：Adaptive Farm 也采用 C++ tape、step 360 路由和 72-turn budget guard，与 Apex 属同类结构，不能按标题算作独立自适应算法证据。800 paired 文本报告市场预测更准但替换路由后结果下降；完整 runner、市场模型和逐局结果在附属 dataset，当前 notebook 不足以复现。它支持将“价格拟合准确度”和“闭环晋级”分开验收，不能证明市场路线整体无效。

许可证结论：Apex/Adaptive 的部分 C++ 单元可见 Apache-2.0 SPDX，800 paired 引用的上游 router 声称 Apache-2.0；这些都不自动覆盖整个 notebook、嵌入轨迹或附属数据。五份手动下载源完整授权未核验，当前只允许静态研究，生产移植仍须逐来源完成许可证与来源审计。

本地实现的主要优势是可验证性：引擎 1.32.7 已 pin，生产是根 `main.py` 的 King 72 步块加市场近邻，`ledger` 统一经济推导仍服务 legacy Hungarian，回放 catalog 对 raw、哈希和派生指标 fail-closed。Hungarian 路由是 `legacy_main.py` 入口，不是默认提交包。本地提取物可位于 gitignored `.research/open_source/extracted_agents/`；各行是否存在及哈希是否匹配须由货架审计确认。

本地实现的主要短板是 King 不是统一最优规划器；上层决策与开源 notebook 的作者胜率都不能代替 EVAL-01 闭环。大量历史实验模块是有意保留的离线证据，不应仅因文件名含 `e6`、`q56`、`v2` 等标识而删除。

seed 0 vs PASS 上 G0 与 Tschinkel 相同的货架行（`oss-farming-score` / `oss-y3uanm-v4-impact` / `oss-tetsutani-shape-the-shop`）不是独立族外对照。G0 与 King 相同的公开 King 提取物同理。

### 2026-09-09 四盘 shop-state 磁带（追加，不覆盖上文）

本地登记 `2026-09-09T07:17:36Z`（`python tools/audit_open_source.py --local`）。机器指纹在 `replay_catalog/references/oss-families.json`，`family_id=tape-shopforge-yarn144-egg648`。原始 ipynb 在 ignored `.research/open_source/<owner>__<slug>/`，未执行 notebook 单元。

| 来源（Kaggle owner/slug） | 原始 ipynb SHA-256 | overlay |
|---|---|---|
| `flexonafft/kaggriculture-farm-signal-engine` | `973fa79b75627c964ae3c70469b58218b99b977a49391eeeafecf397dce15ce2` | `none`（四文件包整步回放） |
| `aurax7/kaggriculture-reactive-router` | `a2a329405ea8d1ae2fd0b5170adc1a6e4e175a0d587a9f9a75630fbe849747e8` | `repair`（工人对齐、除草、提前卖、步 718 清仓） |

两条 notebook 的四条 719 步磁带哈希相同。切点是步 144 纱店是否解锁、步 648 鸡蛋库存是否 ≤ 9888。第一笔 `BUY_LAND` 为第 6 日 6 时、第 150 步；开局步 1 为 5 次雇工 + 牛 2 羊 2，随后买瓜种。这不是 Tschinkel（226/360/433）、不是 King 72 步块（麦 30/25、买地 151）、不是 Apex C++ `tape.inc` 第 360 步决策，也不是 SpaTaro 那种按对局从第 2–4 步就分叉的走路。许可证未核验，禁止生产复制、拼接或上传。匹配该 `family_id` 不等于打赢 Otter 或 SpaTaro。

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
| 宏观决策 | 分段 tape/路线选择 | 生产 King：72 步块 + 市场近邻；legacy Hungarian 仍是 `planner_day` 多层条件 | 下一张行为卡从 opponent shelf 扫 G0 不同的对手，对照买 30 |
| 现金流 | segment budget guard | ledger 有推导，King 热路径不读 ledger 文件 | 复用 ledger 建立只读 feasibility guard 仍是 legacy/研究层 |
| 销售时机 | 训练/规则预测卖出窗口 | King 市场近邻；Hungarian 市场层多为 OFF | 先做 open-loop measurement，禁止直接以 replay 相关性宣称胜率 |
| 执行与移动 | 固定动作或 BFS/Hungarian | 生产是 King tape；Hungarian + safety 是 legacy | 不得把 Hungarian 测试冒充生产 canary |
| 评估 | 大量 paired games | 逐局 W/D/L + seed 聚类 Wilson；历史 verdict 按当时口径 | 保留 fail-closed 审计和最新两版治理 |

## 代码卫生边界

已确认不应删除：`e6_consumer`、`market_impact`、`meta_controller`、`opening_book` 等按 feature flag 延迟加载或被测试/离线工具引用；`l0_starter` 是显式测试入口；`ledger` 和 `replay_catalog` 是证据源。实验编号和 P0/P1/P2 严重级别属于治理标识，不按普通命名问题处理。

可继续清理的低风险对象：只被离线调试脚本引用的临时工具、重复的历史生成脚手架、以及没有任何 import/test/catalog 引用的缓存文件。每项删除前必须用 `rg` 和 `git grep` 证明引用为空，并运行完整测试和 package audit；不得删除带 provenance 的结果文件。

## 下一步研究接口

下一张研究卡应围绕“日级 intent + 可行性 guard + 销售时机观测”定义输入、输出、预算和 disjoint seeds。它通过 `planner_day` 产生意图，由现有 `scheduler_turn`、`market_planner` 和 `safety_layer` 执行；在获得 paired gate 前不得开启生产 flag 或上传。

### 2026-09-09 公开 notebook 快照指针

`captured_at` **2026-09-09T15:40:24Z** 的 kernel 列表在 wheat worktree
`.research/open_source/kernels_list_20260909T154024Z.json`（461 份，未穷尽）。
可加载提取物进 `replay_catalog/opponent_shelf.json` 的 `research_untracked` 行，
不把作者本地胜率写成机制证明。克隆折叠：Shop Router 0909 / 0908 / Seven-Turn /
Farming Score `1dc166ae` / Ahmed v27 近克隆各一条 canonical。C++ tape（Apex /
Adaptive Farm）与分析本不是 IsolatedFileAgent。许可证仍为 `UNVERIFIED`。

### 2026-09-10 oss-families 指针

家族指纹在 `replay_catalog/references/oss-families.json`（`kind=oss_family_fingerprint`）。
本地提取物不是 Git 资产；不得把其他 worktree 路径写进契约。
G0 与 Tschinkel 相同的行不得当独立族外对照。
