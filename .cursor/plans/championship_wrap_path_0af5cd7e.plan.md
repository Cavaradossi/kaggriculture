---
name: Championship wrap path
overview: Finish the open-loop loss audit (including who the opponent is), then run sequential single-interface production candidates on the frozen 2700 board through EVAL-01. Two Coins stays an independent live sample. The 13-tape family already unlocks four quadrants; do not treat land-4 as a missing tape. The offline tape factory stays DRAFT until its generator and first gate are specified. Calendar dates are a capacity envelope with re-entry triggers, not a freeze law.
todos:
  - id: phase-a-audit
    content: "Close the running loss-audit card: label focal public losses, identify whether each opponent is a same-tape collision / known wrap / unknown, write a breakpoint catalog in plain names, then stop this branch."
    status: completed
  - id: wrap-interface-prereg
    content: From origin/main, preregister one named 2700-board interface (plain-language unique change). Default 8/8/8 vs frozen 2700 then Tschinkel. Seeds from 4964. Wall clock on the card.
    status: cancelled
  - id: wrap-interface-eval
    content: Run that EVAL-01; train-fail stops. Accept then fingerprint, package, guard, isolated upload (replace Two Coins first, keep 2700). Two rejects then stop and report.
    status: cancelled
  - id: live-slots
    content: Keep the two live boards as independent samples. Do not rotate on minute-scale scores. Resample the leaderboard on the 3-day window from 2026-09-16, and immediately if the field turns over. Default slot freeze 2026-09-27, with restore and already-gated exceptions.
    status: completed
  - id: tape-factory-spec
    content: Only if the audit names a skeleton failure that a narrow sale/order/inventory patch cannot touch. Then fill factory PLAN_READY fields on a new origin/main branch. Land-4 already happens; that alone does not open the factory. Otherwise leave DRAFT.
    status: completed
isProject: false
---

# Championship path: 13-tape board, one named interface, then EVAL-01

Today is 2026-09-12. Final upload is 2026-09-30 23:59 UTC; Bradley-Terry continues into mid-October. Git root stays shop-router-0909. Live latest-two stay isolated Two Coins `56176853` (`sale_horizon=2`) and Herd-Safe 2700 `56178485` (`sale_horizon=3`). Confirming this plan authorizes the campaign sequence, not a patch, rotation, or factory implementation.

Operator-facing docs and code comments use the behavior's name (sale reservation, sales-first reorder, wheat top-up, southeast tomato workers). Author labels `V219` / `V224` / `V226` stay inside the extract as citations, not as our card IDs.

```mermaid
flowchart TD
  arena["13-tape wrap ranking 2026-09-11"] --> dag["Lineage graph: known wraps"]
  dag --> audit["Public loss audit plus opponent identity"]
  audit -->|named sale or order or inventory break| iface["One production-candidate interface"]
  audit -->|skeleton failure glue cannot fix| factorySpec["Specify tape factory"]
  audit -->|no coupled failure or clone noise| hold["Hold latest-two"]
  iface --> eval01["EVAL-01 vs frozen 2700 then Tschinkel"]
  eval01 -->|strictly better| live["Isolated upload; keep 2700 as safety"]
  eval01 -->|reject| nextIface["Next named interface; stop after two rejects"]
  factorySpec --> factoryCard["New branch from origin/main"]
```

## Unified family口径 (this replaces the 13 vs 14 mix-up)

Executable family is the canonical tape hash set in [replay_catalog/references/oss-families.json](replay_catalog/references/oss-families.json), not a notebook title and not a publicScore.

- **13-tape family** `tape-shoprouter-first2shops144-plan648-13`: production 0909, Two Coins, 2700, Guru economic, soil-livestock, Market-Smart / seven-turn, High Noon, and the discarded skins. Two Coins and 2700 share `actions.json` `17d503f2…` and the same `main` / `router` / `policy`. The only always-on settings delta is `sale_horizon` 2 vs 3. **2700 is this family.** Saying it is a 14-tape board was a mix-up with 0911 Simple.
- **14-tape family** `tape-shoprouter-first2shops144-plan648-14`: public `yhay81/shop-router-0911-simple` only, so far. Canonical tape sha256 intersection with the 13-tape set is empty. Author `derived_from` 0909 is lineage, not payload share. 0911 Simple is a separate chassis and an examiner, not a 0909 patch.
- Family fingerprint records land-2 at day 6 and land-3 at day 11 as characteristic switches. That does **not** mean the tape never buys the fourth quadrant. Public losses already include four-quadrant games (2700 vs King-damon `108073546`, land-4 at day 18 / step 434; Two Coins vs Planned Economy and others). Operator-watched replays that unlock all land match the catalog. Do not open the tape factory on “we never buy land 4.”

