# Kaggriculture repository contract

This file is the timeless bootstrap contract for humans and coding agents. Keep it independent of dates, rankings, submission IDs, scores, active campaigns, and current strategy choices. Mutable state belongs in the documents named below.

## Evidence order

When sources disagree, investigate instead of copying the most convenient claim:

1. Pinned executable environment behavior and focused deterministic tests.
2. Pinned environment source and repository code/configuration.
3. Audited replay/catalog evidence with explicit provenance and time scope.
4. Competition documentation and staff statements.
5. Repository narrative documents and external analysis.

Replay correlation is not counterfactual value. Public leaderboard score is a dynamic external observation, not a mechanism proof. Documents are maintained models, not authority over executable behavior.

## Time scope of external evidence

Every external observation carries a capture time, and the opponent pool of this competition turns over fast: a measured leaderboard top-10 was found to have **complete turnover within a few weeks**, with every tracked team losing a large share of its score. Recorded snapshots live in `replay_catalog/references/leaderboard-*.json`, and the dated figures belong in `docs/RESEARCH.md`. The cause is **not verified**: global Bradley-Terry re-estimation, those teams still generating episodes, and a strengthening field all produce the same observation. State the observation; do not assert a single mechanism without a test.

Rules:

1. Any external evidence committed under `replay_catalog/references/` must carry `captured_at` (ISO 8601 with timezone), `source` (the exact command), and `kind`. Evidence missing any of these must not be cited, and catalog audit should fail closed.
2. When citing external evidence, always state the capture time together with the figure. Never quote a number without its timestamp.
3. Leaderboard snapshots and top-tier opponent pools are valid for a short window defined in `docs/REPLAY_GOVERNANCE.md`. Older snapshots must be labelled `STALE:<n>d`, and any conclusion built on them must state which parts survive without that snapshot.
4. Conclusions should rest primarily on **our own distribution** (win rate, CV, tail fraction over public episodes) and treat external comparison as an order-of-magnitude reference, not as the deciding test. That keeps the core claim standing when the comparison set goes stale.
5. **Engine facts do not expire.** Pricing formulas, shop cadence, land prices, and other behavior pinned by `kaggle_environments` stay valid as long as the pin does. What goes stale is the opponent pool, not the engine. Do not re-derive engine facts merely because a snapshot is old.
6. Re-sample the leaderboard before writing any "gap versus the leader / top tier" claim, and again close to the final submission deadline. Preserve prior snapshots as separate dated files instead of overwriting them, so turnover stays measurable.

## Bootstrap reading order

1. Read this file completely.
2. Read `docs/COMPETITION_OVERVIEW.md` sections 1 and 3 for the task and scoring frame.
3. Read `docs/RESEARCH.md` sections 1 and 2 for current state and active conclusions.
4. For research or planning work, read the selected card in `docs/RESEARCH.md` and its stable contract in `docs/PROBLEM_MAP.md`.
5. Read only the relevant sections of `docs/BLUEPRINT.md`, `docs/MODELING.md`, and `docs/TESTING.md` for the requested change.
6. Search `docs/EXPERIMENT_HISTORY.md` by experiment ID, commit, submission ID, or hypothesis. Do not read it front-to-back and do not treat archived decisions as current authorization.

An optional operator-local cache may exist at `~/.workbuddy/KAGGRICULTURE_STATE.md`. It is not in Git and is not citable. If it disagrees with `docs/RESEARCH.md`, ignore the cache. Do not copy it into `docs/`.

Before changing behavior, inspect Git status and recent commits, identify the production entrypoint and its actual configuration dependencies, and verify that narrative claims match implementation. `src/agent/params/strategy.json` configures the legacy policy only. Before replay conclusions, audit the relevant catalog. Before an online action, query current submission state and limits; never infer them from prose.

## Competition terminology

Use these terms consistently. Do not use bare `champion` in current-state prose:

