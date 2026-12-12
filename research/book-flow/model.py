"""Leave-one-day-out CV (Dec 1-10) + one hold-out score (Dec 11): which feature set reads flow / mid direction best, per horizon."""
import sys, json, numpy as np
sys.path.insert(0, "../wm"); import importlib.util
spec = importlib.util.spec_from_file_location("m", "../wm/model.py")
src = open("../wm/model.py").read().split("MODELS =")[0].replace('OUT = sys.argv[1]; D = json.load(open(f"{OUT}/features.json")); R, F, TVF = D["rows"], D["feat"], set(D["tv"])', "")
ns = {}; exec(src, ns); auc, bss, Logit, GBM = ns["auc"], ns["bss"], ns["Logit"], ns["GBM"]
OUT = sys.argv[1]; D = json.load(open(f"{OUT}/bf_features.json")); R, G, HS = D["rows"], D["groups"], D["hs"]; HO = "2026-12-11"; rng = np.random.default_rng(3)
SETS = {"1_candle (TV default)": G["candle"] + G["price_path"],
        "2_candle+trades (TV footprint)": G["candle"] + G["price_path"] + G["trade_flow"],
        "3_book only": G["book_grid"] + G["book_flow"],
        "4_all": G["candle"] + G["price_path"] + G["trade_flow"] + G["book_grid"] + G["book_flow"]}
GBM_H = {5, 60}
days = np.array([r["day"] for r in R]); cvd = sorted(set(days) - {HO})
res, preds = [], {}
for tgt in ("side", "mid"):
    for h in HS:
        y_all = np.array([r[f"y_{tgt}_{h}"] for r in R]); keep = y_all != 0; y = (y_all[keep] > 0).astype(float); dk = days[keep]; tr = dk != HO
        for sn, cols in SETS.items():
            X = np.array([[r[c] for c in cols] for r in np.array(R, dtype=object)[keep]], float)
            for mn in (["logistic", "boost_d3"] if h in GBM_H else ["logistic"]):
                mk = (lambda: Logit()) if mn == "logistic" else (lambda: GBM(depth=3, n=100))
                P = np.zeros(tr.sum()); base = np.zeros(tr.sum()); Xt, yt, dt = X[tr], y[tr], dk[tr]
                for d in cvd:
                    te = dt == d; fi = np.where(~te)[0]
                    if mn != "logistic" and len(fi) > 25000: fi = rng.choice(fi, 25000, replace=False)
                    m = mk().fit(Xt[fi], yt[fi]); P[te] = m.pred(Xt[te]); base[te] = yt[~te].mean()
                fi = np.arange(tr.sum()) if mn == "logistic" else rng.choice(tr.sum(), min(25000, tr.sum()), replace=False)
                ph = mk().fit(Xt[fi], yt[fi]).pred(X[~tr]); yh = y[~tr]
                preds[(tgt, h, sn, mn)] = (P, yt, dt)
                res.append(dict(target=tgt, horizon_s=h, features=sn, model=mn, n_cv=int(tr.sum()), up_rate=round(yt.mean(), 3), cv_auc=round(auc(yt, P), 4),
                                cv_brier_skill=round(bss(yt, P, base), 4), n_holdout=int((~tr).sum()), holdout_auc=round(auc(yh, ph), 4)))
                print(res[-1], file=sys.stderr, flush=True)
# day-block bootstrap of AUC differences vs the TV-default candle set
cmp = []
for (tgt, h, sn, mn), (P, yt, dt) in preds.items():
    if sn.startswith("1_"): continue
    P0 = preds[(tgt, h, "1_candle (TV default)", mn)][0]; ud = np.array(cvd); ix = {d: np.where(dt == d)[0] for d in ud}; bs = []
    for _ in range(300):
        ii = np.concatenate([ix[d] for d in rng.choice(ud, len(ud))]); bs.append(auc(yt[ii], P[ii]) - auc(yt[ii], P0[ii]))
    bs = np.array(bs); p = min(1, 2 * min(np.mean(bs <= 0), np.mean(bs >= 0)) + 1 / 300)
    cmp.append(dict(target=tgt, horizon_s=h, model=mn, features=sn, auc_gain_vs_candle=round(auc(yt, P) - auc(yt, P0), 4), lo=round(np.percentile(bs, 2.5), 4), hi=round(np.percentile(bs, 97.5), 4), p=round(p, 4)))
ps = np.array([c["p"] for c in cmp]); o = np.argsort(ps); m = len(ps); q = np.empty(m); q[o] = np.minimum.accumulate((ps[o] * m / np.arange(1, m + 1))[::-1])[::-1]
for c, qq in zip(cmp, q): c["q_bh"] = round(min(qq, 1), 4)
json.dump(dict(res=res, cmp=cmp), open(f"{OUT}/bf_results.json", "w"))
