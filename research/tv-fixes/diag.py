"""Steps 0-4 and Q6: where and why the TradingView readings disagree with the real book, and which
TV-computable changes fix them. Ground truth = aggressor trades + full-depth book rebuilt from mbo/."""
import sys, os, json, csv, collections, random, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from common import *
RAW, PIL, TVB, OUT = sys.argv[1:5]
rng = random.Random(5)
bars, NTR, D15 = load(RAW, TVB)
N = len(bars); day = [b["day"] for b in bars]
O, Hh, Ll, C, V, ATR = (np.array([b[x] for b in bars]) for x in ("o", "h", "l", "c", "v", "atr"))
DTV = np.array([b["tvDelta"] for b in bars]); DRL = np.array([b["realDelta"] for b in bars])
dayk = collections.defaultdict(list)
for k in range(N): dayk[day[k]].append(k)
lastk = {d: ks[-1] for d, ks in dayk.items()}
REPORT = []   # every row that carries a p goes into one BH family

# ---------- TV-computable conditions (rolling windows only, past and current bar) ----------
rng_ = Hh - Ll
cond = {}
cond["range_vs_median60"] = np.array([rng_[k] / max(np.median(rng_[max(0, k - 60):k]) if k else rng_[k], TICK) for k in range(N)])
cond["close_location"] = np.where(rng_ > 0, (C - Ll) / np.where(rng_ > 0, rng_, 1), 0.5)
cond["volume_rank240"] = np.array([100 * np.mean(V[max(0, k - 240):k + 1] <= V[k]) for k in range(N)])
cond["speed_ticks_per_s"] = np.abs(C - O) / TICK / 60
cond["trade_count_rank240"] = np.array([100 * np.mean(NTR[max(0, k - 240):k + 1] <= NTR[k]) for k in range(N)])
BUCK = {"range_vs_median60": [0, .75, 1.25, 2, 1e9], "close_location": [0, .2, .4, .6, .8, 1.0001],
        "volume_rank240": [0, 25, 50, 75, 90, 101], "speed_ticks_per_s": [0, .05, .15, .3, 1e9], "trade_count_rank240": [0, 25, 50, 75, 90, 101],
        "wall_age_bars": [0, 15, 60, 180, 1e9], "test_number": [1, 2, 3, 1e9], "wall_size_rank": [0, 92, 96, 99, 100.01], "dist_to_wall_pts": [0, 1e-9, 2, 5, 1e9],
        "bubble_bin": [1, 2, 3, 5], "bars_to_decision": [1, 2, 3, 1e9]}
NEEDS_BOOK = {"trade_count_rank240"}  # trade count is not available to Pine on a futures chart
def bname(c, x):
    e = BUCK[c]
    for i in range(len(e) - 1):
        if e[i] <= x < e[i + 1]:
            lo, hi = e[i], e[i + 1]
            if c == "dist_to_wall_pts" and lo == 0: return "inside"
            if c == "test_number": return {1: "1st", 2: "2nd", 3: "3rd+"}[int(lo)]
            if c in ("bubble_bin", "bars_to_decision") and hi - lo == 1: return f"{int(lo)}"
            if c == "dist_to_wall_pts" and lo < 1e-6: lo = 0
            cap = 1 if c == "close_location" else (100 if "rank" in c else hi)
            return f"{lo:g}–{min(hi, cap):g}" if hi < 1e8 else f"≥{lo:g}"
    return None
def bar_cond(k): return {c: float(cond[c][k]) for c in ("range_vs_median60", "close_location", "volume_rank240", "speed_ticks_per_s", "trade_count_rank240")}

# ================= STEP 0: delta source =================
real_sign = np.sign(DRL)
S0 = []
for name, Dx, how in (("close location, 1m bar (current default)", DTV, "default engine, no seconds data"),
                      ("close location, 15 s intrabars", D15, "'My plan has seconds data' on"),
                      ("footprint buy/sell (Footprint engine)", DRL, "engine 'Footprint' + seconds data")):
    rows = [dict(day=day[k], err=float(np.sign(Dx[k]) != real_sign[k] or Dx[k] == 0)) for k in range(N) if day[k] in P10 and DRL[k] != 0]
    rows30 = [dict(day=day[k], err=float(np.sign(Dx[k]) != real_sign[k] or Dx[k] == 0)) for k in range(N) if day[k] in P10 and abs(bars[k]["realDp"]) >= 30]
    b = boot(rows, "err", P10); b30 = boot(rows30, "err", P10)
    cor = np.corrcoef([100 * Dx[k] / V[k] for k in range(N) if day[k] in P10 and V[k] > 0], [bars[k]["realDp"] for k in range(N) if day[k] in P10 and V[k] > 0])[0, 1]
    S0.append(dict(source=name, when_tv_uses_it=how, sign_error=b["value"], lo=b["lo"], hi=b["hi"], sign_error_onesided_bars=b30["value"], lo30=b30["lo"], hi30=b30["hi"], corr_delta_pct=cor, n=b["n"], days=b["days"]))
