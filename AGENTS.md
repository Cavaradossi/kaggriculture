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

0. If the competition has closed, read the repository-root `ARCHIVE.md` first: it carries the final standing, what was retained or removed, where the off-repository archive lives with its checksums, and the disabled scheduled tasks. Everything below then reads as history rather than as live state.
1. Read this file completely. If you are picking the work up cold, read `docs/HANDOVER.md` next: it is the single entry point, and it names the decided route (`docs/ROUTE.md`) and the re-test blacklist (`docs/CLOSED_AXES.md`) that every other document defers to.
2. Read `docs/COMPETITION_OVERVIEW.md` sections 1 and 3 for the task and scoring frame.
3. Read `docs/RESEARCH.md` sections 1 and 2 for current state and active conclusions.
4. For research or planning work, read the selected card in `docs/RESEARCH.md` and its stable contract in `docs/PROBLEM_MAP.md`.
5. Read only the relevant sections of `docs/BLUEPRINT.md`, `docs/MODELING.md`, and `docs/TESTING.md` for the requested change.
6. Search `docs/EXPERIMENT_HISTORY.md` by experiment ID, commit, submission ID, or hypothesis. Do not read it front-to-back and do not treat archived decisions as current authorization.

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
- `docs/ROUTE.md`: the route the operator has decided on, stated once: its reinforcement-learning formalization, data contract, gate chain, budget, and stop conditions. For route work it replaces a per-card preregistration file.
- `docs/CLOSED_AXES.md`: re-test blacklist, one row per axis already closed with numbers, its verdict, card id and evidence path. Nothing may re-open a row on its own.
- `docs/HANDOVER.md`: the single cold-start entry for whoever picks the work up. Rules, instruments and command spellings only; every current reading comes from the file or command it names.
- `docs/TESTING.md` and `docs/SUBMIT_CHECKLIST.md`: verification and release contracts.
- `replay_catalog/` and `src/agent/experiments/results/`: auditable evidence, not narrative truth.

Do not create dated takeover, audit, gap, status, or review documents. If a genuinely new document is required, first define its owner, single responsibility, update trigger, lifecycle, relationship to existing sources, and retirement condition in `docs/BLUEPRINT.md`.

## Repository map

- `main.py` is the submission entry point.
- `src/agent/` retains the legacy policy pipeline; `src/agent/params/` configures that policy. `legacy_main.py` explicitly selects it; default packages contain root `main.py` plus `actions.json` and `LICENSE.txt`.
- `src/agent/ledger/` is the single source for economic/accounting derivations.
- `tools/` is offline-only evaluation, replay, packaging, and audit tooling. Most scripts are one-off probes for a single research card rather than reusable instruments, and some reusable instruments exist only on unmerged branches. Read `docs/BLUEPRINT.md` §4.1 before writing a new script, and reuse `winrate_gate.seed_cluster_summary`, `winrate_gate.wilson_ci`, and `oss_ladder.cluster_margins` rather than re-implementing a statistic.
- `tests/t0_*` through `tests/t6_*` are the layered verification suite.
- `replay/` is gitignored raw data; `replay_catalog/` contains tracked manifests and derived evidence. `.research/` and `.scratch/` are gitignored working stores for day archives, extracted observation/action rows and probes in progress; nothing in them is evidence anyone may cite without registering it first.

## Non-negotiable runtime rules

1. The package exposes `agent()` through root `main.py`; no absolute paths. Production shop-router-0909 also ships `actions.json` and Apache `LICENSE.txt` at the archive root.
2. Respect the per-turn and total overage budgets. No online search, MCTS, model fitting, or large-model inference.
3. ONLINE code contains no assertions as control flow; on unexpected input, return a schema-valid safe fallback.
4. NW starts unlocked; paid quadrants follow the engine's frozen land order. Do not infer land semantics from informal names.
5. Production parameters may consume only provenance-qualified values. `provisional` values are research-only.
6. When a capability becomes verified, rebuild dependent ledger rows before allowing production consumption.
7. Online code must not read credentials, access the network, write files, or depend on dev-only environment variables.
8. Opponent estimates and learned values remain observation/experiment inputs until a preregistered closed-loop gate promotes a consumer.
9. A public candidate screen with no losing observation against every opponent is
   `SATURATED_NO_RESOLUTION`: retain raw summaries for diagnosis, but do not rank
   candidates or emit an acceptance/promotion conclusion from that panel.

## Sprint regime

Before the final submission deadline the operator may declare a sprint window together with one named route.
While the window is open, this section decides which process rules bind; the window's dates, the declared
route, its gate chain and its budget live in `docs/ROUTE.md` alone. When the window closes, every default in
the sections below applies again, and a conclusion produced under the regime states that it was. If local
`main` is ahead of `origin/main`, the rule about branching from the latest fetched `origin/main` cannot be
satisfied against the documents you were sent to read: start the branch from the local handover commit, say
so in the branch's first record, and ask the operator to push.

