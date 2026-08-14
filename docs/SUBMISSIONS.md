# SUBMISSIONS.md

| date | kaggle id | tag | git | caps/env | pool hash | 摘要 | 本地指标 | 已知缺口 | 线上状态 |
|------|-----------|-----|-----|----------|-----------|------|----------|----------|----------|
| 2026-08-14 | 55498624 | sub/2026-08-14-a | 3382e86 | 1.32.6/fb9215c5 | e93494090f2f5abd97ffa2daf8b6447a7a11bf98d2546ab5778515136ced7a18 | **Distilled v1**：三象限 TOP1-CAP2-001 上仅将 staged crop caps `wheat 40→50`、`melon 20→15`，strawberry 34 不变；其余研究层 OFF | Gate C vs old 40/20/34：24 clusters `17W/0D/7L`，Wilson95 `[0.508,0.851]`，candidate/opp mean=`84894/83825`、min=`32814/32218`，0 crash；线上 BUILD_ID `0.1+t068924b.07ad3a03.8b39324d.c1660af2.edf789dc`；95,253 bytes，PACKAGE OK；`3382e86..e09cdc2` 的 `main.py/src` 无差异 | P10 从 27 个参数组合在 seeds 0–23 选择，Gate C 仍复用 seeds 0–23，存在选择后复验不独立和多重比较风险；42 场 replay 中胜/负为 `23/19`，mean margin `+4359`，与 `55475353` 的 `20/16`、`+4467` 接近；未证明两项 cap 有线上增益 | **COMPLETE / CHALLENGER**；轨迹至少包含 `1069.6→916.4→926.1`，2026-08-14 20:14 CST 为 **926.1**；champion 仍为 `55475353=931.4` |
| 2026-08-13 | 55471421 | sub/2026-08-13-a | 970a8b4 | 1.32.6/fb9215c5 | 7d69e63b | **cap1 baseline（staged OFF）**：MELON-cut challenger 被拒（INCONCLUSIVE 2/8）后回退纯 cap1；cap1 基线门禁对 af14b0f 判 STRICTLY_BETTER | `cap1_vs_champion_baseline.json`：8/8 独立簇、Wilson[0.676,1.000]、mean 82,787.7/min 48,640、0 crash；PASS seed0 122,441（smoke720 复测一致）；包 87.4 KiB、上传 SHA-256 `18d717aa…` | 首次读取到的 711.8 是尚未收敛的动态快照；不能据此判定 gate/LB 背离。latest-2 已变为 `{55471421, 55459330}`，其中前者为当前锚点 | **COMPLETE**；2026-08-13 10:35 CST `kaggle competitions submissions kaggriculture --format json` 快照 publicScore **930.4**（动态值） |
| 2026-08-13 | 55475042 | sub/2026-08-13-top1-joint | c224927 | 1.32.6/fb9215c5 | b26f939d82b9a5a2aab1f9b5ff2e4da48501127c842deec7f9e76e54c1be71b0 | **榜首条件联合 challenger**：`YARN_STORE` 驱动 mixed herd + staged LAND_2/3/4 + crew12；spatial/cohort OFF；固定 hash 后 feed pickup batch=2 | 对线上锚点 `55471421`，seeds 3..10 双座位：16 局 `12W/1D/3L`，cluster `7W/0D/1L`，Wilson `[0.529,0.978]`，mean/min `89338.8/47774`，0 crash，`STRICTLY_BETTER`；429 tests，720 smoke `DONE/DONE` | 5 场 public 为 `4W/1L`，mean balance/margin=`105455/+42664`；样本小但明确否定此前“线上回归”误判。长窗口应以同归档重提 `55476302` 为准 | **COMPLETE**；17:51 CST publicScore **874.0** |
| 2026-08-13 | 55475147 | sub/2026-08-13-anchor-restore | 970a8b4 | 1.32.6/fb9215c5 | 9e21ce155d29009ee835f477272beccc4dfef58d2dde2781b2501445a9ac3364 | **锚点恢复**：因过早把 TOP1-JOINT-001 的分钟级 `752.4` 读数判成收敛而重提 staged OFF cap1；该触发理由已撤回 | 87.4 KiB；PACKAGE OK；归档内 `staged_cap2=false`；与 `55471421` 同代码 lineage | 18 场 public 为 `10W/8L`，mean balance/margin=`81325/+9210`；动态分数显著低于同 lineage 的 `55471421`，再次说明提交实例分数含匹配样本噪声 | **COMPLETE**；17:51 CST publicScore **832.3** |
| 2026-08-13 | 55475353 | sub/2026-08-13-top1-cap2 | 6ad08fe | 1.32.6/fb9215c5 | 9b218091d3a14c31ec526ee37395ac57217afb0521a90c34be1b3a21ce46bee7 | **TOP1-CAP2-001**：在 TOP1-JOINT-001 上仅移除迟到 LAND_4，最多 3 总象限；mixed herd/crew12 保持 | PASS 5-seed mean/min `142005.8/131569`；对 `55471421` 双座位 16/16 胜、cluster 8/8、Wilson `[0.676,1.000]`、0 crash；smoke720 `131569`；PACKAGE OK | 36 场 public 为 `20W/16L`，mean balance/opponent/margin=`80151/75684/+4467`；全部固定 3 象限，LAND_2 day8、LAND_3 day11/12 | **COMPLETE / CURRENT CHAMPION**；17:51 CST publicScore **909.9** |
| 2026-08-13 | 55476302 | sub/2026-08-13-top1-joint-resubmit | c224927 | 1.32.6/fb9215c5 | b26f939d82b9a5a2aab1f9b5ff2e4da48501127c842deec7f9e76e54c1be71b0 | **TOP1-JOINT-001 exact resubmit**：与 `55475042` 原始归档逐字节相同；staged ON、`max_paid_land=3`、feed batch2 | 38 场 public 为 `19W/19L`，mean balance/opponent/margin=`76699/74433/+2265`；23/38 买 LAND_4，发生在 day15–24 | 相比三象限版多约 6.8 峰值作物，但 mean balance 低约 3453、margin 低约 2202；迟到 LAND_4 未转化为线上收益 | **COMPLETE**；17:51 CST publicScore **874.3**；今日额度 5/5 |
| 2026-08-12 | 55459330 | pending tag | f54f705 | 1.32.6/fb9215c5 | 7d69e63b | **STRA-ACRE-001**：在 FERT-PAIR-001 上将一地 STRAWBERRY cap `12→18`；小麦施肥、cap2、priority-over-distance 均已消融否决并保持关闭；补 shed spill 边界证据 | 修复后的 seed-cluster gate 对 `af14b0f`：12 个独立 seed `10/0/2`，score 0.833，Wilson95 `[0.552,0.953]`，24 个镜像局原始 `17/0/7`，mean 80,980、min 48,640、0 crash，`STRICTLY_BETTER`；PASS seed0 122,441；414 tests；BUILD_ID `0.1+f54f705.07ad3a03.8b39324d.c1660af2`；上传包 SHA-256 `442252029250fb07bfc90b14f5bca4b8fe3ef85f4ba2eebdd1d0f34bdd7bf98d` | 当前 window 28 场真实对局全部固定 2 象限/峰值 38–39 作物；胜败自身轨迹近同，production 后半段缺少对手响应和第三象限 cohort | **COMPLETE**；2026-08-12 23:06 CST catalog：15/28 胜，mean/median/min/max=85,194/81,853/46,523/118,563，动态 public score 826.1 |
| 2026-08-12 | 55455634 | sub/2026-08-12-c | af14b0f | 1.32.6/fb9215c5 | 7d69e63b | **FERT-PAIR-001**：草莓 settle-day WATER+FERTILIZE 配对；crew 10；修复 hire queue/Fibonacci 定价 | 施肥消融 5/5 seed 改善，mean +9,651、worst +6,985；对 55438265 锁版 24/0/0；409 passed；留存归档 `dist/sub-FERT-PAIR-001-af14b0f.tar.gz` SHA-256 `9d69ec80efd5d8eff5c0a0a666859c4b196562aae9b4fd4d77278249645e2898` | 本地锁版仍是旧 55438265，而不是该线上新冠军；线上动态分数不能替代因果消融 | **COMPLETE**；2026-08-12 17:59 CST 查询 public score **818.3**，当前个人最高 |
| 2026-08-12 | 55450941 | sub/2026-08-12-b | 979d146 | 1.32.6/fb9215c5 | 7d69e63b | **hybrid 作物簇**：cap1/Hungarian/E6 off 不变；名义组合 `25W/15M/12C/8T/12S` 中 CARROT 的 12 是 2-land 值，1-land 稳态实际为 8；提前 STRAWBERRY seed priority，`plant_priority` 仍未被 scheduler 消费 | GATE-ISO-001 对 55438265 锁定版本 24/0/0，Wilson low 0.862；409 passed；PASS seed0 101,457；实际上传 BUILD_ID `0.1+979d146.07ad3a03.6b188456.c1660af2`，包 SHA-256 `fdf8aa2dbd17c1af3dad97b6ed6b936a997851d07506838e39f9c2fcfb454e0a` | 对旧 champion 的确定性自博弈优势不等于对动态 field 的保证；cap2/快速扩群仍未捆绑 | **COMPLETE**；2026-08-12 17:59 CST 查询 public score **771.5** |
| 2026-08-12 | 55448422 | sub/2026-08-12-a | 0443629 | 1.32.6/fb9215c5 | 7d69e63b | **champion lock**：E6 consumer 回退为 off，恢复 `55438265` Hungarian champion 行为；同批修复 strict win-rate gate、真实 `main.py` smoke 和 submission rotation 额度语义 | 408 passed；真实 agent smoke 79,605 / 698 non-empty actions；BOUNDARY/PERF/PACKAGE 全过；上传包 SHA-256 `7272776c488760b72d02ce2f6dac247b365dd929aba76645c7ad6a07ea972442` | 不是新策略晋级；条件化 cap2 两个候选均因 mean/min 回归被拒绝 | **COMPLETE**；2026-08-12 05:34 UTC API window：21 场真实匹配 12 胜，mean 68,705、min 44,471、全部 2 象限；动态 score 739.7，仍低于 `55438265` 的 780.3，champion 不变 |
| 2026-08-11 | 55422258 | sub/2026-08-11-b | bdb5889 | 1.32.6/fb9215c5 | 7d69e63b | **动物扩张 5→13 线上验证**：旧 target 约 day16 才到 13，且同回合 snapshot race 偶发超建；该线上包尚未包含本轮 day5–11 加速扩群、严格 structure commitment 和 seed-priority 修复 | 完整 catalog 29 局，其中 28 局真实匹配：12/28 胜，平均余额 66,126；另 1 局 Hoo Woo 自博弈不计胜率；我方 28/28 均为 2 象限 | 后半程峰值作物仍约 35–36；对手在 28 局中的最终象限分布为 1/2/3/4 = 4/8/12/5，说明 production cap=1 与强手常见双扩地存在结构差距 | **COMPLETE**：2026-08-11 catalog 快照 `public_score=663.0`，高于 55413748 的 619.9；动态分数以 Kaggle 实时显示为准 |
| 2026-08-11 | 55413748 | sub/2026-08-11-a | 84d490f | 1.32.6/fb9215c5 | 7d69e63b | **live recovery candidate**：修复混合 PASTURE 主类型、shed-access 动物饲喂、同格重复动作、WHEAT 永久锁仓、统一 working-capital、真实种植 deadline、day-29 `HARVEST→DROP→SELL` 与无效雇工；BUILD_ID `0.1+84d490f.07ad3a03.6b188456.c1660af2` | 354 passed；BOUNDARY/SMOKE720/PERF/PACKAGE 全过；PASS seed0=76,222；冻结池 24/24 DONE、mean=55,039、min=40,708；71.6 KiB/48；包 SHA-256 `9aa615a5...fa4be4c` | 高分动作池为开放环压力源，不能解释真实胜率；ROUTING-GAP、A4/A5、η、E6 consumer 已在后续版本晋升/复核 | **COMPLETE**：CLI API 于 2026-08-11 显示 public_score=616.5（动态值，以线上为准；上传时间 `2026-08-10 18:19:53 UTC`） |
| 2026-08-10 | 55405320 | sub/2026-08-10-b | ce45fd0 | 1.32.6/fb9215c5 | 7d69e63b | **诊断提交**：入口已修复；live `1 cow + 4 sheep` fertilizer 融资开局；土地上限 1；纳入 E4 schema-v1 时间线修复、六局回放压力池和价格差分测试，但未把 crop-only E4 winner 覆盖到 live 策略 | 333 passed；BOUNDARY/SMOKE720/PERF/PACKAGE 全过；62.9 KiB/44；包 SHA-256 `89defbfe...a03d` | E4 动物行未进统一 quota；E5 cap=0/1 动态门禁、E6 消融、终局物流和在线匹配 reward A/B 后续已复核 | **COMPLETE**：CLI API 于 2026-08-11 显示 `public_score=477.5`（动态值，以线上为准；上传时间 `2026-08-10 11:42:34 UTC`） |
| 2026-08-10 | 55397849 | sub/2026-08-10-a | fbd29c3 | 1.32.6/fb9215c5 | — | **【作废：入口未接线，全 720 回合空动作】** WHEAT16+CARROT8+land1（E4 `param_grid` 胜出候选 `WHEAT16+CARROT8+fert0/hands0/seed_cost320/buy_land:1`，`winner_terminal=20914.0 ≥ baseline=13645.0` + E5 `BUY_LAND` live + E6 对手追踪器，观测性挂载）；**本轮将引擎从 1.32.4 重钉至 1.32.6（upstream `1fa13d78`，逐字节一致），重建吸收账本（center_interval=24），接线 INV-004，补 CAP-005/006/INV-002/crop-lifecycle 测试；E4/E5/E6 已基于 1.32.6 重验翻回 `done`** | 266 passed, 720 OK, PACKAGE 39.0 KiB/38 | 见下「已知缺口」 | **COMPLETE / 已作废**：首次记录 `public_score=372.9`，2026-08-10 CLI API 当前返回 `217.6`（疑似赛方重算，动态值以线上为准）。三局 replay（91554731 / 91555655 / 91557526）reward 均恰为 `3000.0`＝初始现金分文未动，对手 54387 / 28266 / 37849。**根因非策略，而是入口绑定顺序，见下「事故复盘 SUB-001」** |

