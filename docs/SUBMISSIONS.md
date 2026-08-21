# Kaggriculture Submission Ledger

本文只记录实际上传和基于已审计证据的 artifact 复盘。每个 Kaggle submission 必须有一行；相同策略重复上传仍单列，但复盘只写一次。动态 publicScore 必须带观察时间或标为“最终留存观测”，不能作为跨时间消融。

## 1. 上传台账

| 日期 | Kaggle ID | Artifact ID | 角色 | Git/tag | 包关系 | 最终留存观测 | 复盘状态 |
|---|---:|---|---|---|---|---|---|
| 2026-08-18 | `55599729` | `ART-OVERLAY-FORCESELL` | challenger | 未打 tag；`exp/win/overlay-window`；P3-port body + always `force_sell` | 独立包，canonical `6a91bd72…` | 上传 `11:24:56` UTC = `19:24` 北京；CLI `PENDING`；墙钟至少等到 `13:24` UTC / `21:24` 北京 | `WAITING` |
| 2026-08-18 | `55594768` | `ART-TOP1-CAP2` | incumbent restore | 未打 tag；源 `6ad08fe`；`exp/win/p3-port` @ `3db76c2` 工作区打包 | same-strategy rebuild | CLI 2026-08-18 ~09:47 UTC / 17:47 北京 publicScore **883.5**（更早快照 891.8）；不作消融 | `RESTORE_ONLY` / `WAITING` |
| 2026-08-18 | `55594744` | `ART-P3-LOOKUP` | challenger | 未打 tag；`exp/win/p3-port` @ `3db76c2` | 冻结 15-bucket 表端口到当时 production | CLI 2026-08-18 ~11:24 UTC publicScore **902.9**（早先 940.9）；将被 latest-2 新 challenger挤出 | `WAITING` |
| 2026-08-17 | `55575319` | `ART-P3-LOOKUP` | challenger | `sub/2026-08-17-p3-lookup-55575319`；`2c6ea81` | 独立包，gzip `8c0b1238…` | 曾约 `941.5`；2026-08-18 CLI **889.0**（已挤出 latest-2） | `REVIEWED` |
| 2026-08-17 | `55575310` | `ART-TOP1-CAP2` | incumbent restore | `sub/2026-08-17-incumbent-restore-55575310`；`6ad08fe` | 同策略重建，gzip `f73c52e1…` | publicScore 约 `894.7` | `RESTORE_ONLY` |
| 2026-08-16 | `55554071` | `ART-OPENING-OFF` | challenger | `sub/2026-08-16-opening-book-off-55554071`；`5110519` | 独立包，gzip `e106414b…` | publicScore 约 `893.3`，已收敛观察 | `REVIEWED` |
| 2026-08-15 | `55519807` | `ART-TERMINAL-SWEEP` | challenger | `sub/2026-08-15-terminal-sweep-55519807` | 独立策略增量 | publicScore 约 `853.3`（2026-08-17 快照） | `PARTIAL_REVIEW` |
| 2026-08-14 | `55514254` | `ART-TOP1-CAP2` | incumbent restore | `sub/2026-08-14-incumbent-restore-55514254`；`6ad08fe` | 同策略重建；不是逐字节同包 | publicScore `889.9`（2026-08-15 快照） | `RESTORE_ONLY` |
| 2026-08-14 | `55498624` | `ART-DISTILLED-V1` | challenger | `sub/2026-08-14-a`；`3382e86` | 独立包 | 轨迹 `1069.6 -> 916.4 -> 926.1` | `REVIEWED` |
| 2026-08-13 | `55476302` | `ART-TOP1-JOINT` | exact resubmit | `sub/2026-08-13-top1-joint-resubmit-55476302`；`c224927` | 与 `55475042` 原始归档逐字节相同 | publicScore `874.3`（当日快照） | `DUPLICATE_REVIEW` |
| 2026-08-13 | `55475353` | `ART-TOP1-CAP2` | incumbent | `sub/2026-08-13-top1-cap2-55475353`；`6ad08fe` | 原始策略 lineage | publicScore 后续留存 `931.4` | `REVIEWED` |
| 2026-08-13 | `55475147` | `ART-CAP1` | restore | `sub/2026-08-13-anchor-restore-55475147`；`970a8b4` | 与 cap1 同代码 lineage | publicScore `832.3`（当日快照） | `RESTORE_ONLY` |
| 2026-08-13 | `55475042` | `ART-TOP1-JOINT` | challenger | `sub/2026-08-13-top1-joint-55475042`；`c224927` | 原始归档 SHA `b26f939d…` | 早期 5 场 `4W/1L`；publicScore `874.0` | `REVIEWED_WITH_DUPLICATE` |
| 2026-08-13 | `55471421` | `ART-CAP1` | incumbent/challenger milestone | `sub/2026-08-13-cap1-55471421`；`970a8b4` | 原始 cap1 lineage | publicScore `930.4`（2026-08-13 快照） | `REVIEWED` |
| 2026-08-12 | `55459330` | `ART-STRA-ACRE` | challenger | `f54f705` | 独立包 | publicScore `826.1`（2026-08-12 快照） | `REVIEWED` |
| 2026-08-12 | `55455634` | `ART-FERT-PAIR` | challenger | `sub/2026-08-12-c`；`af14b0f` | 独立包 | publicScore `818.3`（当日快照） | `REVIEWED` |
| 2026-08-12 | `55450941` | `ART-HYBRID-CROP` | challenger | `sub/2026-08-12-b`；`979d146` | 独立包 | publicScore `771.5`（当日快照） | `PARTIAL_REVIEW` |
| 2026-08-12 | `55448422` | `ART-INCUMBENT-LOCK` | restore/control | `sub/2026-08-12-a`；`0443629` | 独立重建 | publicScore `739.7`（当日快照） | `PARTIAL_REVIEW` |
| 2026-08-11 | `55422258` | `ART-HERD13` | challenger | `sub/2026-08-11-b`；`bdb5889` | 独立包 | publicScore `663.0`（历史 catalog） | `PARTIAL_REVIEW` |
| 2026-08-11 | `55413748` | `ART-LIVE-RECOVERY` | challenger | `sub/2026-08-11-a`；`84d490f` | 独立包 | publicScore `616.5`（历史 CLI） | `PARTIAL_REVIEW` |
| 2026-08-10 | `55405320` | `ART-DIAGNOSTIC` | diagnostic | `sub/2026-08-10-b`；`ce45fd0` | 独立包 | publicScore `477.5`（历史 CLI） | `LEGACY_NO_REVIEW` |
| 2026-08-10 | `55397849` | `ART-BROKEN-ENTRY` | invalid submission | `sub/2026-08-10-a`；`fbd29c3` | 入口未接线 | 初始 `372.9`，后续 `217.6` | `INCIDENT_REVIEWED` |