Layer stack on Two Coins / 2700 (same files; horizon is the live delta):

- 13-tape shop router, weed repair, one-turn sale advance, last-turn liquidate (0909 parent).
- Wheat top-up (extract comment `V226`): scheduled grain pickup shortage, **steps 24–695**, not 288.
- Sales-first reorder (extract comment `V224`): from step 144; SELL bubbles left but not across a same-item BUY.
- Southeast tomato / fertilizer workers (extract comment `V219`): eligibility at step 432; workers only if day ≥ 18 and SE unlocked.
- Sale-window reservation: from **step 288** (`ADVANCE_START`). `SALE_HORIZON` 2 (Two Coins) vs 3 (2700). Includes the PLACE-animal guard inside `reserve_sales`. Notebook title “Herd-Safe” is that sale-window skin, **not** the soil-livestock wrap.

## Locked facts, with the caveats that survive criticism

These stay:

- Route in [docs/MODELING.md](docs/MODELING.md) §8.5: keep a feasible tape skeleton; patch coupled sale / inventory / order-slot / cash / livestock breakpoints; keep patches narrow; sale patches are opponent-dependent; keep Two Coins and 2700 as **independent nodes**.
- `CARD-OSS-LINEAGE-ARENA` and `CARD-OSS-SALE-WINDOW-H2H` are `DECIDED_ACCEPT_DIAGNOSTIC`. 0911 Simple beat production 0909 and Tschinkel 8–0 on that board and lost 3–5 to Two Coins; that is one diagnostic panel, not “the field.”
- Public window `captured_at` **2026-09-12T07:31:25Z**: 2700 **37W/3D/12L** n=52 wr **0.712**; Two Coins **43W/13D/23L** n=79 wr **0.544**. Open-loop correlation is not counterfactual value.
- Isolated copies skip EVAL-01. **Our** policy change uses default EVAL-01: 8/8/8 unseen seeds, dual seat, H2H vs frozen control, wall clock ≤ 20 minutes ([docs/PROBLEM_MAP.md](docs/PROBLEM_MAP.md)). New policy candidates need two independent examiners.
- Next unused seed block starts at **4964**. Wilson `4612–4803` stays unread. Guru SKU ±12 stays `DECIDED_REJECT`. Opening-wheat neighborhood stays closed. No license reviews. Inherit the operator proxy. New experiment branches from latest fetched `origin/main`, one card per branch.

These need the second-order reading, not a rewrite of the conclusion:

- Wrap round-robin `captured_at` **2026-09-11T16:14:51Z** ranked `two_coins_repair` first among **that night's pool**. 2700 was **not in that pool** (ingested **2026-09-12T03:29:07Z**). Do not quote wrap-RR as “2700 is the wrap champion.” The later sale-window H2H is the local 2-vs-3 evidence: 2700 beat High Noon beat Two Coins on seeds `4940–4963`.
- “Herd-Safe” is marketing plus a PLACE-animal reservation guard. It is still not the soil-livestock overlay. Do not splice those two stories.
- After two decided diagnostics, do not auto-start a third non-production card. The current loss audit is operator-authorized. When it decides, the next executable card is a production candidate, a fully specified factory `PLAN_READY`, or stop-and-report.

## Known wraps are a working set, not a closed set

Keep [replay_catalog/references/oss-lineage-dag.json](replay_catalog/references/oss-lineage-dag.json) as a version/evidence index. Scanner output must not draw edges or start games. Humans ingest when a new loadable `agent()` has a new digest or a real overlay.

Known as of DAG `captured_at` **2026-09-12T03:29:07Z** (expect this list to grow):

- Sale window 2 vs 3, debts from step 288, PLACE-animal guard, no cross-shop reservation. Already tested as a pair; 3 is the stronger live sample. Next card is not another integer unless the audit shows horizon-3 oversell.
- Native one-turn advance before step 288 (parent).
- Sales-first reorder from step 144.
- Wheat top-up from step 24.
- Southeast tomato workers from day 18 if SE unlocked.
- Soil-livestock (`prvsiyan`): arena mean 0.786 in the 2026-09-11 pool. Splicing onto 2700 is a new policy.
- Guru economic: independent overlay; SKU ±12 rejected. Do not splice that rejected knob. Other Guru hooks stay untested, not “refuted forever.”
- 0911 Simple: 14-tape family; examiner or later chassis.
- Terminal seven-step search (Market-Smart / 7-turn): unproven under 1s online budget. Offline teacher only unless a card writes a measured overage budget.

Discarded skins (High Noon vs PASS, hgh1024, sunil) stay out of analysis. New Code-page notebooks get the same minutes-scale screen: pull, hash, seed-0-vs-PASS digest; keep only digest-distinct or always-on overlays.