for src, Dx in (("15 s", D15),):
    a = [dict(day=day[k], e1=float(np.sign(DTV[k]) != real_sign[k]), e2=float(np.sign(Dx[k]) != real_sign[k])) for k in range(N) if day[k] in P10 and DRL[k] != 0]
    r = boot(a, "e2", P10, a, "e1"); REPORT.append(dict(step="0", item="Q1 delta sign error: 15 s close location minus 1m close location", **r))
dump(S0, f"{OUT}/step0_delta_source.csv")

# ================= STEP 1: labels =================
lab = list(csv.DictReader(open(f"{TVB}/book_labels.csv")))
WE = json.load(open(f"{TVB}/walls_events.json"))
pw = {d: json.load(open(f"{PIL}/walls_{d}.json"))["walls"] for d in ALL}
app = {d: json.load(open(f"{RAW}/ev_{d}.json"))["events"] for d in ALL}
TVB_ = np.array([int(b["bubBin"]) * (int(b["bubSide"]) or 1) for b in bars]); RB = np.array([int(b["realBubble"]) for b in bars])
L = {}
L["Q1 bar delta sign"] = [dict(day=day[k], k=k, err=float(np.sign(DTV[k]) != real_sign[k]), **bar_cond(k)) for k in range(N) if day[k] in P10 and DRL[k] != 0]
L["Q2 bubble precision"] = [dict(day=day[k], k=k, err=float(not (RB[k] != 0 and np.sign(RB[k]) == np.sign(TVB_[k]))), **bar_cond(k)) for k in range(N) if day[k] in P10 and TVB_[k] != 0]
L["Q2 bubble recall (misses)"] = [dict(day=day[k], k=k, err=float(not (TVB_[k] != 0 and np.sign(RB[k]) == np.sign(TVB_[k]))), **bar_cond(k)) for k in range(N) if day[k] in P10 and RB[k] != 0]
ST = [r for r in lab if r["kind"] == "status" and r["day"] in P10]
def refill(r): return float(float(r["traded"]) >= 2 * max(float(r["rest_peak"] or 0), 1))
L["Q3 absorbed ✗ = refill"] = []
for r in ST:
    if r["st"] != "-1": continue
    kb, k = int(r["kb"]), int(r["k"])
    L["Q3 absorbed ✗ = refill"].append(dict(day=r["day"], k=k, err=1 - refill(r), bubble_bin=float(abs(TVB_[kb])), bars_to_decision=float(k - kb), **bar_cond(kb)))
