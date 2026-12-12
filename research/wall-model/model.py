"""Leave-one-day-out CV on Dec 1-10, then one score on the Dec 11 hold-out. numpy only."""
import sys, json, numpy as np
OUT = sys.argv[1]; D = json.load(open(f"{OUT}/features.json")); R, F, TVF = D["rows"], D["feat"], set(D["tv"])
HO = "2026-12-11"; rng = np.random.default_rng(7)
TASKS = {
 "A_eaten_vs_pulled": (lambda r: r["label"] in ("eaten", "pulled"), lambda r: r["label"] == "eaten"),
 "B_price_moves_away": (lambda r: r["label"] != "mixed", lambda r: r["label"] == "away"),
 "C_survives_60s_more": (lambda r: True, lambda r: r["life_after"] > 60)}
def auc(y, p):
    o = np.argsort(p); r = np.empty(len(p)); r[o] = np.arange(1, len(p) + 1)
    _, inv, cnt = np.unique(p, return_inverse=True, return_counts=True); s = np.bincount(inv, r) / cnt; r = s[inv]
    n1 = y.sum(); n0 = len(y) - n1; return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0) if n1 and n0 else np.nan
def bss(y, p, base): return 1 - np.mean((p - y) ** 2) / np.mean((base - y) ** 2)
class Logit:
    def fit(s, X, y, lam=1.0):
        s.m, s.sd = X.mean(0), X.std(0) + 1e-9; Z = np.c_[np.ones(len(X)), (X - s.m) / s.sd]; w = np.zeros(Z.shape[1])
        for _ in range(30):
            p = 1 / (1 + np.exp(-Z @ w)); g = Z.T @ (p - y) + lam * np.r_[0, w[1:]]
            H = (Z * (p * (1 - p))[:, None]).T @ Z + lam * np.diag(np.r_[0, np.ones(len(w) - 1)]); w -= np.linalg.solve(H, g)
        s.w = w; return s
    def pred(s, X): return 1 / (1 + np.exp(-np.c_[np.ones(len(X)), (X - s.m) / s.sd] @ s.w))
class GBM:
    def __init__(s, depth=3, n=150, lr=0.05, minleaf=40, lam=1.0): s.d, s.n, s.lr, s.ml, s.lam = depth, n, lr, minleaf, lam
    def fit(s, X, y):
        s.edges = [np.unique(np.quantile(X[:, j], np.linspace(0, 1, 33)[1:-1])) for j in range(X.shape[1])]
        B = s.bin(X); s.f0 = np.log(y.mean() / (1 - y.mean())); f = np.full(len(y), s.f0); s.trees = []
        for _ in range(s.n):
            p = 1 / (1 + np.exp(-f)); g, h = p - y, p * (1 - p); t = s.grow(B, g, h, np.arange(len(y)), 0); s.trees.append(t); f += s.lr * s.apply(t, B)
        return s
    def bin(s, X): return np.stack([np.searchsorted(e, X[:, j], "right") for j, e in enumerate(s.edges)], 1)
    def grow(s, B, g, h, idx, dep):
        G, H = g[idx].sum(), h[idx].sum(); leaf = ("L", -G / (H + s.lam))
        if dep == s.d or len(idx) < 2 * s.ml: return leaf
        best = (0, None)
        for j in range(B.shape[1]):
            gb = np.bincount(B[idx, j], g[idx], 33); hb = np.bincount(B[idx, j], h[idx], 33); cb = np.bincount(B[idx, j], minlength=33)
            gl, hl, cl = np.cumsum(gb)[:-1], np.cumsum(hb)[:-1], np.cumsum(cb)[:-1]
            ok = (cl >= s.ml) & (len(idx) - cl >= s.ml)
            gain = np.where(ok, gl ** 2 / (hl + s.lam) + (G - gl) ** 2 / (H - hl + s.lam) - G ** 2 / (H + s.lam), 0)
            k = int(np.argmax(gain))
            if gain[k] > best[0]: best = (gain[k], (j, k))
        if best[1] is None: return leaf
        j, k = best[1]; m = B[idx, j] <= k
        return ("S", j, k, s.grow(B, g, h, idx[m], dep + 1), s.grow(B, g, h, idx[~m], dep + 1))
    def apply(s, t, B):
        if t[0] == "L": return np.full(len(B), t[1])
        m = B[:, t[1]] <= t[2]; o = np.empty(len(B)); o[m] = s.apply(t[3], B[m]); o[~m] = s.apply(t[4], B[~m]); return o
    def pred(s, X):
        B = s.bin(X); f = np.full(len(X), s.f0)
        for t in s.trees: f += s.lr * s.apply(t, B)
        return 1 / (1 + np.exp(-f))