> **命名说明**：本次不打 `final/*`——截止 09-30 尚有 5 个开放缺口（INV-011/LED-001、E2E-003/004、A5、A4、η），且 Kaggle 终评取**最后 2 次**提交进 Bradley-Terry，故用蓝图既有 `sub/YYYY-MM-DD-a` 普通提交命名；`bt/1`/`bt/2`（Bradley-Terry 入围提交）留待截止日前锁定末两次时再打。详见 BLUEPRINT §11。

> **门禁证据校正（GATE-ISO-001，2026-08-12）**：修复前 `tools/winrate_gate.py
> --mode file` 在同一解释器加载两个 worktree，因共享 `sys.modules` 而可能让两边执行
> 同一套 `src.agent.*`。历史 `8/8/8`、`11/2/11` 等 file-mode 记录继续保留用于追溯，
> 但**不能授权晋升、证明无回归或支持 `STRICTLY_BETTER`**。线上 score/replay 和开放环
> replay pool 数据不受影响。此后只有通过独立进程版 `IsolatedFileAgent` 生成的结果才是
> 合格的冠军头对头证据；旧 JSON 不得作为新门禁 baseline。

| （回归基线） | — | baseline/v0.1 | 52d3abe | 1.32.6/fb9215c5 | — | pure-crop 16W+4C | 50 passed（历史，已按 1.32.6 重跑） | 无 | 历史 |