# Q4: wall tests; wall age, test number, size rank (zone's peak row among session rows, cumulative to the test bar), distance at bar start
tests = [e for e in WE if e["kind"] == "test"]
need = collections.defaultdict(list)
for e in tests: need[e["day"]].append(e)
rank_at = {}
for d, es in need.items():
    bykb = collections.defaultdict(list)
    for e in es: bykb[e["k"]].append(e)
    rows = collections.Counter(); ks = set(dayk[d]); tl = collections.defaultdict(list)
    for l in open(f"{RAW}/trades_{d}.csv"):
        t, p, s, _ = l.split(","); tl[int(t) // 60000 * 60000].append((int(p) // 8, int(s)))
    for k in dayk[d]:
        for row, s in tl.get(int(bars[k]["t"]), []): rows[row] += s
        for e in bykb.get(k, []):
            zr = [round(e["lo"] / 2) + j for j in range(3)]; pk = max(rows.get(x, 0) for x in zr)
            vals = np.array(list(rows.values())); rank_at[(d, k, e["wid"])] = 100 * np.mean(vals <= pk)
L["Q4 wall test = real resting wall"] = []
for e in tests:
    k = e["k"]; s = int(bars[k]["t"]) // 1000; lo_t, hi_t = round(e["lo"] / TICK), round(e["hi"] / TICK)
    fd = any(lo_t <= w["price"] < hi_t and w["birth"] <= s <= w["end"] for w in pw[e["day"]])
    o = O[k]; dist = 0.0 if e["lo"] <= o <= e["hi"] else min(abs(o - e["lo"]), abs(o - e["hi"]))
    L["Q4 wall test = real resting wall"].append(dict(day=e["day"], k=k, err=float(not fd), wall_age_bars=float(k - e["created"]), test_number=float(e["testno"]),
        wall_size_rank=float(rank_at[(e["day"], k, e["wid"])]), dist_to_wall_pts=float(dist), **bar_cond(k)))
DAYS_OF = {"Q4 wall test = real resting wall": ALL}
S1 = []
for q, rows in L.items():
    b = boot(rows, "err", DAYS_OF.get(q, P10)); S1.append(dict(label=q, error_rate=b["value"], lo=b["lo"], hi=b["hi"], h1=b["h1"], h2=b["h2"], n=b["n"], days=b["days"]))
dump(S1, f"{OUT}/step1_labels.csv")

# ================= STEP 2: error rate by condition bucket =================
S2 = []
for q, rows in L.items():
    days = DAYS_OF.get(q, P10)
    for c in [c for c in BUCK if c in rows[0]]:
        for r in rows: r["_b"] = bname(c, r[c])
        for bk in [x for x in dict.fromkeys(bname(c, v) for v in sorted(r[c] for r in rows)) if x]:
            A = [r for r in rows if r["_b"] == bk]; R = [r for r in rows if r["_b"] != bk]
            if len(A) < 10 or len(R) < 10: continue
            m = boot(A, "err", days); dlt = boot(A, "err", days, R)
            row = dict(step="2", label=q, condition=c, bucket=bk, needs_book="Y" if c in NEEDS_BOOK else "N", n=m["n"], days=m["days"],
                       error_rate=m["value"], lo=m["lo"], hi=m["hi"], vs_rest=dlt["value"], vs_lo=dlt["lo"], vs_hi=dlt["hi"], h1=dlt["h1"], h2=dlt["h2"], p=dlt["p"])
            S2.append(row); REPORT.append(row)

# ================= STEP 3: depth-3 tree and logistic, leave-one-day-out =================
def tree_fit(X, y, depth, minleaf=20):
    if depth == 0 or len(y) < 2 * minleaf or y.min() == y.max(): return ("leaf", y.mean())
    best = None
    for j in range(X.shape[1]):
        for t in np.unique(np.quantile(X[:, j], np.linspace(.05, .95, 19))):
            m = X[:, j] <= t; a, b = y[m], y[~m]
            if len(a) < minleaf or len(b) < minleaf: continue
            g = len(a) * a.mean() * (1 - a.mean()) + len(b) * b.mean() * (1 - b.mean())
            if best is None or g < best[0]: best = (g, j, t)
    if best is None: return ("leaf", y.mean())
    _, j, t = best; m = X[:, j] <= t
    return ("split", j, t, tree_fit(X[m], y[m], depth - 1, minleaf), tree_fit(X[~m], y[~m], depth - 1, minleaf))
def tree_pred(tr, x):
    while tr[0] == "split": tr = tr[3] if x[tr[1]] <= tr[2] else tr[4]
    return tr[1]
def tree_text(tr, names, ind=""):
    if tr[0] == "leaf": return f"{ind}→ error {tr[1]:.2f}\n"
    return f"{ind}{names[tr[1]]} ≤ {tr[2]:.3g}\n" + tree_text(tr[3], names, ind + "  ") + f"{ind}{names[tr[1]]} > {tr[2]:.3g}\n" + tree_text(tr[4], names, ind + "  ")
def logit_fit(X, y, lam=1.0, it=300):
    mu, sd = X.mean(0), X.std(0) + 1e-9; Z = (X - mu) / sd; Z1 = np.c_[np.ones(len(Z)), Z]; w = np.zeros(Z1.shape[1])
    for _ in range(it):
        p = 1 / (1 + np.exp(-Z1 @ w)); g = Z1.T @ (p - y) + lam * np.r_[0, w[1:]]
        Hm = (Z1 * (p * (1 - p))[:, None]).T @ Z1 + lam * np.diag(np.r_[0, np.ones(len(w) - 1)])
        w -= np.linalg.solve(Hm, g)
    return mu, sd, w
def logit_pred(m, X):
    mu, sd, w = m; return 1 / (1 + np.exp(-(np.c_[np.ones(len(X)), (X - mu) / sd] @ w)))
def auc(y, p):
    o = np.argsort(p); r = np.empty(len(p)); r[o] = np.arange(1, len(p) + 1)
    n1 = y.sum(); n0 = len(y) - n1
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0) if n1 and n0 else float("nan")
S3 = []; TREES = {}
for q, rows in L.items():
    feats = [c for c in BUCK if c in rows[0] and c not in NEEDS_BOOK]
    X = np.array([[r[c] for c in feats] for r in rows]); y = np.array([r["err"] for r in rows]); dd = np.array([r["day"] for r in rows])
    pt, pl, pb = np.zeros(len(y)), np.zeros(len(y)), np.zeros(len(y))
    for d in sorted(set(dd)):
        tr, te = dd != d, dd == d
        if te.sum() == 0: continue
        t = tree_fit(X[tr], y[tr], 3); pt[te] = [tree_pred(t, x) for x in X[te]]
        pl[te] = logit_pred(logit_fit(X[tr], y[tr]), X[te]); pb[te] = y[tr].mean()
    full = tree_fit(X, y, 3); TREES[q] = tree_text(full, feats)
    lm = logit_fit(X, y); coefs = sorted(zip(feats, lm[2][1:]), key=lambda z: -abs(z[1]))
    brier = lambda p: float(np.mean((p - y) ** 2))
    # split importance: total impurity drop by feature in the full tree
    imp = collections.Counter()
    def walk(tr, Xs, ys):
        if tr[0] == "leaf": return
        m = Xs[:, tr[1]] <= tr[2]; a, b = ys[m], ys[~m]
        imp[feats[tr[1]]] += len(ys) * ys.mean() * (1 - ys.mean()) - len(a) * a.mean() * (1 - a.mean()) - len(b) * b.mean() * (1 - b.mean())
        walk(tr[3], Xs[m], ys[m]); walk(tr[4], Xs[~m], ys[~m])
    walk(full, X, y)
    S3.append(dict(label=q, n=len(y), base_error=float(y.mean()), cv_auc_tree=auc(y, pt), cv_auc_logit=auc(y, pl),
                   brier_base=brier(pb), brier_tree=brier(pt), brier_logit=brier(pl),
                   brier_skill_tree=1 - brier(pt) / brier(pb), brier_skill_logit=1 - brier(pl) / brier(pb),
                   top_tree=" ; ".join(f"{k} {v / max(sum(imp.values()), 1e-9):.0%}" for k, v in imp.most_common(3)),
                   top_logit=" ; ".join(f"{k} {v:+.2f}" for k, v in coefs[:3])))