- `incumbent`: our frozen, recoverable, best reliable submission lineage used as the promotion and latest-two safety anchor. It need not have the highest current dynamic public score.
- `incumbent restore`: an exact rebuild or resubmission of the incumbent lineage to restore a latest-two safety slot. It is not a challenger or a strategy improvement.
- `challenger`: an experimental candidate that has not replaced the incumbent, including an uploaded candidate still awaiting a meaningful public convergence window.
- `production`: the behavior exposed by root `main.py`. It may differ from the incumbent artifact; legacy configuration does not configure this entrypoint.
- `control`: the baseline preregistered for one experiment. Always qualify it, for example `production control` or `incumbent control`.
- `leaderboard leader`: the team or submission currently ranked first on the public leaderboard, always accompanied by an observation time because the ranking is dynamic.
- `reference-top` or `top-tier reference`: an external high-quality strategy, replay, or derived archetype used for research. It is not necessarily the current leaderboard leader and is not a closed-loop oracle.
- `competition winner`: the official first-place finisher after final evaluation. Do not use this term while the competition is ongoing.

Historical documents and immutable ledger rows may contain `champion`. Unless they explicitly mean the global leaderboard leader or final competition winner, interpret that legacy term as `incumbent`. Avoid `online champion`, which is ambiguous between our best live submission and the global leaderboard leader.

## Document ownership

- `docs/COMPETITION_OVERVIEW.md`: stable rules, environment facts, and scoring semantics.
- `docs/MODELING.md`: mechanisms, mathematical models, evidence boundaries, and durable conclusions.
- `docs/PROBLEM_MAP.md`: stable subproblem contracts: inputs, outputs, information boundaries, oracles, task-specific metrics, budgets, and dependencies. It contains no current experiment state.
- `docs/BLUEPRINT.md`: current implementation contracts, dependencies, gates, and readiness.
- `docs/RESEARCH.md`: the only current, dated research-state index: hypothesis, preregistration, evidence, decision, and next question.
- `docs/EXPERIMENT_HISTORY.md`: append-only archive. Completed campaigns and superseded reports live here.
- `docs/SUBMISSIONS.md`: one immutable ledger row per actual upload plus one evidence-backed review per strategy artifact. Exact resubmits and same-strategy rebuilds remain separate ledger rows but share a review.
- `docs/REPLAY_GOVERNANCE.md`: replay provenance, retention, synchronization, evidence freshness/validity windows, and audit rules only.
- `docs/PERSPECTIVES_ANALYSIS.md`: hypothesis generator; it does not authorize implementation or promotion.
- `docs/TESTING.md` and `docs/SUBMIT_CHECKLIST.md`: verification and release contracts.
- `replay_catalog/` and `src/agent/experiments/results/`: auditable evidence, not narrative truth.

Do not create dated takeover, audit, gap, status, or review documents. If a genuinely new document is required, first define its owner, single responsibility, update trigger, lifecycle, relationship to existing sources, and retirement condition in `docs/BLUEPRINT.md`.

## Repository map

- `main.py` is the submission entry point.
- `src/agent/` retains the legacy policy pipeline; `src/agent/params/` configures that policy. `legacy_main.py` explicitly selects it; default packages contain root `main.py` plus `actions.json` and `LICENSE.txt`.
- `src/agent/ledger/` is the single source for economic/accounting derivations.
- `tools/` is offline-only evaluation, replay, packaging, and audit tooling.
- `tests/t0_*` through `tests/t6_*` are the layered verification suite.
- `replay/` is gitignored raw data; `replay_catalog/` contains tracked manifests and derived evidence.

## Non-negotiable runtime rules