> **历史口径说明**：首行中的 E4/E5/E6 `done` 是该次提交时的结论，后续经官方解释器差分和独立消融判定为 false green；当前状态以下方“仍开放”和 `MODELING.md` B.4 为准。

## 发布候选：hybrid 作物簇（2026-08-12）

- **单一策略改动**：保持 cap1、渐进动物 target、Hungarian 路由、SELL_CAP16、E6 off；一地作物上限由约 `41W/26M/12C/8T/3S` 调整为 `25W/15M/12C/8T/12S`，并提前 STRAWBERRY 的 seed/plant priority。
- **研究链**：顶尖策略簇提供“少 MELON、多 STRAWBERRY”的 top-down 信号；共享市场吸收、现金与多样化约束提供 bottom-up 边界。极端 `13W/5M/20S` 已被正确隔离门禁否决，本候选是保留 CARROT/TOMATO 与 WHEAT 现金引擎的中间点。
- **严格门禁**：对当前线上冠军 `55438265` 的锁定 commit `0443629`，GATE-ISO-001、seeds 0..11、双座位：**24/0/0**，Wilson95 `[0.862,1.000]`，mean `72,110.7`、min `44,858`、0 crash，`STRICTLY_BETTER`。证据：`src/agent/experiments/results/crop_mix_mid_vs_champion_isolated.json`。
- **健康 anchor**：对 PASS seed0 `79,605 → 101,457`，720 回合 DONE/DONE，712 个非空动作。该变化来自作物组合，不是 degrade ladder 漂移。
- **发布验收**：409 passed；BOUNDARY/PACKAGE/PERF 全绿；clean commit `afbde95` 的 BUILD_ID `0.1+afbde95.07ad3a03.6b188456.c1660af2`，包 71.4 KiB / 41 members，SHA-256 `625d7480190263048866dcbc565114b2a857b265dffaf2a4f80f7784761b6400`；cold step0 `0.0301s`，normal p99 `0.00722s`。
- **判定**：允许形成一次新提交；不捆绑 cap2、快速扩群、E6 或新物流。线上 ID/score 在实际上传完成后回填表格并建立新 tag。