dump(S3, f"{OUT}/step3_models.csv")
open(f"{OUT}/step3_trees.txt", "w").write("\n".join(f"== {q}\n{t}" for q, t in TREES.items()))

# ================= STEP 4: fixes (fixed menu, scored against the book) =================
S4 = []
def fixrow(label, change, before, after, metric, days, ptag, export, book, panel_row):
    r = boot(after, metric, days, before, metric)
    base = boot(before, metric, days); new = boot(after, metric, days)
    row = dict(step="4", label=label, change=change, metric=metric, before=base["value"], before_lo=base["lo"], before_hi=base["hi"],
               after=new["value"], after_lo=new["lo"], after_hi=new["hi"], gain=r["value"], gain_lo=r["lo"], gain_hi=r["hi"], h1=r["h1"], h2=r["h2"], p=r["p"],
               n_before=base["n"], n_after=new["n"], touches_export=export, needs_book=book, panel_row=panel_row)
    S4.append(row); REPORT.append(row); return row
# Q1 sources and an abstain band
def q1rows(Dx, band=None, body=None):
    out = []
    for k in range(N):
        if day[k] not in P10 or DRL[k] == 0: continue
        cl = cond["close_location"][k]
        if band and band[0] < cl < band[1]: continue
        if body and abs(C[k] - O[k]) < body: continue
        out.append(dict(day=day[k], ok=float(np.sign(Dx[k]) == real_sign[k])))
    return out