缺失可靠 package、replay 或上下文的更早提交不在此补写推断；发现实际上传证据后可增加一行并标 `LEGACY_NO_REVIEW`。

## 2. Artifact 复盘格式

每个复盘使用以下字段：

```text
Artifact ID / submission IDs / source commit
唯一策略变化
本地证据
线上证据与观察窗口
已知风险或反证
结论与适用边界
```

策略相同但重新打包的 restore 共用 Artifact ID，并在上传台账保留各自 gzip hash。只有归档字节相同才标 `exact resubmit`。

## 3. Artifact 复盘

### ART-OVERLAY-FORCESELL

- **Submissions/source**：`55599729`；工作区 `.wt_overlay_window` / `exp/win/overlay-window`；包 `dist/sub-overlay-forcesell.tar.gz`。
- **唯一变化**：在冻结 P3-port 本体上，day≥8 每回合固定 `force_sell`（dump_shed），不再用 15-bucket lookup，也不把 day 8–14 的选项粘到终局以外的“表驱动”选择。
- **本地证据**：smoke seeds `14700–14703` 对 production/sticky `4/4` `STRICTLY_BETTER`。validation `14704–14719` 与 holdout `14720–14735` 各 96 局：对 production / incumbent / sticky 均为 `16/16`，0 crash/illegal；holdout mean paired margin 约 `+5732 / +10737 / +2424`。窗口化 overlay 与二次 sanitize 未过 sticky 门。
- **线上证据**：上传 `2026-08-18 11:24:56` UTC；当时 latest-2 `{55594744=902.9, 55594768=883.5}`；额度 `numToday=3` `numAllowedNow=2`。`PENDING`，未当收敛。
- **风险**：本地 16/16 对 sticky 仍可能是场强/种子块特异；未合入 `main`。
- **结论**：相对线上 lookup/sticky lineage 的唯一行为 challenger；公开分需 ≥2 小时与足够对局后再判断。

### ART-P3-LOOKUP

- **Submissions/source**：confirm `55575319` / `2c6ea81`；port `55594744` / `exp/win/p3-port` `3db76c2`。
- **唯一变化**：在 opening-book-off + terminal-sweep production 上启用 15-bucket `overlay_lookup`。port 把同一表接到当时 production。
- **本地证据**：confirm 三块相对 production `8W/0L`。port val/holdout 各 96 局：vs production/incumbent `STRICTLY_BETTER`，vs 冻结 P3 `INCONCLUSIVE`（mean 0）。
- **线上证据**：`55594744` CLI 2026-08-18 **940.9**（上传 06:59 UTC = 14:59 北京，`WAITING`）；restore `55594768` 同日约 17:47 北京 **883.5**；`55575319` 同日 **889.0**，已离开 latest-2。
- **风险**：本地强门没有等比例变成强手层效果。port 实现上 overlay 在 sanitize 之后，且选出的宏可能粘过 day 14。
- **结论**：lookup overlay 是真实小增益，不是夺冠级阶跃；**未合入 `main`**。后续 `ART-OVERLAY-FORCESELL` 在本地对 sticky port 为 `STRICTLY_BETTER` 后已另传 `55599729`。