## 本轮候选（2026-08-12，待手动打包上传）

- **配置**：`analysis/replay-gap-review` @ **b8edfba**；= Hungarian 当选基线（`8dae59f`：=线上 `55422258` 等价热路径 + `SELL_CAP_PER_TURN` 8→16 + `ROUTING_MODE="hungarian"`）叠加本轮 **e6 市场时机策略晋升**。具体改动：
  - `OpponentTracker.TRACKED` 由 `["WHEAT","FERTILIZER"]` 扩至 `["WHEAT","FERTILIZER","MELON","STRAWBERRY","TOMATO","CARROT"]`（`opponent_tracker.py:57`）；`_PRIOR_WIDTH` 同步增宽（`opponent_tracker.py:64`）。conservation 数学 product-agnostic，故仅扩表即足够。
  - `e6_consumer.sell_hold_products()` 由"只 withholding WHEAT"泛化为"按 `sell_hold_products` 配置逐项对手净卖出 withholding"，新增 `net_sell()` 助手（`e6_consumer.py:128` / `:155`）；跳过 FERTILIZER（我们不卖肥）。
  - `market_planner.build_market_orders()` 加软价守卫：仅当 `state.price_ratio(item) < HOLD_SOFT_FRAC(=0.85)` 才 withholding，报价仍健康时照卖捕获（`market_planner.py:14` / `:271`）。
  - `params/strategy.json` `e6_consumer` 由 `false`→`true`，新增 `sell_hold_products=["WHEAT","MELON","STRAWBERRY","TOMATO","CARROT"]`（`strategy.json:4` / `:15`）。
- **动机**：承接用户"deeper lever = 2-land monetization + market-timing strategy"。2-land 经探针诊断**结构受阻**——第二象限 SW 确实买到且中局种上，但距单一中央 shed 过远无法收割/交付→增产约 0；对真实对手 cap2 mean 56,405 反低于 cap1 64,165（`winrate_hungarian_cap2_vs_champion.json`），故 2-land 本身留作下一轮（需扩张田专用运输/销售物流，见下「已知缺口」）。本轮实攻**市场时机**杠杆：扩 tracker 覆盖价格敏感可售作物 + 在对手砸盘且该作物报价已软时 withholding，避免与对手共砸、待价回或终局清算再卖。
- **证据**（均在 `src/agent/experiments/results/`，24 局双边镜像）：
  - `winrate_e6_timing_vs_champion.json` — **历史交付配置**（Hungarian + cap1 + SELL_CAP16 + e6 timing）：8 胜 / 8 平 / 8 负，mean **64,436.6** vs 冠军 58,043，min 48,054，0 崩溃，Wilson95=[0.28,0.72] → `INCONCLUSIVE`；按当前严格门禁不能晋级；
  - `winrate_e6_timing_pool.json` — 冻结强池（同 6 场顶级 replay）：0/24 负，mean 71,183.5（vs 旧基线 56,278.8，**+14,905.7**）；0/24 仅说明对顶尖局仍落后，不代表整体 field 胜率下降；
  - （继承 Hungarian 基线证据，仍有效）`winrate_hungarian_cap1_vs_champion.json` / `winrate_hungarian_cap1_pool.json` / `routing_hungarian_promotion.json` 构成本候选生产基线；`winrate_hungarian_cap1_sellcap24_vs_champion.json`（SELL_CAP24 已排除）、`winrate_hungarian_cap2_vs_champion.json` / `winrate_hungarian_cap2_vs_champion.json`（cap2 双路由均垮，land 钉死 1）作对照保留。