1. The package exposes `agent()` through root `main.py`; no absolute paths. Production shop-router-0909 also ships `actions.json` and Apache `LICENSE.txt` at the archive root.
2. Respect the per-turn and total overage budgets. No online search, MCTS, model fitting, or large-model inference.
3. ONLINE code contains no assertions as control flow; on unexpected input, return a schema-valid safe fallback.
4. NW starts unlocked; paid quadrants follow the engine's frozen land order. Do not infer land semantics from informal names.
5. Production parameters may consume only provenance-qualified values. `provisional` values are research-only.
6. When a capability becomes verified, rebuild dependent ledger rows before allowing production consumption.
7. Online code must not read credentials, access the network, write files, or depend on dev-only environment variables.
8. Opponent estimates and learned values remain observation/experiment inputs until a preregistered closed-loop gate promotes a consumer.
9. Do not review OSS notebook licenses, write license-review documents, or block opponent play, isolated packaging, or upload on a license field. Closed-loop paired gates, package audit, and `submission_guard` still apply.
10. Kaggle CLI and other network tools inherit the operator proxy. Do not set `NO_PROXY`/`no_proxy`, and do not strip `HTTP_PROXY`/`HTTPS_PROXY`. A hung submit is not authorization to bypass the proxy.
11. Isolated public-agent copy uploads are not ML experiments. Do not invent train/validation/holdout or run overnight paired panels to copy a notebook into `sub.tar.gz`. Required: identity fingerprint vs PASS, package smoke, `submission_guard`, live limits/latest-two. The paired gate for **our** policy changes defaults to 8/8/8 H2H (see `EVAL-01`), not 64-seed overnight matrices.

## Change and experiment discipline

- Preserve unrelated user changes. Never rewrite pushed history or force-push unless explicitly requested.
- `main` is the current integration and handoff branch. Treat it as the only current repository truth unless the user explicitly names another branch.
- Short-lived experiment branches use `exp/<os>/<topic>`, where `<os>` is the machine class that ran the experiment, for example `exp/win/q56-signal-distill` or `exp/mac/replay-audit`. Do not continue new work on legacy `codex/*`, `windows-*`, or ad hoc campaign branches after their results have been merged or archived.
- Create every new experiment branch directly from the latest fetched `origin/main`. Never start a card from another `exp/*` branch or merge `main` into a completed experiment branch in order to continue research; selectively transplant audited assets instead.
- Completed campaigns with unique evidence use annotated tags `archive/<os>/<topic>` and no long-lived branch. Submission artifacts use `sub/YYYY-MM-DD-<slug>-<submission-id>`; baselines use `baseline/<name>`. Commit subjects, branch names, tag names, and tag messages must be English.
- Online submission milestones are annotated Git tags, not long-lived branches. Use `sub/YYYY-MM-DD-<slug>-<submission-id>` for each actual upload. If two submissions are the same rebuilt package or lineage, keep two submission tags pointing to the relevant source commit and state the shared package lineage in both tag messages.
- One experiment should produce one logical milestone: preregistration, implementation, result artifacts, decision, and documentation update.
- One experiment branch may execute exactly one research card. A card may contain preregistered staged gates, but after that card reaches a decision the branch must stop; proposing or executing another card requires a new branch and a fresh portfolio selection.
- A normal experiment may use at most these milestone commits: `prereg(...)`, `experiment(...)`, and `record(...)`. Small experiments should be a single `experiment(...)` commit containing preregistration, implementation, result, and decision. Docs-only commits on `main` are reserved for actual submission ledger updates or completed experiment archival; do not commit prompt tweaks, wording-only restatements, or intermediate logs to `main`.
- Preregistration must exist before candidate implementation or outcome-bearing runs. If this is missed, do not backfill a fake preregistration: label the work `UNREGISTERED_POSTHOC`, preserve the observed artifacts, and restrict conclusions to the tested implementation. Such work cannot authorize promotion, holdout access, or closure of an architecture family.
- Production defaults remain unchanged when an experiment fails. OFF-path experimental hooks must also prove no-op behavior.
- Train, validation, and holdout must be preregistered and disjoint. Do not inspect holdout to tune thresholds. Default EVAL-01 size is **8/8/8 seeds**, dual seat, H2H vs the frozen control, wall clock **≤ 20 minutes**. Do not default to 64-seed multi-opponent overnight panels.
- Open-loop replay is suitable for calibration and stress tests, not paired win-rate claims.
- A new **policy** submission requires the repository's strict paired gate, zero crash/illegal actions, performance compliance, package audit, and a frozen recoverable incumbent in the latest-two policy. An **isolated public-agent copy** uses identity fingerprint, package smoke, and `submission_guard` instead of a three-split Wilson panel.
- Before upload, run the fail-closed submission guard with the canonical package hash and a fixed-probe behavior fingerprint. An exact or behavior-equivalent artifact is not a challenger. An incumbent restore is allowed only when the current latest-two no longer contains the frozen incumbent; daily slot rotation is forbidden.
- After upload, wait at least 2 hours on the UTC wall clock from the CLI `date` (convert +8 for Beijing; never treat a bare CLI clock as local) and enough public matches. Do not rotate on minute-scale score movement. A first public loss does not lock that submission's publicScore: later wins can still raise Bradley-Terry (operator observation, 2026-09-10: `56114304` lost early to Kobe BRYANT then recovered). An early spike also does not authorize rotation.
- Credentials and raw replay never enter Git. Remote experiment branches may push reproducible code, manifests, derived results, and documentation.

