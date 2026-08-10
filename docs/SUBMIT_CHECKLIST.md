# SUBMIT_CHECKLIST（每次提交前逐项勾）

- [ ] `python tools/print_build_id.py` 记录 BUILD_ID（四段式：VERSION+VCS7.CAPS_SHA8.LEDGER_SHA8.BUDGET_SHA8）
- [ ] T0–T6 对应强制集全绿（`.venv/bin/python -m pytest tests -q` → 当前 333 passed）
- [ ] `python tools/boundary_scan.py` 通过（导入方向 + `LAYER` 一致性门禁）
- [ ] `python tools/smoke720.py` 720 满、0 Error、终局可清算
- [ ] 打包冒烟：`python tools/package.py` 生成 `sub.tar.gz`，校验根目录 `main.py`、无越界成员、无 `__pycache__`（PACKAGE OK；当前 62.9 KiB / 44 members）
- [ ] `python tools/perf_baseline.py` 记录性能基线（p50/p95/p99、overage、fallback 计数）
- [ ] 已知缺口已写入 `SUBMISSIONS.md`：E4 crop-only 筛选完成但动物-fertilizer live 核心尚未进入统一时间线；E5 已排除 cap=2、0/1 动态门禁仍开放；E6 消费者尚待消融；A5、η、终局物流和在线匹配 reward A/B 仍开放
- [ ] 出包：**使用 `python tools/package.py`，禁止手搓 `tar`**（手搓 `tar -czf sub.tar.gz main.py src` 会带入 `__pycache__` 且缺 `package.py`/`perf_baseline.py`，与 PKG-003 绝对路径扫描冲突）