- **门禁（全绿）**：`tests/` 全量 **399 passed**（277.76s，含 e6 单测 7 例 + `test_degrade` anchor 79,605.0 不变 + `test_experiment_decisions` 断言 hungarian 默认）；PACKAGE OK（**71.6 KiB / 41 members**，root `main.py`，escaping/pycache 均 none，callable `agent/2`；仍排除 `src/agent/experiments/*`）；seed0 对 PASS anchor = **79,605.0**（vs-PASS `opp_intervals=None`→e6 为 no-op，anchor 未动，golden 无需改）；e6 单测中 2 例显式 `monkeypatch.setattr(ec,"strategy_is_enabled", lambda layer: False)` 保留"关闭即 no-op"契约（`tests/t2_ledger/test_e6_consumer.py:52` / `:66`）。
- **判定**：不劣于冠军（head-to-head 平局，mean +6.4k）→ 安全可提交，是已知最稳健增量，且**首次把 e6 opponent-aware 市场时机从"默认 off、无法宣称收益"晋升为"通过配对胜率门禁、可安全上线"**。但须明确：对**顶级 field** 仍落后（冻结池 0/24，差距约 8k–22k reward），故本轮是"安全增量"而非"突破瓶颈"——瓶颈本质是市场竞价（对 PASS ~80k、对真人对手掉到 58–64k 的 ~20k 缺口）。下一轮须专攻**扩张田变现/运输物流**（2nd-quadrant 专用收割-运输-分品销售）才能真正 monetize 第二块地。上传由用户手动执行（C-2：绝不下发 `~/.kaggle`）。BUILD_ID = **0.1+t037eaaf.07ad3a03.6b188456.c1660af2**；包 SHA-256 = **a6ceef9d778fa296afac28a0ff0d3b0aa3cb63d0ce4b85f19733c2182e23cfa5**。
- **线上状态**：待上传（COMPLETE 待定）。

## 本轮实验：2nd-quadrant 物流 / 中局交付（2026-08-12，未晋级）

> 承接用户"尝试附录 D 方法 + 产生新提交"。附录 D 对齐（commit `2ebc069`）后，下一优先项为 **② 2nd-quadrant 网络流 / 时间扩展物流**（即"把 SW 象限作物真正送达中央 shed"的落地方法，也是 `2-land monetization` 未闭合的一半）。本轮回测其最自然的在线形态：**中局显式 `DROP` 把背包作物送达中央 shed，使当天即可卖出、并回收日终自动丢弃的溢出**（引擎 `kaggriculture.py:830` 的 `_drop_inventories_to_shed` 在 shed 满时会丢弃背包溢出）。与已晋升的 e6 市场时机耦合，得到三种门控变体。结论：**在固定吸收量的共享市场上，任何交付变体对冠军均回归**，故不晋级；安全基线 `b8edfba` 仍是本轮提交物。

- **机制核验（引擎事实）**：`HARVEST` 进**无上限**背包（`kaggriculture.py:433`）；`DROP` 把背包→shed 按 `shed_capacity=100` 夹紧，**溢出丢弃**（`:330`）；日终 `_drop_inventories_to_shed` 同样溢出丢弃（`:830`/`_end_of_day:865`）；`SELL` 仅当 `price>1` 时向 `market["inventory"]` 加 1（价格崩溃，`:640-648`）。→ 日终丢弃实际上**是保护性的**：它把我们的过剩供给悄悄丢弃，避免我们砸穿双方都卖入的共享价格。中局交付把溢出回收并卖出，**只会增加供给、压垮共享盘**。
- **变体 A — 价格门控 `DROP`（背包作物 `price_ratio >= HOLD_SOFT_FRAC=0.85` 才送达）**：
  - 冠军头对头（24 局双边镜像）：8/8/8，mean **64,179** vs 冠军 58,043（**−257.8**），Wilson [0.28,0.72] → `INCONCLUSIVE`（仍回归基线 64,436.6）。
  - 对 PASS seed0 = 79,495（**跌破 golden 79,605** −110）：自身卖出把价格压到 <0.85 时，门控 withholding 了本可回收的交付，反而略亏。
- **变体 C — 对手感知 `HARVEST` 节流（对手砸盘某品时跳过收割，复用 e6 `hold_set` 经 `plan["_opp_hold"]` 透传）**：
  - 冠军 mean **58,628**（**−5,808**）：减产损失大于保值收益——对手砸盘主导价格，我们少量供给几乎不移动价格，跳过收割只丢产量。
  - 证明**生产端**节流是错的；已晋升的 e6 **卖出端** withholding 才是正确的市场时机位置。