q1b = q1rows(DTV)
fixrow("Q1 bar delta sign", "delta from 15 s intrabars (seconds data)", q1b, q1rows(D15), "ok", P10, "", "Y", "N", "Pressure / CVD / Aggression / Effort / bubbles")
fixrow("Q1 bar delta sign", "delta from request.footprint (Footprint engine)", q1b, q1rows(DRL), "ok", P10, "", "Y", "N", "Pressure / CVD / Aggression / Effort / bubbles")
fixrow("Q1 bar delta sign", "no side when the body is < 2 pts (8 ticks) (abstain; in-sample threshold)", q1b, q1rows(DTV, body=2.0), "ok", P10, "", "Y", "N", "Pressure / Aggression")
fixrow("Q1 bar delta sign", "no side when the body is < 4.5 pts (speed < 0.3 ticks/s) (abstain; in-sample threshold)", q1b, q1rows(DTV, body=4.5), "ok", P10, "", "Y", "N", "Pressure / Aggression")
fixrow("Q1 bar delta sign", "no side when close location is 0.35–0.65 (abstain)", q1b, q1rows(DTV, (.35, .65)), "ok", P10, "", "Y", "N", "Pressure / Aggression")
# Q2 bubbles: precision and recall against real-delta bubbles, for alternative rules
def q2(TVx):
    P = [dict(day=day[k], ok=float(RB[k] != 0 and np.sign(RB[k]) == np.sign(TVx[k]))) for k in range(N) if day[k] in P10 and TVx[k] != 0]
    R = [dict(day=day[k], ok=float(TVx[k] != 0 and np.sign(RB[k]) == np.sign(TVx[k]))) for k in range(N) if day[k] in P10 and RB[k] != 0]
    return P, R
P0, R0 = q2(TVB_)
cl = cond["close_location"]; vr = cond["volume_rank240"]; rr = cond["range_vs_median60"]
alts = {"bubble ranks on 15 s close-location delta (seconds data)": bubbles(bars, D15, V),
        "bubble ranks on footprint delta (Footprint engine)": bubbles(bars, DRL, V),
        "keep TV bubble only if close location is extreme (≥0.85 buy / ≤0.15 sell)": np.where(((TVB_ > 0) & (cl >= .85)) | ((TVB_ < 0) & (cl <= .15)), TVB_, 0),
        "keep TV bubble only if volume rank ≥ 75 (240 bars)": np.where(vr >= 75, TVB_, 0),
        "keep TV bubble only if bin ≥ 2": np.where(np.abs(TVB_) >= 2, TVB_, 0)}
for nm, TVx in alts.items():
    P1, R1 = q2(TVx)
    fixrow("Q2 bubble precision", nm, P0, P1, "ok", P10, "", "Y", "N", "Latest bubble / Strongest")
    fixrow("Q2 bubble recall", nm, R0, R1, "ok", P10, "", "Y", "N", "Latest bubble / Strongest")
# Q3 absorbed filters (panel only: the latest-bubble status is not an export plot)
q3 = L["Q3 absorbed ✗ = refill"]
for r in q3: r["ok"] = 1 - r["err"]
for nm, f in (("show 'absorbed' only when the bubble was bin ≥ 2", lambda r: r["bubble_bin"] >= 2),
              ("show 'absorbed' only when decided within 2 bars", lambda r: r["bars_to_decision"] <= 2),
              ("show 'absorbed' only when the bubble bar's volume rank ≥ 75", lambda r: r["volume_rank240"] >= 75),
              ("show 'absorbed' only when the bubble bar's range ≥ 1.25× median", lambda r: r["range_vs_median60"] >= 1.25)):
    fixrow("Q3 absorbed ✗ precision", nm, q3, [r for r in q3 if f(r)], "ok", P10, "", "N", "N", "Latest bubble")
# Q4 wall filters (Walls v1.0 is a separate indicator; its data-window counts are not read by The Insider)
q4 = L["Q4 wall test = real resting wall"]
for r in q4: r["ok"] = 1 - r["err"]
for nm, f in (("count only the 1st test", lambda r: r["test_number"] == 1),
              ("only walls whose peak row ranks ≥ 96% of session rows", lambda r: r["wall_size_rank"] >= 96),
              ("only walls younger than 60 bars", lambda r: r["wall_age_bars"] < 60),
              ("only tests where the bar opens within 2 pts of the wall", lambda r: r["dist_to_wall_pts"] <= 2)):
    fixrow("Q4 wall has a real resting wall", nm, q4, [r for r in q4 if f(r)], "ok", ALL, "", "N", "N", "(Walls indicator)")

# ================= Q6: panel rows vs real flow =================
PT, PR, P15 = panel(bars, DTV), panel(bars, DRL), panel(bars, D15)
def fwd(Dx, k, w):
    e = min(k + w, lastk[day[k]]); return Dx[k + 1:e + 1].sum() if e > k else np.nan