The unit of sprint work is a task brief, which replaces the research-card ceremony. A brief is three lines
recorded in the route section of `docs/RESEARCH.md` before any outcome-bearing run: the single change, the
frozen control it is measured against, and the stop condition. That brief is this regime's preregistration,
so a brief written after the runs is still `UNREGISTERED_POSTHOC` and still bars promotion. The intent of the
rule that a branch may execute exactly one research card carries over unchanged: one branch, one brief, and
the branch stops once the brief is decided.

Suspended while the window is open: preregistration field count and schema certification, the portfolio
pacing and re-evaluation rituals, experiment-history indexing, document-ownership paperwork, stale-snapshot
resampling, capability tri-state gating, replay retention tiers, and the milestone-commit count and naming
limits. Re-opening an axis that `docs/CLOSED_AXES.md` closes with numbers is not a brief: it requires the
operator's decision to re-order the portfolio.

The regime suspends paperwork, never a gate. These bind exactly as written: the non-negotiable runtime rules
above; the paired promotion gate with its frozen promotion control; the requirement that Only a `PRODUCTION_CANDIDATE`
task advance from its internal gates into release verification and upload; the fail-closed submission guard;
the full release verification set; and the rule that every recorded decision carries its measured numbers,
evidence paths and caveats.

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
- Naming follows the repository's own route vocabulary, and one card keeps one form end to end. Commit subjects are `type(scope): summary` in English, imperative, at most 72 characters, one clause. `type` is one of `prereg`, `experiment`, `record`, `docs`, `fix`, `chore`. `scope` is the lane anchor it belongs to, taken from the route sections of `docs/EXPERIMENT_HISTORY.md`: `planning`, `selector`, `learning`, `market`, `oss`, `foundation`, plus `submissions` and `tools`. The RL lane is scoped `learning` and the plan-generation lane is scoped `planning`; do not alternate between `rl`/`learning` or `strategy`/`planning`, and do not scope a commit by card number, artifact id or sub-topic.
- Measured numbers, decisions and caveats belong in the commit body, one fact per line, with the body naming the card id (`CARD-<TOPIC>-YYYYMMDD`) and the evidence path. Card ordinals live only in `docs/RESEARCH.md`, never in a subject, branch name or tag name, because a portfolio re-evaluation renumbers them.
- One card reuses one kebab-case `<topic>` token in every place it appears: branch `exp/<os>/<topic>`, tag `archive/<os>/<topic>`, preregistration file, results directory, and the summary's object phrase. Do not rename a topic mid-card and do not introduce a second token for the same work.
- Within a lane, write identifiers the same way: `gate 1`, `band 960000`, `step 648`, `16 clusters`. Never mix digits with spelled-out ordinals in one subject, and never mix the two spellings of a gate across its preregistration, experiment and record commits.
- Preregistration must exist before candidate implementation or outcome-bearing runs. If this is missed, do not backfill a fake preregistration: label the work `UNREGISTERED_POSTHOC`, preserve the observed artifacts, and restrict conclusions to the tested implementation. Such work cannot authorize promotion, holdout access, or closure of an architecture family.
- Production defaults remain unchanged when an experiment fails. OFF-path experimental hooks must also prove no-op behavior.
- Train, validation, and holdout must be preregistered and disjoint. Do not inspect holdout to tune thresholds.
- Open-loop replay is suitable for calibration and stress tests, not paired win-rate claims.
- A new submission requires the repository's strict paired gate, zero crash/illegal actions, performance compliance, package audit, and a frozen recoverable incumbent in the latest-two policy.
- Before upload, run the fail-closed submission guard with the canonical package hash and a fixed-probe behavior fingerprint. An exact or behavior-equivalent artifact is not a challenger. A ledger `role=incumbent restore` row is a historical fact, not an upload order. Restore only if the operator names the registry `current_incumbent_artifact_id` in the same request, latest-two lacks that lineage, the package hash matches, the artifact is not `RETIRED_LEGACY`, and `--confirm-restore` is set. Do not infer restore from `champion-lineage.json` or an old table row. Daily slot rotation is forbidden.
- After upload, wait at least 2 hours on the UTC wall clock from the CLI `date` (convert +8 for Beijing; never treat a bare CLI clock as local) and enough public matches. Do not rotate on minute-scale score movement. A first public loss does not lock that submission's publicScore: later wins can still raise Bradley-Terry (operator observation on an isolated-package challenger: it lost an early public game then recovered through later wins). An early spike also does not authorize rotation.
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

Run checks proportionate to the change. Use the project environment's interpreter for every command
below (`.venv/Scripts/python.exe` on Windows, `.venv/bin/python` elsewhere); a bare `python` usually has no
`kaggle_environments`, and `conftest.py` stops collection for exactly that reason. Submission-affecting
changes require the full release set:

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

At handoff, leave the worktree understandable: current conclusions aligned with code, validation recorded, relevant changes committed, `tools/handover_pointer_check.py` reporting no uncommitted or dangling citation, `tools/print_build_id.py` reporting no `-dirty` suffix, and any required remote synchronization command stated for the user to run.