- **变体 D — 对手感知 `DROP`（仅对手砸盘某品时不送达，自身软价照常送达）**：
  - 冠军 mean **63,902**（**−534**）；对 PASS seed0 = **80,165**（golden 安全 +560）。比变体 A 更激进地送达 → 对冠军反而更亏。
- **朴素中局 `DROP`（无门控，恒送达；前序会话已测）**：冠军 mean **55,680**（**−8,757**），对 PASS = 80,392。
- **对照汇总（均 24 局 / 8-8-8 / Wilson[0.28,0.72] / 0 崩溃）**：

  | 变体 | 对冠军 mean | Δ vs 基线 64,436.6 | 对 PASS seed0 |
  |------|-----------|-------------------|--------------|
  | 基线（无交付，b8edfba） | **64,436.6** | —（最优） | 79,605（golden） |
  | 朴素 DROP | 55,680 | −8,757 | 80,392 |
  | 价格门控 DROP（A） | 64,179 | −257 | 79,495 |
  | 对手感知 HARVEST+DROP（C） | 58,628 | −5,808 | 80,165 |
  | 对手感知 DROP（D） | 63,902 | −534 | 80,165 |

- **判定**：物流/交付杠杆在固定吸收量共享市场上**无法击败强对手**——日终丢弃的保护效应使"不交付"成为对冠军的最优策略。四种变体全部回归，最小回归 −257（变体 A）仍越界，故**全部不晋级**。附录 D ② 的实际落地仍受阻于同一根因：单中央 shed + 共享盘吸收量封顶；要真正 monetize 第二块地，需"扩张田专用运输/分品销售 + 对手供给感知的减产/错峰"，而非单纯更早送达。
- **对"新提交"的历史结论**：当时未产生优于 `b8edfba` 的物流变体；旧流程把 `INCONCLUSIVE` 视为可提交，现已废止。线上 E6 分数低于 Hungarian 后，production 已恢复 E6 off，下一轮继续研究作物组合、扩地时点与动物效率。

## 55422258 完整复盘与本轮修正（2026-08-11）

- `replay/submissions/55422258/episodes` 已补齐 29 局；catalog 以 exact team seat 识别并明确排除 1 局双座位自博弈。旧的“5/9=56%”只是未完整下载时的样本，不能继续作为胜率结论。
- 对照 `55413748` 的 25 局真实匹配，平均余额由 56,733 提高到 66,126，但完整胜率由 13/25 变为 12/28。余额提升与 Bradley-Terry 排名提升不是同一个指标。
- 三局手工高分 replay 中，70k–102k 的高分座位全部达到 3 象限，常见解锁时点约 day 6 与 day 10；`91566965` 的 102,671 座位分别在 day 6 hour 17、day 10 hour 1 解锁。
- 本轮修复 seed 采购未消费 land-specific priority 的文档—代码断层，并把多块地采购限制为每回合最多一块；cap 1/2 × 5 seeds × 双座位 × reactive cap-1 champion 的 20 局配对实验中，cap1/cap2 平均 reward 为 53,970.4/42,896.0，最低 reward 为 34,049/22,163，cap2 不晋级。cap2 仍把峰值作物由 38.4 提高到 55.9，并在 day 8/day 10–11 分阶段解锁，证明失败点是现有物流/市场变现能力，而不是土地没有买到或没有种上。
- 因此生产 `ANIMAL_MAX_EXTRA_LAND` 暂时保持 1。准确结论仅是“当前执行策略下 cap2 未通过门禁”；不能外推为“第二块新地没有价值”。下一轮应先优化扩张田任务时序、运输与分品销售，再重新 A/B。

## 事故复盘：`SUB-001` 入口绑定顺序（2026-08-10）

**现象**：55397849 三局全部 720 回合零动作，终局 reward 恰为 3000.0（初始现金），状态 `DONE`（非 `ERROR`），agent log 无任何 stderr，每回合耗时 ~10ms，每步打印一行 `BUILD_ID=`（step 0 打印两次）。

**根因**：`kaggle_environments.agent.get_last_callable` 按**位置**而非名字取 agent：

```python
return [v for v in env.values() if callable(v)][-1]   # agent.py:64
args = args[: agent.__code__.co_argcount]              # agent.py:153/172
```

当时的 `main.py` 先绑定 `agent`、后绑定 `print_build_id`，于是 Kaggle 选中了 `print_build_id`（`co_argcount=0`）→ 截参为零 → 每回合调用它、打印 BUILD_ID、返回 `None` → `None` 非合法动作 → 引擎替换为缺省 `{"farmer":["PASS"],"hands":[],"market":[]}`。全程**没有任何异常**，所以 `policy.agent` 的 ONLINE 兜底从未触发，`GameState` 的防御式解析也与此无关。step 0 的双份 BUILD_ID 正是 `get_last_callable` 先 exec 模块（缓冲后回显）、再作为 agent 调用一次所致。

**为何 266 个测试全绿**：所有既有测试与 `tools/package.py` 冒烟都按名字取函数（`from main import agent` / `main.agent(obs, cfg)`），绕过了 `get_last_callable`。冒烟仅校验动作 dict 含 `farmer/hands/market` 三键——而引擎缺省 PASS 同样满足该 schema，构成双重假绿。