Q6, DIS = [], []
def q6(row, rows, note="", key="err"):
    b = boot(rows, key, P10)
    if b is None or b["n"] < 10: return None
    r = dict(panel_row=row, check=note, error_rate=b["value"], lo=b["lo"], hi=b["hi"], h1=b["h1"], h2=b["h2"], n=b["n"], days=b["days"]); Q6.append(r); return r
idxP = [k for k in range(N) if day[k] in P10]
sgn = np.sign
def same_sign_err(a, b): return None if b == 0 or np.isnan(b) else float(sgn(a) != sgn(b) or a == 0)
rowsets = {}
rowsets["Pressure 6 bars"] = [dict(day=day[k], k=k, err=same_sign_err(PT["p6"][k], PR["p6"][k])) for k in idxP]
rowsets["Pressure 12 bars"] = [dict(day=day[k], k=k, err=same_sign_err(PT["p12"][k], PR["p12"][k])) for k in idxP]
cv15 = lambda P, k: P["cvd"][k] - (P["cvd"][k - 15] if k >= 15 and day[k - 15] == day[k] else 0)
rowsets["Session CVD (15-bar change)"] = [dict(day=day[k], k=k, err=same_sign_err(cv15(PT, k), cv15(PR, k))) for k in idxP]
for w in (5, 8, 15): rowsets[f"Aggression {w} bars"] = [dict(day=day[k], k=k, err=float(PT["agg"][w][k] != PR["agg"][w][k])) for k in idxP]
rowsets["Effort → result: absorbing"] = [dict(day=day[k], k=k, err=float(sgn(DRL[max(0, k - 29):k + 1].sum()) != -PT["effShown"][k])) for k in idxP if abs(PT["effShown"][k]) == 1]
for nm in ("slow", "fast"):
    w = 30 if nm == "slow" else 15
    rowsets[f"Conviction {nm} ({w}m)"] = [dict(day=day[k], k=k, lab=PT["conv"][nm]["lab"][k], live=PT["conv"][nm]["live"][k], dec=PT["conv"][nm]["dec"][k],
        err=same_sign_err(PT["conv"][nm]["side"][k], fwd(DRL, k, w))) for k in idxP if PT["conv"][nm]["side"][k] != 0]
tr15 = np.array([int(b["trend15"]) for b in bars]); stk = np.array([int(b["stack"]) for b in bars])
rowsets["Trend 15 bars"] = [dict(day=day[k], k=k, err=same_sign_err(tr15[k], fwd(DRL, k, 15))) for k in idxP if tr15[k] != 0]
rbd = np.zeros(N, int); cur = 0
for k in range(N):
    if k >= 10 and day[k - 10] == day[k]:
        hi, lo = Hh[k - 10:k].max(), Ll[k - 10:k].min(); cur = 1 if C[k] > hi else -1 if C[k] < lo else cur
    rbd[k] = cur
rowsets["Trend (chart, 10-bar breakout)"] = [dict(day=day[k], k=k, err=same_sign_err(rbd[k], fwd(DRL, k, 15))) for k in idxP if rbd[k] != 0]
stt = [b["state"] for b in bars]
for lbl, f in (("State: Stretched (young trend)", lambda s: s.startswith("Stretched")), ("State: Strong", lambda s: s == "Strong"),
               ("State: Building", lambda s: s == "Building"), ("State: Tired", lambda s: s.startswith("Tired")), ("State: Weak", lambda s: s == "Weak")):
    rowsets[lbl] = [dict(day=day[k], k=k, err=same_sign_err(stk[k], fwd(DRL, k, 15))) for k in idxP if stk[k] != 0 and f(stt[k])]
lbs = [(int(b["k"]), int(b["kb"]), int(b["st"]), int(b["side"]), refill(b)) for b in ST]
rowsets["Latest bubble: followed ✓"] = [dict(day=day[k], k=k, err=float(rf == 1 or sgn(DRL[kb + 1:k + 1].sum()) != sd)) for k, kb, st_, sd, rf in lbs if st_ == 1]
rowsets["Latest bubble: absorbed ✗"] = [dict(day=day[k], k=k, err=float(rf == 0)) for k, kb, st_, sd, rf in lbs if st_ == -1]
med240 = np.array([np.median(V[max(0, k - 240):k]) if k else V[k] for k in range(N)])
rowsets["Strongest · burst (bar volume ≥ 3× median): Δ side"] = [dict(day=day[k], k=k, err=same_sign_err(DTV[k], DRL[k])) for k in idxP if V[k] >= 3 * med240[k]]
win5 = []
for k in idxP:
    js = [j for j in range(max(0, k - 4), k + 1) if TVB_[j] != 0]
    if js:
        j = max(js, key=lambda j: (abs(TVB_[j]), V[j])); win5.append(dict(day=day[k], k=k, err=same_sign_err(TVB_[j], DRL[j])))
