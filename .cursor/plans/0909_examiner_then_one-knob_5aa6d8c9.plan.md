---
name: 0909 examiner then one-knob
overview: "Keep production 0909 as the incumbent. Spend a few hours on a bounded 0909-vs-family-representative arena (Codex case 2: rerank loadable examiners), including Guru as its own IsolatedFileAgent, then pick one ECON/SCHED/MARKET knob that can flip L→W. Do not copy overlays, run a full family tournament, or upload without that closed-loop gate."
todos:
  - id: branch-prereg
    content: "From origin/main: exp/win/0909-examiner-arena; prereg + seed 4832-4839 + un-alias Guru before any games"
    status: completed
  - id: guru-extract
    content: Extract Guru to gitignored IsolatedFileAgent; seed-0 vs PASS digest must differ from 0909; skip if unloadable
    status: completed
  - id: arena-run
    content: 0909 vs Tschinkel, aurax7, seven-turn, Market-Smart, King control, Guru; 8 seeds both seats; JSONL checkpoint
    status: completed
  - id: public-l
    content: Taxonomy of 56146840 31 public L for cash/hire/wheat/animal-SELL coupling; not cow-escape oracle
    status: completed
  - id: decide-next
    content: DECIDED_ACCEPT_DIAGNOSTIC; name exactly one PRODUCTION_CANDIDATE unique change or STOP_AND_REPORT why none
    status: completed
isProject: false
---

# Keep 0909, rank examiners, then one L→W knob

Deadline is **2026-09-30 23:59 UTC**. Latest-two must keep frozen shop-router-0909 (`56146840`). CLI `captured_at` **2026-09-11T03:05:27Z** publicScore **2204.4**; leaderboard `captured_at` **2026-09-11T03:07:02Z** SpaTaro **3141.8**. That ~900 BT gap is not a license to splice Guru or run a notebook census. One overlay bundle will not “win the contest”; the only path that can still compound before freeze is: **keep the incumbent, learn who actually beats 0909 on W/D/L, change one coupled mechanism, require L→W, then maybe repeat**.

Guru is in family `tape-shoprouter-first2shops144-plan648-13` and is **not** production 0909. King arena never played Guru. Author fresh 72 games (unrerun) had **0 W/L flips**. The missing fact is 0909 vs Guru IsolatedFileAgent, plus a short rerank of **already loadable** family representatives.

```mermaid
flowchart TD
  keep[Keep 0909 incumbent]
  arena[DIAGNOSTIC: 0909 vs family reps]
  audit[Public 31L taxonomy]
  pick[Name one unique change]
  card[PRODUCTION_CANDIDATE from origin/main]
  gate["Screen then Wilson: L to W"]
  upload[Upload only if cross-family gate]
  keep --> arena
  keep --> audit
  arena --> pick
  audit --> pick
  pick --> card
  card --> gate
  gate -->|pass| upload
  gate -->|fail| pick
```

## Constraints (do not reopen)

- Do not continue [`exp/win/0909-hire-feed-takeover`](exp/win/0909-hire-feed-takeover). New branch from latest `origin/main` (`52f63e0` until refetch).
- No heat-ranked kernel pulls. No `actions.json` as training data. No overlay splice into root [`main.py`](main.py). No family-ID consumer. No C++. No opening-wheat retune. No full-shelf King rematch.
- Wilson `4612–4803` stays unread until a later production card. Idle `4816–4823` still cannot promote. Do not reuse `3982–4831`.
- Extra cash on a still-L is not a win. Notebook Best / author WR / in-family clones are not EVAL-01.
- `UNVERIFIED` may be an examiner; it may not enter the production package. 0909 `PASS_FOR_ISOLATED_COPY` does not cover Guru.

## Immediate card: `CARD-0909-EXAMINER-ARENA` (DIAGNOSTIC)

Operator-requested, Codex-legal case (2): **rerank loadable family representatives** so the next production card knows which independent families beat 0909. Not a championship ranking, not upload.

**Hypothesis:** On unused seeds, production 0909 vs one IsolatedFileAgent per independent family (plus Guru as a distinct 13-tape overlay, not a 0909 alias) yields a W/D/L examiner order. Same-fingerprint rows are labeled collisions, not extra families.

**Unique change:** Offline harness only. Root frozen.

**Control:** IsolatedFileAgent of root [`main.py`](main.py) (0909 + `actions.json`), `__file__` trick as in [`tests/fixtures/opponents/own-hire-feed-0909/main.py`](tests/fixtures/opponents/own-hire-feed-0909/main.py).

**Opponents (skip missing files, do not pretend):**