**修复**：
1. `main.py` 改为 `agent` 为模块作用域**最后**绑定的 callable，实现委托给 `_agent_impl`；文件顶部写明该约束与本次事故。
2. `tools/package.py` 冒烟改为**按位置**取 agent（复刻 `get_last_callable` 语义），并新增两条断言：被选中者必须为 `agent/2`；step 0 动作不得等于引擎缺省 PASS。已用旧版 `main.py` 反向验证守卫确实 FAIL（`selected='print_build_id' argcount=0`）。
3. 新增 `tests/t0_contract/test_submission_entrypoint.py`（6 例）与真实线上观测夹具 `tests/fixtures/server_obs_step0.json`。

**修复后实测**（`env.run` 走真实文件 agent 路径，seed=250185118 自博弈）：461/720 回合产出真实动作，reward `4555.0`（此前恒为 3000.0）；`272 passed`；`BOUNDARY SCAN OK`；`PACKAGE OK`（`kaggle-selected callable : agent/2`）。

**遗留**：4555 相对同 seed 对手的 54387 仍有约 12x 差距，259/720 回合仍为 PASS。这是**策略与调度**问题，与本次入口缺陷无关，另行处理——见「已知缺口」。

## 已知缺口（提交前须知晓，不阻塞提交）

### 本轮已关闭（2026-08-10 引擎重钉 1.32.6）
- `INV-004`：已接线进 `market_planner.py`（:70、:157）生产路径，不再"零调用"；覆盖见 `tests/t3_consumption/test_consumption.py`。
- `CAP-005` / `CAP-006`：已补测试（`tests/t3_consumption/test_consumption.py` cap005/cap006），版本特定哈希匹配与 schema 损坏 fail-closed 均覆盖。
- `INV-002`（Top-10 市场截断 `MAX_MARKET_ORDERS=10`）：已接线（`market_planner.py:170`）并覆盖（`tests/t0_contract/test_schema.py`）。
- `tools/ledger/build.py`：经证据关闭——`budget.json` 无 size-cap 键、代码中无 pack 依赖、既有 `LEDGER_SHA8` 用源码树哈希已满足版本治理，无需新建序列化（BLUEPRINT §7）。
- `E4`（2026-08-11）：`1 cow + 4 sheep` 经 quota 重建进入与作物相同的逐回合 cash/task/feed/fertilizer/product 时间线；972 候选中 33 feasible，动物候选胜出。名义 67,692 仅是 mean-field 可行性分数，不是 live reward 预测。
- `E5`（2026-08-11）：cap 0/1 × 10 seeds × 玩家换位 × reactive cap-1 champion 共 40 局；cap1 平均 reward +1,029.2、margin +1,873.75，关闭并冻结生产上限 1。
- `E6` 消融（2026-08-11）：修复上一日区间跨 day boundary 丢失后完成 84 局。`12/*` 与 off 无可观测差异，`6/5` 在 pressure replay 上 seed-dependent；消费者拒绝晋级并默认关闭，tracker 继续观测。
- 在线匹配（2026-08-11）：接入真实任务与每单位 FEED/PLACE/PICKUP 背包兼容，完成 constrained greedy/Hungarian reward A/B；二者均未过门禁，生产继续 `legacy`。
- 恢复期与终局物流（2026-08-11）：修复混合 PASTURE 主类型、shed-access 动物饲喂、同格重复动作、WHEAT 永久锁仓、种植 deadline、day-29 `HARVEST→DROP→SELL` 和无效雇工；统一 land/seed working-capital 门槛。

### 仍开放
- **`PERF-GAP`（仍开放）**：恢复期修复后，对 PASS seeds 0..4 为约 `76.2k/75.7k/77.4k/66.4k/64.2k`；exact self-play 为约 `50.2k:48.9k / 48.3k:59.6k / 37.9k:37.9k / 66.1k:53.4k / 56.3k:57.9k`。冻结 6 场 replay 的 24 个 seat/side 组合全 DONE，己方 mean 55,039、median 55,137、min 40,708，但对开放环高分动作池仍为 0 胜；后半程路线、任务定义与市场响应仍是主缺口。
- ~~`INV-011` / `LED-001`~~：已新增针对官方解释器的 9 产品价格曲线、BUY/SELL 方向和作物生命周期差分测试。
- ~~`E2E-003` / `E2E-004`~~：已改为真正 exact self-play、少 1 melon seed 的 live 参数扰动，并加入冻结高分 opening 对手。
- `A5`：melon 以 129.1/格·日为筛选锚点首位，但 E4 `param_grid`（`_E4_CROPS`）从未搜索（仅 WHEAT/CARROT）。
- `A4`：§A.1/A.3 的 hands 10–16 雇佣分析仍未经搜索；统一 E4 只覆盖 `hands ∈ {4,6,8}`，动物 winner 为 4 hands，不能外推更大 crew。
- `η` replay 校准未执行（§4.1，状态 open）。
- `ROUTING-GAP`：真实约束与 reward A/B 已完成，但 constrained greedy/Hungarian 均未晋级；后半程 task geometry、weed 路径和 deadline-aware 小窗口流仍开放。
- `LOGISTICS/交付`（2026-08-12）：附录 D ② 在线形态（中局显式 `DROP` 送达中央 shed、回收日终丢弃溢出）已穷尽——4 种门控变体对冠军头对头 24 局全回归（朴素 −8,757 / 价格门控 −257 / 对手感知 HARVEST −5,808 / 对手感知 DROP −534），均 `INCONCLUSIVE` 但 mean 不回归，不晋级。根因：固定吸收量共享盘 + 日终溢出丢弃的保护效应使"不交付"对强对手最优。真正 monetize 第二块地需"扩张田专用运输/分品销售 + 对手供给感知错峰"，非单纯更早送达。
- ~~`E6-CONSUMER`~~：曾晋升到 challenger（2026-08-12）——`sell_hold_products` 按品对手净卖出 withholding；Hungarian+cap1 对冠军头对头 8/8/8，统计上 `INCONCLUSIVE`。最新线上分数低于 Hungarian 版本，因此当前 `strategy.json` 已恢复 off；E6 只保留实验代码，不能视为已验证 champion。