rowsets["Strongest 5m bubble: side"] = win5
for nm, rows in rowsets.items():
    rows = [r for r in rows if r["err"] is not None]; rowsets[nm] = rows
    q6(nm, rows, "vs real aggressor flow")
NOT_TESTABLE = ["Peers (ES1!, VIX): not in the bucket", "Conviction: the peers vote (ES1!, VIX)", "Pressure → price uses price only (no delta truth needed)", "Data rows (engine, coverage)"]
# panel rows by condition (worst bucket per row)
Q6C = []
for nm, rows in rowsets.items():
    if len(rows) < 40: continue
    for r in rows: r.update(bar_cond(r["k"]))
    for c in ("range_vs_median60", "close_location", "volume_rank240", "speed_ticks_per_s"):
        for r in rows: r["_b"] = bname(c, r[c])
        for bk in [x for x in dict.fromkeys(bname(c, v) for v in sorted(r[c] for r in rows)) if x]:
            A = [r for r in rows if r["_b"] == bk]; R = [r for r in rows if r["_b"] != bk]
            if len(A) < 10 or len(R) < 10: continue
            m = boot(A, "err", P10); dlt = boot(A, "err", P10, R)
            row = dict(step="Q6", label=nm, condition=c, bucket=bk, n=m["n"], days=m["days"], error_rate=m["value"], lo=m["lo"], hi=m["hi"],
                       vs_rest=dlt["value"], vs_lo=dlt["lo"], vs_hi=dlt["hi"], h1=dlt["h1"], h2=dlt["h2"], p=dlt["p"])
            Q6C.append(row); REPORT.append(row)
# disagreements between rows
pairs = (("Pressure 6 up/down vs Session CVD 15-bar change", lambda k: sgn(PT["p6"][k]) != sgn(cv15(PT, k)), "Pressure 6 bars"),
         ("Pressure 6 vs Aggression 8 (when aggression has a side)", lambda k: PT["agg"][8][k] != 0 and sgn(PT["p6"][k]) != PT["agg"][8][k], "Pressure 6 bars"),
         ("Trend 15 vs Pressure 12", lambda k: tr15[k] != 0 and sgn(PT["p12"][k]) != tr15[k], "Trend 15 bars"),
         ("Pressure 6 vs Session CVD: is the CVD row wrong?", lambda k: sgn(PT["p6"][k]) != sgn(cv15(PT, k)), "Session CVD (15-bar change)"))
for nm, f, target in pairs:
    rows = rowsets[target]; A = [r for r in rows if f(r["k"])]; B_ = [r for r in rows if not f(r["k"])]
    if len(A) < 10 or len(B_) < 10: continue
    d_ = boot(A, "err", P10, B_)
    row = dict(step="Q6-disagree", label=nm, row_checked=target, share_disagree=len(A) / len(rows), err_when_disagree=boot(A, "err", P10)["value"],
               err_when_agree=boot(B_, "err", P10)["value"], diff=d_["value"], lo=d_["lo"], hi=d_["hi"], h1=d_["h1"], h2=d_["h2"], n=len(A), p=d_["p"])
    DIS.append(row); REPORT.append(row)
# Phase 1 checks
PH = []
a8, a5 = rowsets["Aggression 8 bars"], rowsets["Aggression 5 bars"]
pk = {(r["day"], r["k"]): r["err"] for r in a5}
pair = [dict(day=r["day"], e8=r["err"], e5=pk[(r["day"], r["k"])]) for r in a8 if (r["day"], r["k"]) in pk]
d85 = boot(pair, "e5", P10, pair, "e8")
row = dict(step="Phase1", label="Aggression window 5 minus 8 (error vs real flow)", value=d85["value"], lo=d85["lo"], hi=d85["hi"], h1=d85["h1"], h2=d85["h2"], p=d85["p"], n=d85["n"])
PH.append(row); REPORT.append(row)
for nm in ("slow", "fast"):
    rs = rowsets[f"Conviction {nm} ({30 if nm == 'slow' else 15}m)"]
    allc = [k for k in idxP]
    one_live = sum(1 for k in allc if PT["conv"][nm]["live"][k] == 1); one_dec = [r for r in rs if r["dec"] == 1]; two = [r for r in rs if r["dec"] >= 2]
    PH.append(dict(step="Phase1", label=f"Conviction {nm}: closed bars with only 1 live vote", value=one_live / len(allc), n=one_live,
                   note="peers are not rebuilt here, so 2 votes (aggression, effort) are live after warm-up; in TV the third (peers) can drop out"))
    if len(one_dec) >= 10 and len(two) >= 10:
        d_ = boot(one_dec, "err", P10, two)
        row = dict(step="Phase1", label=f"Conviction {nm}: rests on 1 decisive vote minus 2 decisive votes (error)", value=d_["value"], lo=d_["lo"], hi=d_["hi"],
                   h1=d_["h1"], h2=d_["h2"], p=d_["p"], n=len(one_dec), share=len(one_dec) / len(rs), err_one=boot(one_dec, "err", P10)["value"], err_two=boot(two, "err", P10)["value"])
        PH.append(row); REPORT.append(row)
