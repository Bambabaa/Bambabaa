"""Book-only study: which parts of the NQ book say something about the next trades / mid move, and at what horizon."""
import sys, json, csv, numpy as np
src = open("../wm/model.py").read().split("MODELS =")[0].replace('OUT = sys.argv[1]; D = json.load(open(f"{OUT}/features.json")); R, F, TVF = D["rows"], D["feat"], set(D["tv"])', "")
ns = {}; exec(src, ns); auc, bss, Logit = ns["auc"], ns["bss"], ns["Logit"]
OUT = sys.argv[1]; D = json.load(open(f"{OUT}/bf_features.json")); R, G, HS = D["rows"], D["groups"], D["hs"]; HO = "2026-12-11"; rng = np.random.default_rng(5)
GR = {"queue_imbalance": [f"imb_{k}" for k in (1, 2, 5, 10, 20)],
      "volume_grid": [c for c in G["book_grid"] if c.startswith(("g_", "grid_"))] + ["spread"],
      "order_flow_imbalance": ["ofi_1", "ofi_5", "ofi_30"],
      "depth_change": ["d5_chg5", "d5_chg30", "d20_chg30"],
      "executions": G["trade_flow"],
      "recent_mid_move": G["price_path"]}
ALL = [c for v in GR.values() for c in v]
days = np.array([r["day"] for r in R]); cvd = sorted(set(days) - {HO}); res, drop, coef = [], [], []
def cv(X, y, dk):
    tr = dk != HO; P = np.zeros(tr.sum()); base = np.zeros(tr.sum()); Xt, yt, dt = X[tr], y[tr], dk[tr]
    for d in cvd:
        te = dt == d; m = Logit().fit(Xt[~te], yt[~te]); P[te] = m.pred(Xt[te]); base[te] = yt[~te].mean()
    m = Logit().fit(Xt, yt); return P, yt, dt, base, m, auc(y[~tr], m.pred(X[~tr]))
def boot(yt, dt, P, P0=None, n=300):
    ud = np.array(cvd); ix = {d: np.where(dt == d)[0] for d in ud}; bs = []
    for _ in range(n):
        ii = np.concatenate([ix[d] for d in rng.choice(ud, len(ud))])
        bs.append(auc(yt[ii], P[ii]) - (auc(yt[ii], P0[ii]) if P0 is not None else .5))
    bs = np.array(bs); return np.percentile(bs, 2.5), np.percentile(bs, 97.5), min(1, 2 * min(np.mean(bs <= 0), np.mean(bs >= 0)) + 1 / n)
for tgt in ("side", "mid"):
    for h in HS:
        ya = np.array([r[f"y_{tgt}_{h}"] for r in R]); k = ya != 0; y = (ya[k] > 0).astype(float); dk = days[k]; RR = [r for r, kk in zip(R, k) if kk]
        Xall = np.array([[r[c] for c in ALL] for r in RR], float)
        Pa, yt, dt, base, ma, ha = cv(Xall, y, dk); lo, hi, p = boot(yt, dt, Pa)
        res.append(dict(target=tgt, horizon_s=h, features="ALL book", cv_auc=round(auc(yt, Pa), 4), lo=round(.5 + lo, 4), hi=round(.5 + hi, 4), p_vs_chance=round(p, 4),
                        brier_skill=round(bss(yt, Pa, base), 4), holdout_auc=round(ha, 4)))
        for gn, cols in GR.items():
            ci = [ALL.index(c) for c in cols]; P, _, _, b2, _, hh = cv(Xall[:, ci], y, dk); lo, hi, p = boot(yt, dt, P)
            res.append(dict(target=tgt, horizon_s=h, features=gn, cv_auc=round(auc(yt, P), 4), lo=round(.5 + lo, 4), hi=round(.5 + hi, 4), p_vs_chance=round(p, 4),
                            brier_skill=round(bss(yt, P, b2), 4), holdout_auc=round(hh, 4)))
            ci2 = [i for i in range(len(ALL)) if i not in ci]; P2, *_ = cv(Xall[:, ci2], y, dk); lo, hi, p = boot(yt, dt, Pa, P2)
            drop.append(dict(target=tgt, horizon_s=h, group_removed=gn, auc_loss=round(auc(yt, Pa) - auc(yt, P2), 4), lo=round(lo, 4), hi=round(hi, 4), p=round(p, 4)))
        for c, w in zip(ALL, ma.w[1:]): coef.append(dict(target=tgt, horizon_s=h, feature=c, std_coef=round(w, 4)))
        print(tgt, h, res[-7]["cv_auc"], file=sys.stderr, flush=True)
for L in (res, drop):
    ps = np.array([x.get("p_vs_chance", x.get("p")) for x in L]); o = np.argsort(ps); m = len(ps); q = np.empty(m)
    q[o] = np.minimum.accumulate((ps[o] * m / np.arange(1, m + 1))[::-1])[::-1]
    for x, qq in zip(L, q): x["q_bh"] = round(min(qq, 1), 4)
for L, fn in ((res, "book_auc_by_group.csv"), (drop, "book_group_removal.csv"), (coef, "book_coefficients.csv")):
    with open(f"{OUT}/{fn}", "w", newline="") as f: w = csv.DictWriter(f, list(L[0])); w.writeheader(); w.writerows(L)
json.dump(dict(res=res, drop=drop, coef=coef), open(f"{OUT}/book_results.json", "w"))