### 实验：土地上限 A/B（2026-08-11）
- **问题**：顶级选手统一开 2 块地（3 象限 `['NW','NE','SW']`），我方被 `ANIMAL_MAX_EXTRA_LAND=1`（planner_day:94）+ 账本 `want=_land_winner_buy()=1` 双钉死在 1 块（2 象限 `['NW','NE']`）。直接放开上限能否增产？
- **方法**：进程内 monkeypatch `planner_day.ANIMAL_MAX_EXTRA_LAND=2` 且 `_land_winner_buy()=2`（同时放开两道天花板，不落仓库），vs PASS 与自博弈对照 seed 0–3。
- **结果**：第 2 象限（SW）**确实买到且中局已种上**（day20 总 tile 40→64、已种 25→41，无空田）；但收益**不升反降**——vs PASS 均值 `80384(cap1)→79016(cap2)`（−1.7%），自博弈 `101.6k→90.5k`（−11%）。
- **根因**：非「种不上/养不活」，而是**作物组合未随农场扩大而优化**——扩地后多出的 16 块田仍倒进已饱和的 MELON/WHEAT（MELON 吸收 ~150 单位即触底价），且 STRAWBERRY 仍被钉在 token 3、TOMATO 8，未做吸收感知的多样化；2000 地价 + 饱和边际产出无法回收。
- **结论**：**不能只抬上限**。土地是乘性杠杆，但必须先有「吸收感知的作物组合（含 STRAWBERRY）」才能 monetize 第 2 象限。→ 先做 P1（STRAWBERRY + 作物组合多样化），再在同一改动下重跑本 A/B；若 cap2 届时转盈，再捆绑抬 `ANIMAL_MAX_EXTRA_LAND` 与 `_land_winner_buy` 账本胜者参数。

#### P1 落地（2026-08-11）
- **改动**（`planner_day.decide` + `constants._CROP_PLANT_PRIORITY` + `scheduler_turn._crop_to_plant`）：
  - **STRAWBERRY 入组合**：1-land 维持回归安全值 3；2+ land 按 `extra = land−1` 扩为 `3 + 9·extra`（不再是 token 钉死 3）。
  - **MELON/TOMATO/CARROT 上限改为吸收感知**：MELON 钉死 26（仅 town center 吸收 ~1/天、~150 单位即触底价，多扩张只崩价）；CARROT `4·land + 4·extra`、TOMATO `8 + 2·extra`，随 land 数扩张而非倒进饱和带。
  - **per-plan 优先级**：scheduler 消费 `plant_priority`；采购端必须独立消费 `seed_priority`。旧实现只做了前者，`_allocate_seeds` 仍按固定 `_SEED_ORDER` 买种，导致文档所称的扩张田配比并未真正执行。本轮已接线并新增消费测试。
- **扩群实验未晋级**：顶尖 replay 的 day5–11 快速扩群被做成候选，但与旧渐进 target 的 5 seeds × 双座位直接对打只有 5/10 胜，平均 margin **+2,066.9**，最差 **−2,673**；按 mean/min 双门禁不进入 production。当前只保留同回合 structure commitment 修复和旧渐进 target；该修复曾把 seed0 对 PASS 的 golden 设为 **69,723**。但本轮后续**回退了该修复**（冠军头对头门禁证明保守 1/turn 上限反而拉低 mean 余额，且线上冠军含该修复的 `55422258=692.8` > 含该修复的下一轮 `55430463=680.2`），并将 `SELL_CAP_PER_TURN` 由 8 调至 16（"不节流"方向，冻结池门禁已证节流会回归），故**当前 shipped 候选** seed0 对 PASS 的 golden 为 **80,825**（见 `tests/t6_stress/test_degrade.py`）。
- **正式 cap1/2 配对重测**：5 seeds × 双座位 × reactive cap-1 champion 共 20 局；cap1/cap2 mean = **53,970.4/42,896.0**，min = **34,049/22,163**，cap2 在均值与下界均回退。cap2 峰值作物已达 55.9（cap1 为 38.4），故当前瓶颈已从“扩张田未执行”收敛为“路线、任务时序与销售未把增产变现”。
- **下一步**：保持 cap1 与渐进扩群 production 默认；将双扩地和条件化快速扩群作为 reopened 研究方向，先实现现金/市场条件、扩张田专用运输/销售与更晚的第二次融资窗口，再用相同 seed、座位和 reactive 对手重测。旧对 PASS A/B 仅保留为历史筛选，不再作为生产门禁。
