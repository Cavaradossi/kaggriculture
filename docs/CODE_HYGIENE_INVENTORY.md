# Code hygiene inventory

This file owns the legacy Hungarian tree's KEEP_ARCHIVE and rename inventory.
Update it when the production path or removal gate changes; current experiments
belong in RESEARCH.md. The historical rename phases below are closed and do not
authorize new cleanup. Retire the inventory only when no supported legacy or
recovery consumer remains, after the removal gate has passed.

## Baseline

- Production path is root `main.py` shop-router-0909 plus `actions.json` and Apache `LICENSE.txt`. The Hungarian tree `src/agent/` (`policy → planner_day → scheduler_turn / market_planner`) is KEEP_ARCHIVE comparison code; it does not configure production.
- Hungarian-era rename phases listed below are closed. This file is not a current-status report.
- Parameters in `src/agent/params/strategy.json` configure the legacy policy only.
- Existing user evidence files remain outside hygiene deletions. KEEP_ARCHIVE still forbids deleting `src/agent/` modules or catalog records for cleanliness.

## Rename classes

### SAFE_RENAME

Private helpers and local variables in the production path whose names do not appear in tests, tools, dynamic imports, serialized data, or evidence. A rename must update all source references and preserve the production fingerprint.

### COMPAT_RENAME

Private symbols imported by tests or offline tools, such as policy session helpers. Rename the implementation, update first-party callers, and retain a clearly documented alias only when removing it would break a stable test hook or replay tool.

### KEEP_ARCHIVE

Feature-layer keys and constants (`e6`, `q56`, `v2`), experiment specs/results, replay catalog records, `l0_starter`, ledger modules, and submission/recovery tooling. These identifiers are provenance or governance keys, not ordinary business names.

## Removal gate

No file is removed unless `rg` and `git grep` show no effective reference, dynamic loading and packaging have been checked, the file is not provenance evidence, and the full release verification remains green.

`tools/code_hygiene_audit.py` provides a repeatable read-only inventory. Its output is advisory: zero textual references do not override dynamic import, packaging, or provenance checks.

## Historical Phase-Two Order

1. `policy.py`: session/profile lifecycle names and private state helpers.
2. `planner_day.py`: local plan and market decision names.
3. `scheduler_turn.py`: task/assignment locals.
4. `market_planner.py`, `state_parser.py`, `strategy.py`: only unambiguous private names.

Experiment identifiers and public action/configuration names remain unchanged.

## Reference audit snapshot

The 2026-09-06 audit found 165 private functions/classes in `src/agent`. The following are explicit KEEP_ARCHIVE or COMPAT_RENAME examples because they are referenced by tests, offline tools, dynamic loading, or governance records:

| Symbol family | Evidence boundary | Classification |
|---|---|---|
| `policy._Session`, `policy._SESSIONS` | cross-turn state and tests | COMPAT_RENAME |
| `strategy.L_*` including `E6`, `Q56`, `V2` labels | serialized configuration and experiment records | KEEP_ARCHIVE |
| `ledger.*` private helpers | accounting source and differential tests | KEEP_ARCHIVE |
| `market_planner.*`, `planner_day.*`, `scheduler_turn.*` | legacy Hungarian path plus layered tests | SAFE_RENAME only per function |
| `l0_starter`, `opening_book`, `e6_consumer`, `market_impact`, `meta_controller` | explicit test/offline entry or guarded feature layer | KEEP_ARCHIVE |

Short names such as `c`, `j`, `st`, `q`, `idx`, and coordinate pairs are not automatically safe to replace: each occurrence must be reviewed in its enclosing function because several represent distinct domains (crop, task, state, quantity, or index).

## Final pre-stage-four sweep

Completed 2026-09-06 on the then-production Hungarian implementation, now legacy. Renamed the remaining unambiguous locals in `state_parser.py` and the assignment-cache index map in `scheduler_turn.py`. No removable compatibility alias remained after source/test/tool audit. Historical release verification stayed green: 561 passed, boundary scan OK, SMOKE720 AGENT OK, PACKAGE OK; seed-0 reward remained 149519.0. The resulting package hash was `d75d366c05107463f43480e32ab7eda75db4fab939dbd00bbd2af6821017b962`. These results do not describe or verify the current root production package.

## Stage-three deletion record

Removed `tools/_e5_debug.py` and `tools/_e5_quicktest.py` on 2026-09-06. Both had zero effective references in `src`, `tests`, `tools`, `docs`, replay metadata, or packaging inputs. The still-referenced `_e5_joint_game.py` and `_route_zone_game.py` remain. Full tests, boundary scan, 720 smoke, and package verification passed after removal.