# delta-source change applied to each delta-driven panel row (what the row would show with 15 s / footprint delta)
CH = []
for nm, getter in (("Pressure 6 bars", lambda P, k: P["p6"][k]), ("Pressure 12 bars", lambda P, k: P["p12"][k]), ("Session CVD (15-bar change)", cv15)):
    for src, P in (("15 s intrabars", P15), ("footprint", PR)):
        e = [dict(day=day[k], err=same_sign_err(getter(P, k), getter(PR, k))) for k in idxP]; e = [x for x in e if x["err"] is not None]
        CH.append(dict(row=nm, change=f"delta from {src}", new_error=boot(e, "err", P10)["value"]))
for w in (8,):
    for src, P in (("15 s intrabars", P15), ("footprint", PR)):
        e = [dict(day=day[k], err=float(P["agg"][w][k] != PR["agg"][w][k])) for k in idxP]
        CH.append(dict(row=f"Aggression {w} bars", change=f"delta from {src}", new_error=boot(e, "err", P10)["value"]))
for nm in ("slow", "fast"):
    w = 30 if nm == "slow" else 15
    for src, P in (("15 s intrabars", P15), ("footprint", PR)):
        e = [dict(day=day[k], err=same_sign_err(P["conv"][nm]["side"][k], fwd(DRL, k, w))) for k in idxP if P["conv"][nm]["side"][k] != 0]
        e = [x for x in e if x["err"] is not None]
        CH.append(dict(row=f"Conviction {nm} ({w}m)", change=f"delta from {src}", new_error=boot(e, "err", P10)["value"], n=len(e)))
    e = [r for r in rowsets[f"Conviction {nm} ({w}m)"] if r["dec"] >= 2]
    CH.append(dict(row=f"Conviction {nm} ({w}m)", change="show a side only when both live votes agree (else 'thin')", new_error=boot(e, "err", P10)["value"], n=len(e),
                   shown_share=len(e) / max(len(rowsets[f"Conviction {nm} ({w}m)"]), 1)))
e = [dict(day=day[k], err=float(sgn(DRL[max(0, k - 29):k + 1].sum()) != -PR["effShown"][k])) for k in idxP if abs(PR["effShown"][k]) == 1]
CH.append(dict(row="Effort → result: absorbing", change="delta from footprint", new_error=boot(e, "err", P10)["value"] if len(e) >= 10 else None, n=len(e)))
e = [dict(day=day[k], err=float(sgn(DRL[max(0, k - 29):k + 1].sum()) != -P15["effShown"][k])) for k in idxP if abs(P15["effShown"][k]) == 1]
CH.append(dict(row="Effort → result: absorbing", change="delta from 15 s intrabars", new_error=boot(e, "err", P10)["value"] if len(e) >= 10 else None, n=len(e)))

m = bh(REPORT)
dump(S2, f"{OUT}/step2_error_by_condition.csv"); dump(S4, f"{OUT}/step4_fixes.csv"); dump(Q6, f"{OUT}/q6_panel_rows.csv")
dump(Q6C, f"{OUT}/q6_rows_by_condition.csv"); dump(DIS, f"{OUT}/q6_disagreement.csv"); dump(PH, f"{OUT}/phase1_checks.csv"); dump(CH, f"{OUT}/q6_changes.csv")
json.dump(dict(S0=S0, S1=S1, S2=S2, S3=S3, S4=S4, Q6=Q6, Q6C=Q6C, DIS=DIS, PH=PH, CH=CH, NOT=NOT_TESTABLE, bh=m), open(f"{OUT}/results.json", "w"), default=float)
print("BH family:", m)
