"""Stage 1 signal gate for CARD-WORLD-CONDITIONAL-VALUE-REGRESSION.

Fits a ridge value regression on the TRAIN band only and evaluates the selector
out of band on the CONFIRM band. Reproduces two reference statistics first so
the instrument is proven before its own answer is trusted:

  * the hindsight oracle (the ceiling card reported about +5.7k on confirm)
  * the pair-conditional selector (the ceiling card reported -963 on confirm)
"""
from __future__ import annotations

import argparse, json, math, statistics
from pathlib import Path

try:
    import numpy as np
except Exception:  # pragma: no cover
    np = None

ROOT = Path(__file__).resolve().parents[1]
OWN = ROOT / "src" / "agent" / "experiments" / "results" / "world_conditional_value_regression_20260920"
# The counterfactual labels are shared evidence produced by the ceiling card in
# the main checkout; they are reused here, never regenerated.
DEFAULT_LABEL_ROOT = Path(r"D:\project\Kaggriculture")
CEIL = DEFAULT_LABEL_ROOT / "src" / "agent" / "experiments" / "results" / \
    "continuation_selector_ceiling_20260920"

ID_KEYS = {"seed", "seat", "step", "day", "hour"}
DROP_KEYS = {"ordered_first_two"}
ALPHAS = (0.01, 0.1, 1.0, 10.0, 100.0, 1000.0, 10000.0)


def load_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def ridge_fit(X, y, alpha):
    """Ridge with intercept; returns (coef, intercept)."""
    if np is not None:
        X = np.asarray(X, dtype=float)
        y = np.asarray(y, dtype=float)
        n, d = X.shape
        mu = X.mean(axis=0)
        sd = X.std(axis=0)
        sd[sd == 0] = 1.0
        Xs = (X - mu) / sd
        ym = y.mean()
        A = Xs.T @ Xs + alpha * np.eye(d)
        b = Xs.T @ (y - ym)
        coef = np.linalg.solve(A, b)
        return {"coef": coef.tolist(), "mu": mu.tolist(), "sd": sd.tolist(), "ym": float(ym)}
    # pure-python fallback (small matrices)
    n, d = len(X), len(X[0])
    mu = [sum(r[j] for r in X) / n for j in range(d)]
    sd = []
    for j in range(d):
        v = sum((r[j] - mu[j]) ** 2 for r in X) / n
        sd.append(math.sqrt(v) if v > 0 else 1.0)
    Xs = [[(r[j] - mu[j]) / sd[j] for j in range(d)] for r in X]
    ym = sum(y) / n
    G = [[sum(Xs[k][i] * Xs[k][j] for k in range(n)) + (alpha if i == j else 0.0)
          for j in range(d)] for i in range(d)]
    b = [sum(Xs[k][i] * (y[k] - ym) for k in range(n)) for i in range(d)]
    # gaussian elimination
    M = [row[:] + [b[i]] for i, row in enumerate(G)]
    for i in range(d):
        piv = max(range(i, d), key=lambda r: abs(M[r][i]))
        M[i], M[piv] = M[piv], M[i]
        if abs(M[i][i]) < 1e-12:
            M[i][i] = 1e-12
        for r in range(i + 1, d):
            f = M[r][i] / M[i][i]
            for c in range(i, d + 1):
                M[r][c] -= f * M[i][c]
    coef = [0.0] * d
    for i in range(d - 1, -1, -1):
        s = M[i][d] - sum(M[i][j] * coef[j] for j in range(i + 1, d))
        coef[i] = s / M[i][i]
    return {"coef": coef, "mu": mu, "sd": sd, "ym": ym}