- Independent family reps already on [`replay_catalog/opponent_shelf.json`](replay_catalog/opponent_shelf.json): `tschinkel-router`, `oss-aurax7-reactive-router` (4-tape shopforge), `oss-seven-turn-rescue`, `oss-tetsutani-market-smart`, `king-buy30-sell25` (expect 0909 ahead; sanity).
- **Guru:** extract from the already-pulled notebook into gitignored `.research/open_source/extracted_agents/oss-guru-economic-policy/` (`main.py` + sidecar `actions.json`). Add a `research_untracked` shelf row. **Remove** the slug from `oss-shop-router-0909.aliases`. If the extract is missing locally, pull **only this slug once**; that is not a census.
- Skip C++ (not a file agent). Skip buy-32 / buy-16. Skip G0 twins of Tschinkel/King.

**Splits:** identity = seed 0 vs PASS for Guru (must differ from 0909 digest `f86af8b5…`). Survey **`4832–4839`** (8 seeds × 2 seats). At King-arena pace (~6 s/game) 8×2×6 ≈ 96 games is ~10–20 minutes, plus extract/docs. Fits “a few hours”.

**Metrics:** absolute per-seed W/D/L of **0909**; cash gap diagnostic only. In-family (Guru / seven-turn / Market-Smart) is examiner signal, **not** copy authorization.

**Same-afternoon public-L taxonomy (no new games):** scan the 31 public L of `56146840` already on disk (`replay/submissions/56146840/episodes`) for W/L-coupled events: day-1 cash/hire commitment, opening wheat orders, animal-capacity vs later SELL, not “cow escaped”. Reuse [`tools/hire_feed_mechanism.py`](tools/hire_feed_mechanism.py) audit style. Open-loop; not a gate.

**Stop / deliverables:** `DECIDED_ACCEPT_DIAGNOSTIC` with examiner order + Guru vs 0909 W/D/L + public-L counts. Root unchanged. No license review. No upload.

Reuse [`tools/king_shelf_arena.py`](tools/king_shelf_arena.py) / [`tools/winrate_gate.py`](tools/winrate_gate.py) `run_game`; new `tools/hire_feed_panel.py`-style panel `tools/examiner_arena.py` anchored on 0909 not King. Prereg [`src/agent/experiments/prereg/own_0909_examiner_arena.json`](src/agent/experiments/prereg/own_0909_examiner_arena.json) **before** games.

## After the arena: one `PRODUCTION_CANDIDATE`

Do not write `PLAN_READY` until the unique change is named from arena + public-L. Then a **new** branch from latest `origin/main`.

Selection rule (pick exactly one):

- If Guru is not `STRICTLY_BETTER` vs 0909 on survey W/D/L: treat economic overlay as another “cash without flips” datapoint; **do not copy**. Next knob comes from the public-L coupling that shows up in losses to the examiners who beat us (already: seven-turn / Market-Smart 0–16 on `4604–4611` and `4824–4831`).
- If Guru **is** `STRICTLY_BETTER`: still do not copy the bundle. Next card implements **one** self-written knob (feed top-up **or** cattle/sheep replacement **or** tomato investment), with the arena’s independent-family losers-for-0909 as the field panel.
- Prefer `ECON-01` if losses cluster on early cash/hire/purchase order; `MARKET-01` if SELL scale vs opponent; `SCHED-01` only if a schedule change can be shown to flip cash L, not merely save animals (hire-feed already failed that).

**Gate shape (lock thresholds in prereg, do not invent later):**

- Screen unused seeds vs the ranked hire-hole / family examiners; need at least one **L→W** (not extra cash on still-L).
- Train on unread **`4612–4675`** (still sealed): H2H vs frozen 0909 `not_WORSE` or `STRICTLY_BETTER` as preregistered; Tschinkel `not_WORSE`; at least one independent family that beat 0909 in the arena `STRICTLY_BETTER`.
- Validation `4676–4739` / holdout `4740–4803` only if train passes.
- 0 crash. Package + `submission_guard`. **Do not upload** without operator confirm. After upload, wait ≥2 h UTC and keep 0909 in latest-two (kick `56120209` if a slot is needed, never kick `56146840` for an ungated challenger).

## Contest operations until 09-30

- Incumbent restore of 0909 is allowed only if it leaves latest-two.
- Daily slot rotation is forbidden. First public L does not lock publicScore.
- At most one live challenger beside 0909. If the challenger is inconclusive after a real window, restore 0909 rather than stack overlays.
- Re-sample leaderboard before any “gap vs SpaTaro” claim; engine facts do not expire.

## Explicit non-goals

No last-day suffix remake of OWN-SCHEDULE. No Market-Smart 256. No Hiro Nomo. No Guru-as-production. No family-identification card. No second King-shelf full scan.
