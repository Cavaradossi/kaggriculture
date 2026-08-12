# SUBMIT_CHECKLIST（每次提交前逐项勾）

- [x] `python tools/print_build_id.py` 记录 BUILD_ID（四段式：VERSION+VCS7.CAPS_SHA8.LEDGER_SHA8.BUDGET_SHA8；提交后以 clean Git SHA 重打）
- [x] T0–T6 对应强制集全绿（`.venv/bin/python -m pytest tests -q`；测试数量随套件变化，以实际输出为准）
- [x] `python tools/boundary_scan.py` 通过（导入方向 + `LAYER` 一致性门禁）
- [x] `python tools/smoke720.py` 通过根目录 `main.py` 运行真实 submission agent，720 满、0 Error、非默认 PASS
- [ ] 胜率门禁（**行为改动后必跑**）：严格模式下 `python tools/winrate_gate.py --mode file --opponent <champion/main.py> --baseline-json <champion.json> --require-better` 必须判定 `STRICTLY_BETTER`；`INCONCLUSIVE` 只能保留为 challenger，不得覆盖 champion/latest-2
- [x] 打包冒烟：`python tools/package.py` 生成 `sub.tar.gz`，校验根目录 `main.py`、无越界成员、无 `__pycache__`（2026-08-12：PACKAGE OK；71.6 KiB / 41 members）
- [x] `python tools/perf_baseline.py` 记录性能基线（2026-08-12：cold 25.6ms；normal p99 2.92ms；day-boundary p99 0.88ms；status DONE/DONE）
- [x] 已知缺口已写入 `SUBMISSIONS.md`：E4/E5 已关闭；E6 消融关闭但消费者默认 off；routing A/B 完成但生产仍 legacy；A5、A4、η 和后半程路线/市场模型仍开放；终局物流与 day-29 雇工浪费已修复
- [x] 出包：**使用 `python tools/package.py`，禁止手搓 `tar`**（手搓 `tar -czf sub.tar.gz main.py src` 会带入 `__pycache__` 且缺 `package.py`/`perf_baseline.py`，与 PKG-003 绝对路径扫描冲突）
- [x] 复盘治理门禁：catalog 覆盖 Kaggle API 当前 episode window；历史窗口外的已留存 episode 允许存在；catalog 审计通过后再做 retention。不得把 API 窗口当作生命周期全量
- [x] 提交前读取官方额度：`.venv/bin/kaggle competitions submission-limits kaggriculture --json`；同步时记录 `episode_listing_scope=latest_api_window`
- [x] 历史版本 lineage：`55422258` 对应 `bdb5889` / `sub/2026-08-11-b` / catalog BUILD_ID；本轮提交 commit 与 package SHA-256 在锁版或 live 提交时另行记录，最后两次 submission 槽位不得被未经验证的实验覆盖