def ridge_predict(model, X):
    mu, sd, coef, ym = model["mu"], model["sd"], model["coef"], model["ym"]
    out = []
    for r in X:
        xs = [(r[j] - mu[j]) / sd[j] for j in range(len(mu))]
        out.append(ym + sum(c * v for c, v in zip(coef, xs)))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--step", type=int, default=69, help="feature snapshot step (69 or 143)")
    ap.add_argument("--margin", type=float, default=0.0,
                    help="override base only when predicted best arm gain exceeds this")
    ap.add_argument("--label-root", default=str(DEFAULT_LABEL_ROOT))
    args = ap.parse_args()

    global CEIL
    CEIL = Path(args.label_root) / "src" / "agent" / "experiments" / "results" / \
        "continuation_selector_ceiling_20260920"

    feat = load_json(OWN / "features.json")
    train = load_json(CEIL / "train_grid.json")
    confirm = load_json(CEIL / "confirm_grid.json")

    tr_lab, cf_lab = train["cash_by_arm_seed_seat"], confirm["cash_by_arm_seed_seat"]
    tr_pair, cf_pair = train["pair_by_seed_seat"], confirm["pair_by_seed_seat"]

    # ---- stage 0 identity on the full capture -------------------------------
    stored = {**tr_lab, **cf_lab}
    id_rows, id_ok = [], 0
    for g in feat["games"]:
        s, seat = g["seed"], g["seat"]
        want = stored.get(f"base|{s}|{seat}")
        got = g["reward"][seat]
        ok = want is not None and abs(got - float(want)) < 1e-6
        id_ok += 1 if ok else 0
        id_rows.append({"seed": s, "seat": seat, "got": got, "want": want, "ok": ok})
    identity = {"checked": len(id_rows), "matched": id_ok,
                "gate": "PASS" if id_ok == len(id_rows) else "FAIL",
                "mismatches": [r for r in id_rows if not r["ok"]][:10]}

    # ---- feature rows -------------------------------------------------------
    rows = [r for r in feat["features"] if r["step"] == args.step]
    if not rows:
        print(json.dumps({"error": f"no feature rows for step {args.step}"}, indent=2))
        return 1
    keys = [k for k in sorted(rows[0].keys())
            if k not in ID_KEYS and k not in DROP_KEYS and isinstance(rows[0][k], (int, float))]
    fmap = {(r["seed"], r["seat"]): [float(r[k]) for k in keys] for r in rows}

    arms = sorted({k.split("|")[0] for k in tr_lab} - {"base"})
    tr_seeds, cf_seeds = train["seeds"], confirm["seeds"]

    def cells(seeds):
        return [(s, seat) for s in seeds for seat in (0, 1) if (s, seat) in fmap]

    tr_cells, cf_cells = cells(tr_seeds), cells(cf_seeds)

    def gains(lab, arm, cell):
        s, seat = cell
        a, b = lab.get(f"{arm}|{s}|{seat}"), lab.get(f"base|{s}|{seat}")
        if a is None or b is None:
            return None
        return float(a) - float(b)

    # ---- reference statistics (instrument self-check) -----------------------
    def oracle_and_pairstats(lab, pair, cells_):
        per_seed = {}
        for s, seat in cells_:
            g = {a: gains(lab, a, (s, seat)) for a in arms}
            g = {a: v for a, v in g.items() if v is not None}
            if g:
                per_seed.setdefault(s, []).append(max(g.values()))
        vals = [statistics.mean(v) for v in per_seed.values()]
        # pair-conditional: best fixed arm per ordered pair fitted on train
        return vals

    tr_oracle = oracle_and_pairstats(tr_lab, tr_pair, tr_cells)
    cf_oracle = oracle_and_pairstats(cf_lab, cf_pair, cf_cells)

    # pair selector: fit on train, apply on confirm
    pair_best = {}
    for key_str, pr in tr_pair.items():
        s_str, seat_str = key_str.split("|")
        s, seat = int(s_str), int(seat_str)
        key = tuple(pr)
        g = {a: gains(tr_lab, a, (s, seat)) for a in arms}
        g = {a: v for a, v in g.items() if v is not None}
        if not g:
            continue
        best = max(g, key=g.get)
        cur = pair_best.get(key)
        if cur is None or g[best] > cur[1]:
            pair_best[key] = (best, g[best])
    pair_per_seed = {}
    for (s, seat) in cf_cells:
        key = tuple(cf_pair.get(f"{s}|{seat}", []))
        if key not in pair_best:
            continue
        arm = pair_best[key][0]
        g = gains(cf_lab, arm, (s, seat))
        if g is not None:
            pair_per_seed.setdefault(s, []).append(g)
    pair_vals = [statistics.mean(v) for v in pair_per_seed.values()]

    # ---- ridge value regression --------------------------------------------
    Xtr = [fmap[c] for c in tr_cells]
    models = {}
    for arm in arms:
        ys = [gains(tr_lab, arm, c) for c in tr_cells]
        idx = [i for i, y in enumerate(ys) if y is not None]
        if len(idx) < 8:
            continue
        Xi = [Xtr[i] for i in idx]
        yi = [ys[i] for i in idx]
        # inner 5-fold CV over the preregistered alpha grid, train band only
        folds = [idx[k::5] for k in range(5)]
        best_a, best_err = ALPHAS[0], None
        for a in ALPHAS:
            errs = []
            for f in folds:
                tr_i = [i for i in idx if i not in set(f)]
                if len(tr_i) < 4 or not f:
                    continue
                m = ridge_fit([Xtr[i] for i in tr_i], [ys[i] for i in tr_i], a)
                pr = ridge_predict(m, [Xtr[i] for i in f])
                errs += [(p - ys[i]) ** 2 for p, i in zip(pr, f)]
            if errs:
                e = sum(errs) / len(errs)
                if best_err is None or e < best_err:
                    best_a, best_err = a, e
        models[arm] = {"model": ridge_fit(Xi, yi, best_a), "alpha": best_a,
                       "cv_mse": best_err, "n": len(idx)}

    # in-band fit quality (reported, never used as evidence)
    inband = {}
    for arm, m in models.items():
        pr = ridge_predict(m["model"], Xtr)
        ys = [gains(tr_lab, arm, c) for c in tr_cells]
        pairs = [(p, y) for p, y in zip(pr, ys) if y is not None]
        if pairs:
            mx = sum(p for p, _ in pairs) / len(pairs)
            my = sum(y for _, y in pairs) / len(pairs)
            num = sum((p - mx) * (y - my) for p, y in pairs)
            den = math.sqrt(sum((p - mx) ** 2 for p, _ in pairs) *
                            sum((y - my) ** 2 for _, y in pairs)) or 1.0
            inband[arm] = {"pearson_in_band": num / den, "alpha": m["alpha"], "n": m["n"]}

    # out-of-band selection on confirm
    sel_per_seed, trig, tot = {}, 0, 0
    for (s, seat) in cf_cells:
        x = fmap[(s, seat)]
        preds = {a: ridge_predict(m["model"], [x])[0] for a, m in models.items()}
        best = max(preds, key=preds.get)
        tot += 1
        if preds[best] > args.margin:
            trig += 1
            g = gains(cf_lab, best, (s, seat))
        else:
            g = 0.0  # stays on base by construction
        if g is not None:
            sel_per_seed.setdefault(s, []).append(g)
    sel_vals = [statistics.mean(v) for v in sel_per_seed.values()]

    def summary(vals, n_clusters_note=""):
        if not vals:
            return None
        m = sum(vals) / len(vals)
        sd = statistics.stdev(vals) if len(vals) > 1 else 0.0
        se = sd / math.sqrt(len(vals)) if len(vals) > 1 else 0.0
        return {"clusters": len(vals), "mean": m, "cluster_sd": sd, "standard_error": se,
                "one_sided_95_lower": m - 1.645 * se,
                "positive_cluster_share": sum(1 for v in vals if v > 0) / len(vals)}

    out = {
        "card_id": "CARD-WORLD-CONDITIONAL-VALUE-REGRESSION-20260920",
        "stage": "stage1_signal_gate",
        "feature_step": args.step,
        "n_features": len(keys),
        "feature_keys": keys,
        "margin": args.margin,
        "identity": identity,
        "reference_statistics": {
            "oracle_train": summary(tr_oracle),
            "oracle_confirm": summary(cf_oracle),
            "pair_selector_confirm": summary(pair_vals),
            "note": "oracle_confirm should reproduce the ceiling card's about +5.7k and "
                    "pair_selector_confirm its -963; agreement validates the join",
        },
        "selector_out_of_band_confirm": summary(sel_vals),
        "funding_line": {"mean_gain_required": 1000.0, "positive_share_required": 0.25},
        "gate": None,
        "in_band_fit_quality_reported_not_evidence": inband,
        "trigger_rate": (trig / tot) if tot else None,
        "arms_modelled": sorted(models),
    }
    s = out["selector_out_of_band_confirm"]
    if s:
        ok = (s["mean"] >= 1000.0) and (s["positive_cluster_share"] >= 0.25)
        out["gate"] = "PASS" if ok else "FAIL"
    (OWN / f"stage1_step{args.step}.json").write_text(
        json.dumps(out, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({
        "step": args.step, "identity": identity["gate"],
        "oracle_confirm_mean": (out["reference_statistics"]["oracle_confirm"] or {}).get("mean"),
        "pair_selector_confirm_mean": (out["reference_statistics"]["pair_selector_confirm"] or {}).get("mean"),
        "selector_confirm_mean": s["mean"] if s else None,
        "selector_lower": s["one_sided_95_lower"] if s else None,
        "positive_share": s["positive_cluster_share"] if s else None,
        "gate": out["gate"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