### ART-TOP1-CAP2

- **Submissions/source**：`55475353` 原始 milestone；`55514254`、`55575310`、`55594768` 为同策略 lineage restore；`6ad08fe`。
- **唯一变化**：TOP1-JOINT 去掉迟到第四象限，保留 mixed herd、crew12 和三象限 cap2。
- **本地证据**：历史对 cap1 16/16 raw wins、cluster 8/8，0 crash。
- **线上证据**：原提交留存 publicScore `931.4`；两次 restore 在更晚场强下约 `889.9/894.7`。
- **结论**：仍是冻结、可恢复 incumbent。restore 分差不能解释成策略变化。

### ART-TOP1-JOINT

- **Submissions/source**：`55475042`、`55476302`；`c224927`；原始归档 SHA `b26f939d…`。
- **唯一变化**：YARN_STORE mixed herd、staged LAND_2/3/4、crew12、feed pickup batch2。
- **重复关系**：两次上传使用逐字节相同原始归档；第二次用于纠正第一次未收敛即被挤出的治理错误。
- **线上证据**：重提 38 场约 `19W/19L`，23/38 买第四象限；多约 6.8 峰值作物但未形成更高 margin。
- **结论**：第四象限具体实现不如三象限版本；不能把首次 5 场强表现当作收敛结论。

### ART-OPENING-OFF

- **Submission/source**：`55554071`；`5110519`。
- **唯一变化**：`opening_book=false`。
- **本地证据**：train `28/4`、validation `12/4`、holdout `13/3`；holdout CVaR10 低于 control。
- **线上证据**：最终约 `893.3`，与当期启发式家族处于相近 rating 带。
- **结论**：本地 Wilson 信号存在，但风险门曾失败，线上没有架构阶跃；不据此宣称固定 opening 普遍有害。

### ART-DISTILLED-V1

- **Submission/source**：`55498624`；`3382e86`。
- **唯一变化**：crop caps `wheat 40->50`、`melon 20->15`，strawberry 34 不变。
- **本地证据**：24 clusters `17W/7L`，Wilson low `0.508`；搜索和复验复用 seeds，存在选择偏差。
- **线上证据**：长期约 `926.1`，没有稳定超过 incumbent。
- **结论**：证明局部参数搜索可产生边际候选，未证明 scaling-law 蒸馏或独立泛化。

### ART-CAP1

- **Submissions/source**：`55471421` 原始；`55475147` restore；`970a8b4`。
- **唯一变化**：staged expansion OFF，最多一块付费土地。
- **线上证据**：同 lineage 两次动态分数约 `930.4` 与 `832.3`，直接展示匹配样本和时间场强噪声。
- **结论**：历史基线；不能按两次实例分数判断代码差异。

### ART-STRA-ACRE / ART-FERT-PAIR

- `ART-STRA-ACRE`：`55459330` 将一地 strawberry cap `12->18`；历史 12 clusters `10W/2L`，线上约 `826.1`。
- `ART-FERT-PAIR`：`55455634` 引入 strawberry settle-day WATER+FERTILIZE 配对并修复 hire 价格；5/5 seed 改善，线上约 `818.3`。
- **结论**：两者是早期生产管线增量，证据锚点已陈旧；保留历史意义，不作为当前晋级授权。

### ART-BROKEN-ENTRY

- **Submission/source**：`55397849`；`fbd29c3`。
- **事故**：入口绑定错误导致 720 回合空动作，三局余额均保持初始 3000。
- **结论**：作废；该分数不评价策略。事故促成真实入口 smoke 和 package audit。

### 其余历史 artifacts

`ART-TERMINAL-SWEEP`、`ART-HYBRID-CROP`、`ART-INCUMBENT-LOCK`、`ART-HERD13`、`ART-LIVE-RECOVERY` 仅保留台账和 `EXPERIMENT_HISTORY.md` 中已有证据，不在缺少统一复盘口径时重写结论。`ART-DIAGNOSTIC` 标为 `LEGACY_NO_REVIEW`。

## 4. 维护规则

- 实际上传后立即增加台账行；未收敛时写 `WAITING`，收敛复核后只更新该行和对应 artifact review。CLI `date` 是 UTC：换算北京时间须 +8，禁止把无后缀时刻当本地时间。墙钟至少等 2 小时并攒够对局；提交后若已出现公开败局，将该 publicScore 视为实际上限已锁定，仍须看 W/L，不得按分钟分轮换。
- 重提不创建虚假的新策略结论。逐字节相同写 `exact resubmit`；同策略重新打包写 `same-strategy rebuild`。
- artifact review 只引用已审计 replay、catalog、结果 JSON 和带时间范围的线上观察。缺证据写 `LEGACY_NO_REVIEW`。
- 候选研究、预注册和失败过程属于 `RESEARCH.md`/`EXPERIMENT_HISTORY.md`，不进入本文件。