## Review, planning, and rolling targets

- For a code review, inspect Git status and recent commits, production configuration, submission tags, the relevant module boundaries, OFF-path behavior, and the matching test layers before reading historical narrative.
- A research implementation starts from one `PLAN_READY` card in `docs/RESEARCH.md`. The card must reference `docs/PROBLEM_MAP.md` and specify its hypothesis, inputs/outputs, code scope, data splits, task-appropriate metrics, gates, compute/memory limits, stop conditions, and deliverables.
- Every research card must declare `class` as `FOUNDATION`, `DIAGNOSTIC`, or `PRODUCTION_CANDIDATE`, plus `submission_capable` and `distance_to_upload`. Only a `PRODUCTION_CANDIDATE` card may advance automatically from its preregistered internal gates into release verification and upload; the other classes must stop and report their decision.
- In plan mode, map plan steps directly to that card's acceptance criteria. If required fields are missing, report the card as `DRAFT` or `BLOCKED`; do not invent thresholds or begin implementation.
- After two consecutive decided `FOUNDATION` or `DIAGNOSTIC` cards, do not mark another non-production card `PLAN_READY` automatically. The next action must be a `PRODUCTION_CANDIDATE`, `STOP_AND_REPORT`, or an explicit request for portfolio/synthesis approval.
- At the end of every research goal, re-evaluate the portfolio from current evidence. Record the decision on the completed card and leave exactly one highest-priority next card as `PLAN_READY`, or explicitly record why no card is ready. The next card must solve the current bottleneck; it must not inherit the previous lane merely for continuity.
- A completed implementation does not imply a solved subproblem. Task-level acceptance is necessary; production promotion still requires the closed-loop gate in `EVAL-01`.

## Verification

Run checks proportionate to the change. Submission-affecting changes require the full release set:

```bash
pytest -q
python tools/boundary_scan.py
python tools/smoke720.py
python tools/print_build_id.py
python tools/run_episode.py --p0 <agent-a> --p1 <agent-b> --seed <seed>
python tools/package.py
```

Before submission or replay analysis, audit the relevant `replay_catalog/*.json` using the repository replay tools. Read `docs/TESTING.md` before changing mechanism parsing, state, fallback, scheduling, market behavior, or packaging boundaries.

## Recording outcomes

- Update `docs/RESEARCH.md` while a question is current; include evidence paths and time scope.
- Update `docs/MODELING.md` only when a durable mechanism, evidence boundary, or strategic conclusion changes.
- Update `docs/PROBLEM_MAP.md` only when a stable subproblem boundary, interface, oracle, metric family, budget class, or dependency changes.
- Update `docs/BLUEPRINT.md` only when an implementation contract, dependency, gate, or readiness state changes.
- Add one row to `docs/SUBMISSIONS.md` only after an actual upload; update its artifact review only from audited evidence. Mark old submissions without sufficient evidence `LEGACY_NO_REVIEW` rather than reconstructing a narrative.
- Archive completed campaign detail in `docs/EXPERIMENT_HISTORY.md`; do not duplicate it across current documents.

At handoff, leave the worktree understandable: current conclusions aligned with code, validation recorded, relevant changes committed, and any required remote synchronization command stated for the user to run.
