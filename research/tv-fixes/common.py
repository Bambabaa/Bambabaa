"""Shared loading, delta sources, P10.4 readings recomputed for any delta source, bootstrap and BH."""
import csv, json, math, bisect, collections, datetime, random
import numpy as np
ALL = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10"]
P10 = ALL[1:]; H1 = set(ALL[:4]); TICK = 0.25

def load(RAW, TVB):
    bars = list(csv.DictReader(open(f"{TVB}/bars.csv")))
    for b in bars:
        for c in ("t", "o", "h", "l", "c", "v", "atr", "tvDelta", "realDelta", "realDp", "tvDp"): b[c] = float(b[c] or 0)
    idx = {int(b["t"]): k for k, b in enumerate(bars)}
    n = len(bars); sub = [dict() for _ in range(n)]; ntr = np.zeros(n)
    for d in ALL:
        for l in open(f"{RAW}/trades_{d}.csv"):
            t, p, s, _ = l.split(","); t = int(t); k = idx.get(t // 60000 * 60000)
            if k is None: continue
            ntr[k] += 1; j = (t % 60000) // 15000; px = int(p) * TICK; s = int(s)
            x = sub[k].get(j)
            if x is None: sub[k][j] = [px, px, px, px, s]
            else: x[1] = max(x[1], px); x[2] = min(x[2], px); x[3] = px; x[4] += s
    # close location over 15-second intrabars (the Pine intra() rule, prior close / last sign for dojis)
    d15 = np.zeros(n); pc, ps = None, 0
    for k in range(n):
        tot = 0.0
        for j in sorted(sub[k]):
            o, h, l, c, v = sub[k][j]
            sgn = 1 if c > o else -1 if c < o else 1 if (pc is not None and c > pc) else -1 if (pc is not None and c < pc) else ps
            rg = h - l; b = v * (c - l) / rg if rg > 0 else (v if sgn > 0 else 0.0 if sgn < 0 else v / 2)
            tot += 2 * b - v; pc = c
            if sgn: ps = sgn
        d15[k] = tot
    return bars, ntr, d15

def ny_hour(ms): return datetime.datetime.fromtimestamp(ms / 1000 - 5 * 3600, datetime.timezone.utc).hour

def bubbles(bars, D, V):
    dist, hist = collections.defaultdict(list), collections.defaultdict(collections.deque)
    def rank(key, x):
        s = dist[key]; return 100.0 * bisect.bisect_right(s, x) / len(s) if len(s) >= 50 else None
    def push(key, x):
        bisect.insort(dist[key], x); hist[key].append(x)
        if len(hist[key]) > 400: old = hist[key].popleft(); dist[key].pop(bisect.bisect_left(dist[key], old))
    lastB = {0: None, 1: None}; lastN = {0: 0, 1: 0}; out = np.zeros(len(D), int)
    for k, b in enumerate(bars):
        d, v = D[k], V[k]; dp = 100 * d / v if v > 0 else 0.0; side = 0 if d >= 0 else 1
        h = ny_hour(b["t"]); bucket = 1 if 3 <= h < 8 else 2 if 8 <= h < 12 else 3 if 12 <= h < 17 else 0
        slot = bucket * 2 + side
        dR, vR, gR = rank(("d", slot), abs(d)), rank(("v", slot), v), rank("g", v)
        push(("d", slot), abs(d)); push(("v", slot), v); push("g", v)
        raw = 0
        if dR is not None and vR is not None and abs(dp) >= 30 and vR >= 50 and gR is not None and gR >= 40:
            raw = 4 if dR >= 99.5 else 3 if dR >= 98 else 2 if dR >= 95 else 1 if dR >= 90 else 0
        pb = lastB[side]; binv = 0 if (pb is not None and k - pb <= 3 and raw <= lastN[side]) else raw
        if binv > 0: lastB[side], lastN[side] = k, binv
        out[k] = binv * (1 if d >= 0 else -1)
    return out

def roll_sum(x, n):
    c = np.concatenate([[0.0], np.cumsum(x)]); i = np.arange(len(x)); return c[i + 1] - c[np.maximum(0, i + 1 - n)]

def zser(x, n):
    x = np.asarray(x, float); out = np.full(len(x), np.nan)
    for i in range(n - 1, len(x)):
        w = x[i - n + 1:i + 1]
        if np.isnan(w).any(): continue
        sd = w.std(); out[i] = (x[i] - w.mean()) / sd if sd > 0 else np.nan
    return out

def effk(ez, rz):
    if np.isnan(ez) or np.isnan(rz): return 0
    if ez <= -1.5 and rz >= 0: return 1
    if ez >= 1.5 and rz <= 0: return -1
    if abs(ez) < 0.5 and abs(rz) >= 1: return 3
    if (ez > 0) == (rz > 0) and abs(rz) >= 0.5: return 2
    return 0

def panel(bars, D):
    """The panel rows that depend on delta, for a given delta series (closed bars, Pine rules)."""
    n = len(D); V = np.array([b["v"] for b in bars]); C = np.array([b["c"] for b in bars]); ATR = np.array([b["atr"] for b in bars])
    day = [b["day"] for b in bars]
    p6 = 100 * roll_sum(D, 6) / np.maximum(roll_sum(V, 6), 1); p12 = 100 * roll_sum(D, 12) / np.maximum(roll_sum(V, 12), 1)
    cvd = np.zeros(n); acc = 0.0
    for k in range(n):
        if k == 0 or day[k] != day[k - 1]: acc = 0.0
        acc += D[k]; cvd[k] = acc
    pos = (D > 0).astype(float); neg = (D < 0).astype(float)
    agg = {}
    for w in (5, 8, 15):
        ap, an = roll_sum(pos, w), roll_sum(neg, w)
        agg[w] = np.where(ap * 100 / w >= 60, 1, np.where(an * 100 / w >= 60, -1, 0))
    eff = roll_sum(D, 30) / np.maximum(roll_sum(V, 30), 1)
    res = np.array([(C[k] - C[k - 30]) / ATR[k] if k >= 30 and ATR[k] else np.nan for k in range(n)])
    effF = roll_sum(D, 15) / np.maximum(roll_sum(V, 15), 1)
    resF = np.array([(C[k] - C[k - 15]) / ATR[k] if k >= 15 and ATR[k] else np.nan for k in range(n)])
    EZ, RZ, EZF, RZF = zser(eff, 240), zser(res, 240), zser(effF, 240), zser(resF, 240)
    ek = np.array([effk(EZ[k], RZ[k]) for k in range(n)])
    shown = np.zeros(n, int); s = cand = run = 0
    for k in range(n):
        if not np.isnan(EZ[k]):
            run = run + 1 if ek[k] == cand else 1; cand = ek[k]
            if run >= 2 or s == ek[k]: s = ek[k]
        shown[k] = s
    stack = np.array([int(b["stack"]) for b in bars])
    snDir = np.where(stack != 0, stack, np.where(p12 >= 10, 1, np.where(p12 <= -10, -1, 0)))
    conv = {}
    for name, w, ez, rz in (("slow", 30, EZ, RZ), ("fast", 15, EZF, RZF)):
        prv = lambda x: np.concatenate([[0.0], x[:-1]])
        pp, nn = roll_sum(prv(pos), w), roll_sum(prv(neg), w)
        aS = np.sign(pp - nn); aF = np.maximum(pp, nn) / w; va = np.where(aF < 0.58, 0, aS)
        side, lab, live, dec = np.zeros(n, int), [""] * n, np.zeros(n, int), np.zeros(n, int)
        for k in range(n):
            kk = effk(ez[k], rz[k]); ve = None if np.isnan(ez[k]) else (1 if kk == 1 else -1 if kk == -1 else (1 if rz[k] > 0 else -1) if kk == 2 else 0)
            vs = [x for x in (va[k], ve) if x is not None]; live[k] = len(vs); dec[k] = sum(1 for x in vs if x != 0)
            nB, nS, d = sum(x == 1 for x in vs), sum(x == -1 for x in vs), snDir[k]
            if d == 0: lab[k] = "balance"; side[k] = 1 if nB > nS else -1 if nS > nB else 0
            else:
                wv = nB if d > 0 else nS; ag = nS if d > 0 else nB
                if ag * 2 > len(vs): lab[k] = "diverging"; side[k] = -d
                else:
                    cf = wv / len(vs); lab[k] = "strong" if cf >= 0.99 else "moderate" if cf >= 0.5 else "weak"; side[k] = d if cf >= 0.5 else 0
        conv[name] = dict(side=side, lab=lab, live=live, dec=dec)
    return dict(p6=p6, p12=p12, cvd=cvd, agg=agg, effRaw=ek, effShown=shown, conv=conv)

# ---------- bootstrap / BH ----------
brng = random.Random(11)
def per_day(rows, key, days):
    a = {d: [0, 0.0] for d in days}
    for r in rows:
        v = r.get(key)
        if r["day"] in a and v is not None and not (isinstance(v, float) and math.isnan(v)): a[r["day"]][0] += 1; a[r["day"]][1] += v
    return a
def stat(a, ds):
    n = sum(a[d][0] for d in ds); return sum(a[d][1] for d in ds) / n if n else None
def boot(rows, key, days, other=None, okey=None):
    """mean (or difference of means vs `other`) with a day-block bootstrap range and a two-sided p"""
    pa = per_day(rows, key, days); pb = per_day(other, okey or key, days) if other is not None else None
    f = (lambda ds: stat(pa, ds)) if pb is None else (lambda ds: None if stat(pa, ds) is None or stat(pb, ds) is None else stat(pa, ds) - stat(pb, ds))
    x = f(days)
    if x is None: return None
    bs = sorted(v for v in (f([brng.choice(days) for _ in days]) for _ in range(1000)) if v is not None)
    out = dict(value=x, lo=bs[int(.025 * len(bs))], hi=bs[int(.975 * len(bs)) - 1], n=sum(pa[d][0] for d in days), days=sum(1 for d in days if pa[d][0]),
               h1=f([d for d in days if d in H1]), h2=f([d for d in days if d not in H1]))
    if pb is not None:
        out["n_other"] = sum(pb[d][0] for d in days)
        out["p"] = min(1, 2 * min(sum(b <= 0 for b in bs) + 1, sum(b >= 0 for b in bs) + 1) / (len(bs) + 1))
    return out
def bh(rows):
    ps = sorted((r["p"], i) for i, r in enumerate(rows) if r.get("p") is not None); m = len(ps); prev = 1
    for rank in range(m, 0, -1):
        p, i = ps[rank - 1]; prev = min(prev, p * m / rank); rows[i]["q"] = prev
    return m
def dump(rows, fn):
    cols = list(dict.fromkeys(c for r in rows for c in r))
    with open(fn, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader()
        for r in rows: w.writerow({c: (round(v, 4) if isinstance(v, float) else v) for c, v in r.items()})
