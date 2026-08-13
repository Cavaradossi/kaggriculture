# 联合 Challenger 产品级复盘分解与 Cohort 再推断（8eba2a2 反证之后）

> 撰写：2026-08-13 接管时；基线 `git HEAD = 970a8b4`（cohort 销售 challenger 已拒，WORSE）。
> 配套：基座三件套；漂移登记 `BLUEPRINT §16`；上一门禁 `TAKEOVER_REVIEW.md §8`。
> 目的：按用户指令，**按产品拆解 replay**（生产量/销量/期末库存/实际售价/第二块新增土地边际现金流），并以分解结论**重新推断 cohort 的品种、数量与时点**。

## 0. 方法

新增工具 `tools/cohort_decompose.py`：用 `kaggle_environments` 复现指定对局（可 `--load` 已存 replay），逐 seat、逐 product 汇总：

- `gross_production`（库存流量法，避免终端清算清零快照）
- `sold_qty` / `sold_cash` / `avg_realized_price` / `price_ratio`（= 实际价 / `lib/prices.py` 基准价）
- `peak_inventory` / `ending_inventory`
- 土地事件（监测 `unlocked_quadrants` 增长推导 `BUY_LAND`，因为 `BUY_LAND` action 不带 quadrant 参数）
- 第二块新增土地（SW）边际现金流粗估（`second_land_estimate`）

证据（已落盘 `replay_catalog/references/`）：

| 文件 | 对局 | 备注 |
|---|---|---|
| `cohort-decompose-seed8.json` | p0=main.py(staged ON) vs p1=champion | 最差 margin 种子之一 |
| `cohort-decompose-seed6.json` | p0=main.py(staged ON) vs p1=champion | 次差 margin 种子 |
| `cohort-decompose-seed8-cap1.json` | p0=main.py(staged OFF) vs p1=champion | cap1 控制组（对照） |

## 1. 核心发现

### 1.1 Challenger 是 champion 的「行为孪生」——销售/种植护栏在镜像对手面前失效

种子 6 与 8（staged ON vs champion）：双方逐 product 的 生产/销量/实际售价比率 在噪声内几乎一致。例：seed8 MELON 双方均 `prod≈120, sold≈111, ratio≈0.32`；STRAWBERRY 双方均 `ratio≈1.79–1.80`。`8eba2a2` 的「逐日 cohort 销售节流 + 对手/市场条件化销售」护栏是**基于价格/吸收阈值**的——当对手是镜像（同样 glut MELON、同样在低价比抛售）时，这些护栏几乎不触发，故不改变生产计划，也转化不出对 champion 的相对优势。

> 这与 `970a8b4` 的结论一致：销售节流改善了绝对余额下界，但没有把新增土地产能转化为相对优势。**下一步不应继续微调价格和吸收阈值。**

### 1.2 价值泄漏签名：MELON / WOOL / FERTILIZER 系统性过剩

两个座位、所有种子一致：

| 产品 | 实际售价比 (price_ratio) | 判定 |
|---|---|---|
| MELON | **0.29–0.32** | 严重过剩（基准 250，实收 ~80） |
| WOOL | **0.20–0.35** | 严重过剩 |
| FERTILIZER | **0.56–0.58** | 过剩 |
| CARROT | 1.13–1.17 | 高边际、供给不足 |
| TOMATO | 1.20–1.25 | 高边际、供给不足 |
| MILK | 1.32–1.56 | 高边际、供给不足 |
| WHEAT | 1.67–1.80 | 高边际、供给不足 |
| STRAWBERRY | **1.79–2.24** | 极高边际、明显供给不足 |

MELON 在 NW+NE 合计 ~18 块 tile 全部以 0.3× 基准抛售（~8.8k 现金），而同一批 tile 若种 STRAWBERRY（当前 1.79–2.24×）单位产值高数倍。

### 1.3 第二块新增土地（SW）在实战中是价值中性偏负

对照最关键的一栏：

- **3 象限（staged ON，双方扩到 NE+SW）**：seed8 双方 86–87k；seed6 双方 83–92k。
- **2 象限（cap1 控制组，双方仅 NE）**：seed8 双方 **98–99k**。

即「多买一块 SW 地」在实战中使总回报**下降**约 10k。原因：SW 本身作物组合（STRAWBERRY 8 / TOMATO 10）是好的，但扩张后 NE 象限 MELON 从 3→6，且全局 MELON 过剩加深（price_ratio 0.60→0.32），**单位售价被稀释，新增土地产能没有转化为相对优势，反而摊薄了单价**。

> 这与 `BLUEPRINT §16.6` 复核结论一致：扩地本身对精英对手中性偏负，须补齐 cohort/维护预算/运行时 cap1 fallback 等组件才可能转盈。本轮分解进一步把「哪个组件」定位到 **MELON 种植份额**。

### 1.4 疑似 cap1 回归（待多种子确认门禁）

cap1 控制组 seed8：当前 `main.py`（staged OFF）仅扩到 NE（2 象限），得分 98405 vs champion 99463（−1058）。提示当前生产态 cap1 的扩地逻辑可能已弱于 champion 的 `af14b0f` 版本。已另起 `cap1_vs_champion_baseline.json` 多种子门禁确认；若系统性落后，则「提交当前 main.py」本身即劣于 champion，必须先在门禁上打赢 champion 才允许提交。

## 2. Cohort 再推断（品种 / 数量 / 时点）

基于 1.1–1.3，重新推断 cohort：

- **品种**：砍掉 MELON 过剩份额，转向 STRAWBERRY / WHEAT / TOMATO / CARROT（均在高边际区间且有余量）。MELON 仍保留少量（feed 之外纯现金作物，但应只占「剩余 tile」）。
- **数量（tile 数）**：将 expanded board（NE 扩后 + SW）的 MELON 从 ~6–12 压到 **≤8**；相应把空出的 tile 给 STRAWBERRY/TOMATO/WHEAT。1-land 基盘（NW）维持 cap1 等价（superset 纪律：staged_cap2 只在 `buy_land_target>1` 时改种植序，1-land 字节级等价）。
- **时点**：SW 第二块地的作物组合（STRAWBERRY 8 / TOMATO 10 / CARROT 3 / WHEAT 5）本身合理，**保留**；泄漏在基盘 NW/NE 的 MELON，而非 SW。故再推断的重点是**种植优先级重排 + MELON 上限收敛**，而非改扩地时点。

实现落点：`src/agent/planner_day.py` 的 `buy_land_target > 1` 分支（当前 `plant_priority = ["MELON","STRAWBERRY","CARROT","TOMATO","WHEAT"]`，MELON 仍居首）。改为高边际优先、MELON 垫底，并对 `plant_caps["MELON"]` 收敛上限。该改动仅在 staged_cap2 且 `buy_land_target>1` 时生效，**不触碰 cap1 默认**。

## 3. 下一步（门禁纪律）

1. 实现 2 的种植序重排（仍 gated 于 staged_cap2）。
2. 用**同样的「独立 seed cluster + champion 双座位」门禁**复验：VERDICT 须 `STRICTLY_BETTER`（Wilson `ci_low>0.5` + mean/min 非回归）才晋级、打包、提交。
3. 严禁仅凭 vs-`pass` 上界压力输入晋级（D12 治理教训）。
4. 若仍 WORSE：记录于 `BLUEPRINT §16`，不打包、不提交，下一轮继续（候选方向：直接降 `buy_land_target` 到 1 + 2-象限 MELON 重排；或 market-timing / 动物效率 A4/A5）。