High-scoring public writeups mention dynamic programming and reinforcement learning. [docs/MODELING.md](docs/MODELING.md) appendix D already lists those plus rolling-horizon DP, graphs, time-expanded flow, CP-SAT, residual RL, PSRO. Prior production experiments in this repo did not promote them. They remain **offline teacher** options if a named oracle gap appears (especially for a later tape factory). They are not the next executable card, and they do not enter the 1s hot path as whole-episode search or online fitting.

## 败局审计 — close `CARD-OSS-LATEST-TWO-LOSS-AUDIT` (this branch)

Card stays diagnostic. Still no root `main.py` change, no upload, no local H2H, no rotation.

**Focal episodes** from [src/agent/experiments/results/oss_latest_two_loss_audit/public_losses.json](src/agent/experiments/results/oss_latest_two_loss_audit/public_losses.json):

- 2700 crater, still 3 quadrants: Crop Dusta `108086932` (47413 vs 69183, peak animals 17, land days 6/11).
- 2700 high-score 3-quad: Chiranjieev `108088620` (125905 vs 134559).
- 2700 mid crater: Dude and Destroy `108086663`.
- 2700 four-quad close: King-damon `108073546` (111949 vs 113496, land-4 day 18). This row is why “tape never buys land 4” is false.
- Two Coins four-quad close: Planned Economy `108087803` (79983 vs 86676).
- Two Coins four-quad crater: Eusebius `108050437`.
- Repeat opponent: `Ken_Ken_Pa` (two Two Coins losses).

For each focal episode, record **both** the mechanism trace and **who the other seat is**:

- Mechanism: daily cash lead ([tools/analyze_replay.py](tools/analyze_replay.py)); SELL reserved / executed / engine no-op from step 288; order-slot occupancy (max 10); PLACE-animal vs reservation; land unlocks on **both** seats; actual `unlocked_shops`.
- Opponent identity, in this order: TeamName is a label, not a fingerprint. If a matching notebook exists, seed-0-vs-PASS digest vs our 2700 `294837d1…` / Two Coins `1c5e277a…` / production 0909 `f86af8b59…`. If not, infer from the replay: land cadence 6/11(/18), first-two-shop plan, sale-from-288 pattern. Classify as **same-tape collision**, **known wrap**, or **unknown**.
- Outcome class: **crater** (our cash collapsed), **close high score** (both rich; we still lost), **close low score**, or **we-look-fine they-were-better**. Same-code collisions are expected in this meta; they do not make the loss “lucky” and they do not by themselves authorize a patch. A crushing unknown is the interesting glue candidate. A close loss to our own family is weak evidence for changing the sale window.

Primary labels (plain language; one per episode):

1. Three-quadrant cash stall while the opponent races.
2. Three-quadrant high-score loss (meta, not a glue bug).
3. Four-quadrant close loss (land-4 happened).
4. Sale-window oversell into a glut (horizon 3 dumping).
5. Sale-window undersell or PLACE-animal blocked reservation.
6. Order-slot conflict (HIRE / BUY_LAND crowding SELL).
7. Southeast tomato-worker miss or self-harm.
8. Wheat / inventory starvation.
9. Unexplained / opponent simply stronger, including same-tape collision with no coupled break.

Decision: `DECIDED_ACCEPT_DIAGNOSTIC` plus **one** of: a named interface for the next production card; a skeleton failure the glue cannot touch (factory spec); or hold latest-two. Then stop this branch.

Thinking-time nicknames (sale-window coupling, order-slot crowding, tomato path, soil-livestock splice, wheat top-up) are fine in chat. Cards, prereg `unique_change`, commit subjects, and RESEARCH rows must name the function and the observation window, not `C1`–`C6`.

## Chassis lock (already done)

Live research board is the 13-tape Two Coins / 2700 stack. Frozen control for later cards is IsolatedFileAgent 2700 (`sale_horizon=3`), not git-root 0909 and not Two Coins.

Git-root 0909 remains the licensed recoverable production source until a later adopt card. Do not replace `main.py` to match latest-two. Do not rerun wrap round-robin. Do not merge the two live samples into one causal claim.

## One named interface at a time

After the audit names the interface, open a **new** branch from latest `origin/main`. One card. Class `PRODUCTION_CANDIDATE`. Unique change is one function-level contract on the 2700 extract (for example `reserve_sales` PLACE guard, sales-first crossing BUY_LAND, wheat top-up bound, or a single soil-livestock hook). Not a wrapper pile. Not `sale_horizon` 2↔3 unless the audit shows horizon-3 oversell.

EVAL-01 on that card (default budget, not overnight):