MODELS = {"logistic": lambda: Logit(), "boost_additive_d1": lambda: GBM(depth=1, n=200), "boost_interact_d3": lambda: GBM(depth=3)}
def boot_auc(y, p, days, n=300):
    ud = np.unique(days); idx = {d: np.where(days == d)[0] for d in ud}; out = []
    for _ in range(n):
        ii = np.concatenate([idx[d] for d in rng.choice(ud, len(ud))]); out.append(auc(y[ii], p[ii]))
    return np.nanpercentile(out, [2.5, 97.5])
res, imp, uni, calib = [], [], [], {}
for tn, (keep, lab) in TASKS.items():
    rs = [r for r in R if keep(r)]; y = np.array([lab(r) for r in rs], float); days = np.array([r["day"] for r in rs])
    X = np.array([[r[f] for f in F] for r in rs], float); tr = days != HO; cvdays = [d for d in np.unique(days[tr])]
    # univariate: AUC of each feature alone (CV-free, train days), day-block bootstrap
    for j, f in enumerate(F):
        a = auc(y[tr], X[tr, j]); lo, hi = boot_auc(y[tr], X[tr, j], days[tr], 200)
        p = 2 * min(np.mean(np.array([lo, hi]) > .5) if False else 0, 1)
        uni.append(dict(task=tn, feature=f, tv=int(f in TVF), auc=round(a, 3), lo=round(lo, 3), hi=round(hi, 3), strength=round(abs(a - .5), 3)))
    for fs_name, cols in (("all", list(range(len(F)))), ("tv_only", [j for j, f in enumerate(F) if f in TVF])):
        for mn, mk in MODELS.items():
            P = np.zeros(tr.sum()); yt, dt, Xt = y[tr], days[tr], X[tr][:, cols]; base = np.zeros(tr.sum())
            pi = np.zeros((len(cvdays), len(cols)))
            for k, d in enumerate(cvdays):
                te = dt == d; m = mk().fit(Xt[~te], yt[~te]); P[te] = m.pred(Xt[te]); base[te] = yt[~te].mean()
                if fs_name == "all" and mn == "boost_interact_d3":
                    a0 = auc(yt[te], P[te])
                    for c in range(len(cols)):
                        Xp = Xt[te].copy(); Xp[:, c] = rng.permutation(Xp[:, c]); pi[k, c] = a0 - auc(yt[te], m.pred(Xp))
            if fs_name == "all" and mn == "boost_interact_d3":
                for c, j in enumerate(cols):
                    imp.append(dict(task=tn, feature=F[j], tv=int(F[j] in TVF), auc_drop=round(pi[:, c].mean(), 4),
                                    days_positive=int((pi[:, c] > 0).sum()), of_days=len(cvdays)))
                q = np.quantile(P, np.linspace(0, 1, 11)); bi = np.clip(np.searchsorted(q, P, "right") - 1, 0, 9)
                calib[tn] = [(float(P[bi == b].mean()), float(yt[bi == b].mean())) for b in range(10)]
            a = auc(yt, P); lo, hi = boot_auc(yt, P, dt)
            mh = mk().fit(Xt, yt); ph = mh.pred(X[~tr][:, cols]); yh = y[~tr]
            res.append(dict(task=tn, features=fs_name, model=mn, n_cv=int(tr.sum()), base_rate=round(yt.mean(), 3), cv_auc=round(a, 3), cv_lo=round(lo, 3), cv_hi=round(hi, 3),
                            cv_brier_skill=round(bss(yt, P, base), 3), n_holdout=int((~tr).sum()), holdout_auc=round(auc(yh, ph), 3), holdout_brier_skill=round(bss(yh, ph, np.full(len(yh), yt.mean())), 3)))
            print(res[-1], file=sys.stderr)
json.dump(dict(res=res, imp=imp, uni=uni, calib=calib), open(f"{OUT}/model_results.json", "w"))
