# SUBMIT_CHECKLIST（每次提交前逐项勾）

- [ ] `python tools/print_build_id.py` 记录 BUILD_ID（四段式：VERSION+VCS7.CAPS_SHA8.LEDGER_SHA8.BUDGET_SHA8）
- [ ] T0–T6 对应强制集全绿（`.venv/bin/python -m pytest tests -q` → 当前 266 passed）
- [ ] `python tools/boundary_scan.py` 通过（导入方向 + `LAYER` 一致性门禁）
- [ ] `python tools/smoke720.py` 720 满、0 Error、终局可清算
- [ ] 打包冒烟：`python tools/package.py` 生成 `sub.tar.gz`，校验根目录 `main.py`、无越界成员、无 `__pycache__`（PACKAGE OK；当前 39.0 KiB / 38 members）
- [ ] `python tools/perf_baseline.py` 记录性能基线（p50/p95/p99、overage、fallback 计数）
- [ ] 已知缺口已写入 `SUBMISSIONS.md`（INV-011/LED-001、E2E-003/004 误标、A4/A5、η replay 未校准；INV-004/CAP-005/006/INV-002 本轮已关闭、ledger/build.py 经证据关闭；E4/E5/E6 已于 2026-08-10 基于 1.32.6 重验翻回 `done`）
- [ ] 出包：**使用 `python tools/package.py`，禁止手搓 `tar`**（手搓 `tar -czf sub.tar.gz main.py src` 会带入 `__pycache__` 且缺 `package.py`/`perf_baseline.py`，与 PKG-003 绝对路径扫描冲突）