- In-family control: frozen 2700 IsolatedFileAgent.
- Out-of-family control: Tschinkel from [replay_catalog/opponent_shelf.json](replay_catalog/opponent_shelf.json). A third examiner (0911 Simple or soil-livestock) only if the card writes budget class and wall clock.
- Splits 8/8/8, dual seat, cash W/D/L then seed-mean, Wilson n = seed count. Train fail stops; do not read val/holdout.
- Seeds from **4964**. Write games × measured seconds/game. Target ≤ 20 minutes per control; two controls ≈ 96 games — time one game first.
- Paired W/D/L decides `STRICTLY_BETTER`. Margin/CVaR reported, not deciding.
- Crash / illegal / timeout fails the card. Two consecutive rejects → stop and report.

If accept: freeze extract, fingerprint vs PASS (must differ from live 2700 and Two Coins), package smoke, `submission_guard`, isolated upload. Replace **Two Coins** first; keep 2700 as latest-two safety until the new board has a 2h UTC public window and enough matches. Git root still 0909 until a separate adopt card.

## Live slots through the deadline (defaults, with re-entry)

Treat 2700 as the observed wrap incumbent and Two Coins as the second independent sample.

Defaults:

- Do not rotate on minute-scale publicScore. `COMPLETE` is not BT convergence.
- Do not upload another digest-identical clone.
- Resample the leaderboard before any “gap vs leader” sentence. From 2026-09-16, freshness is 3 days ([docs/REPLAY_GOVERNANCE.md](docs/REPLAY_GOVERNANCE.md)).
- After 2026-09-23 (entry freeze) still upload only already-gated candidates. Default slot freeze 2026-09-27; incumbent restore if 2700 left the slots.
- October BT: no new policy unless a slot lost the frozen wrap (restore).

Re-enter without waiting for the next calendar bucket:

- New digest-distinct wrap on the Code page → minutes-scale screen; isolated copy only if fingerprint, package smoke, and `submission_guard` pass (no EVAL-01 for a pure copy).
- 2700 public crater cluster vs one named unknown, or a sharp WR drop after a fresh catalog sync → extend the loss audit (same card if still running; otherwise a new operator-authorized diagnostic, not an auto-start).
- EVAL-01 accept → skip remaining interface ideas and take the upload path.
- EVAL-01 reject → next **named** interface or hold; do not invent a third wrapper.
- Field turnover that invalidates “top-tier” sentences → resample immediately, even inside a 3-day window.

## Tape factory (spec only; land-4 is not the trigger)

[CARD-OFFLINE-TAPE-FACTORY](docs/RESEARCH.md) stays `DRAFT` until these PLAN_READY fields exist: named offline generator (objective, fork-event set, search algorithm — DP / CP-SAT / residual search are eligible **here**, not on the 1s path); first gate is “record and replay” or “own tape vs 0909 closed-loop”; seed block from **4964** (docs still mention 4604; that number is stale); wall clock / checkpoint; stop conditions. Open-source `actions.json` is not a training set. Examiners remain Tschinkel plus a shop-tape family, not King or vs-PASS.

Promote this card only if the audit names a **skeleton** failure a narrow sale/order/inventory patch cannot touch (for example a shop-world where plan 0 repeatedly dies with a coupled cash break, not “we sometimes sit on three quadrants”). Four-quadrant games already exist. New branch `exp/win/offline-tape-factory` from `origin/main`. C++ and overnight matrices stay out unless the card writes `budget_class=overnight` with game count and wall clock.

## Calendar as capacity envelope

- **12–14 Sep (default)**: finish the loss audit and opponent identity; write the breakpoint catalog; choose wrap-interface vs factory-spec vs hold.
- **14–16 Sep (default)**: first named-interface prereg + EVAL-01; leaderboard resample.
- **16–20 Sep (default)**: at most one more interface card **or** isolated adopt/upload.
- **20–30 Sep (default)**: observe; upload only already-gated boards; default freeze 27 Sep.

If the field moves, follow the re-entry triggers above. Dates do not outrank a failed train split, a lost safety slot, or a new digest-distinct copy that already passed fingerprint / package / guard.

Budget class stays default 8/8/8 unless a card explicitly names overnight with game count and wall clock. Do not revive 64-seed multi-opponent matrices as the default.

## Explicit non-goals

Do not change git-root `main.py` on the audit card. Do not splice the rejected Guru SKU shift onto 2700. Do not pile wrappers. Do not treat wrap-RR rank as “strong vs all families” or as a ranking that included 2700. Do not use public losses as a promotion gate. Do not read holdout to pick the interface. Do not copy notebooks into latest-two without identity fingerprint + package smoke + `submission_guard`. Do not write license-review docs. Do not claim the tape never buys land 4.
