"""Step 1: port of Flow Bubbles P10.4 (selected readings) and Walls v1.0 to Python, per closed 1m bar.
Input: bars_<d>.csv (tsMs,o,h,l,c,v) and trades_<d>.csv (tsRecvMs,priceTicks,size,side A/B/N) per day.
TV delta = close-location split of each 1m bar (what P10.4 computes on a 1m NQ1! chart).
Real delta = aggressor side from trades (B = buy aggressor, A = sell aggressor).
Output: out/bars.csv (one row per bar), out/events.json (wall tests / eaten / bubble status / effort onsets)."""
import sys, csv, json, math, bisect, collections, datetime
RAW, OUT = sys.argv[1], sys.argv[2]
DAYS = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10"]
TICK = 0.25

# ---------- load ----------
B = []  # dicts
for d in DAYS:
    for i, l in enumerate(open(f"{RAW}/bars_{d}.csv")):
        t, o, h, lo, c, v = l.split(","); B.append(dict(day=d, i=i, t=int(t), o=float(o), h=float(h), l=float(lo), c=float(c), v=float(v)))
idx = {b["t"]: k for k, b in enumerate(B)}
fp = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0, 0]))  # bar -> tick -> [buy, sell, none]
for d in DAYS:
    for l in open(f"{RAW}/trades_{d}.csv"):
        t, p, s, sd = l.rstrip().split(","); k = idx.get(int(t) // 60000 * 60000)
        if k is None: continue
        fp[k][int(p)][0 if sd == "B" else 1 if sd == "A" else 2] += int(s)
N = len(B)

def ny_hour(ms):  # December: New York = UTC-5
    return datetime.datetime.fromtimestamp(ms / 1000 - 5 * 3600, datetime.timezone.utc).hour

# ---------- TV delta (close location; dojis by prior close / last sign) ----------
pc, ps = None, 0
for b in B:
    o, c, v, h, l = b["o"], b["c"], b["v"], b["h"], b["l"]
    sgn = 1 if c > o else -1 if c < o else 1 if (pc is not None and c > pc) else -1 if (pc is not None and c < pc) else ps
    rg = h - l
    buy = v * (c - l) / rg if rg > 0 else (v if sgn > 0 else 0.0 if sgn < 0 else v / 2)
    b["tvB"], b["tvS"] = buy, v - buy; b["tvD"] = 2 * buy - v; b["tvDp"] = 100 * b["tvD"] / v if v > 0 else 0.0
    pc = c
    if sgn: ps = sgn

for k, b in enumerate(B):
    r = fp.get(k, {})
    rb = sum(x[0] for x in r.values()); rs = sum(x[1] for x in r.values())
    b["rB"], b["rS"], b["rD"] = rb, rs, rb - rs
    b["rDp"] = 100 * (rb - rs) / (rb + rs) if rb + rs > 0 else 0.0
    # footprint readings at 1 tick: POC position, volume at the high / low row, stacked diagonal imbalances (3x, >= 3 rows)
    if r:
        ks = sorted(r); lo, hi = ks[0], ks[-1]
        tot = {p: sum(r[p]) for p in ks}; poc = max(ks, key=lambda p: tot[p])
        b["pocPos"] = (poc - lo) / (hi - lo) if hi > lo else 0.5
        b["hiB"], b["hiS"], b["loB"], b["loS"] = r[hi][0], r[hi][1], r[lo][0], r[lo][1]
        runB = runS = bestB = bestS = 0
        for p in range(lo, hi + 1):
            bb, ss = r.get(p, (0, 0, 0))[0], r.get(p, (0, 0, 0))[1]
            bI = bb > 0 and bb >= 3 * r.get(p - 1, (0, 0, 0))[1] and p > lo
            sI = ss > 0 and ss >= 3 * r.get(p + 1, (0, 0, 0))[0] and p < hi
            runB = runB + 1 if bI else 0; runS = runS + 1 if sI else 0
            bestB = max(bestB, runB); bestS = max(bestS, runS)
        b["stkB"], b["stkS"] = int(bestB >= 3), int(bestS >= 3)
    else:
        b.update(pocPos=None, hiB=0, hiS=0, loB=0, loS=0, stkB=0, stkS=0)

# ---------- helpers ----------
def ema_series(x, n):
    a, out, e = 2 / (n + 1), [], None
    for v in x: e = v if e is None else e + a * (v - e); out.append(e)
    return out
C = [b["c"] for b in B]; H = [b["h"] for b in B]; L = [b["l"] for b in B]; V = [b["v"] for b in B]
TR = [H[0] - L[0]] + [max(H[i] - L[i], abs(H[i] - C[i - 1]), abs(L[i] - C[i - 1])) for i in range(1, N)]
ATR = []; a = None
for i, t in enumerate(TR):  # ta.atr = RMA(TR,14), seeded with the SMA of the first 14
    if i < 13: ATR.append(None); continue
    a = sum(TR[:14]) / 14 if i == 13 else a + (t - a) / 14; ATR.append(a)
E20, E50 = ema_series(C, 20), ema_series(C, 50)
def ssum(x, i, n): return sum(x[max(0, i - n + 1):i + 1])
def zser(x, n):  # (x - sma)/stdev (population) over n, na until n values
    out = []
    for i in range(len(x)):
        w = [v for v in x[max(0, i - n + 1):i + 1]]
        if i < n - 1 or any(v is None for v in w): out.append(None); continue
        m = sum(w) / n; sd = math.sqrt(sum((v - m) ** 2 for v in w) / n)
        out.append((x[i] - m) / sd if sd > 0 else None)
    return out

# 15m trend (previous completed 15-minute bar, EMA20 vs EMA50 of 15m closes)
q = collections.OrderedDict()
for k, b in enumerate(B): q[b["t"] // 900000] = C[k]
qk = list(q); qe20, qe50 = ema_series(list(q.values()), 20), ema_series(list(q.values()), 50)
qhtf = {qk[j]: (1 if qe20[j] > qe50[j] else -1 if qe20[j] < qe50[j] else 0) for j in range(len(qk))}
qprev = {qk[j]: qhtf[qk[j - 1]] for j in range(1, len(qk))}

# ---------- per-bar P10.4 readings ----------
D = [b["tvD"] for b in B]; TV = V
dist = collections.defaultdict(list)  # slot -> sorted |delta| ; volume per slot ; global volume (rolling 400)
hist = collections.defaultdict(collections.deque)
def rank(key, x):
    s = dist[key]
    return 100.0 * bisect.bisect_right(s, x) / len(s) if len(s) >= 50 else None
def push(key, x):
    bisect.insort(dist[key], x); hist[key].append(x)
    if len(hist[key]) > 400: old = hist[key].popleft(); s = dist[key]; s.pop(bisect.bisect_left(s, old))
lastBar = {0: None, 1: None}; lastBin = {0: 0, 1: 0}
age = 0; stack_prev = None; cvd = 0.0; prevDay = None
eff_raw = [None] * N; res_raw = [None] * N; effF = [None] * N; resF = [None] * N
for k, b in enumerate(B):
    at = ATR[k]
    eff_raw[k] = ssum(D, k, 30) / max(ssum(V, k, 30), 1.0)
    res_raw[k] = (C[k] - C[k - 30]) / at if k >= 30 and at else None
    effF[k] = ssum(D, k, 15) / max(ssum(V, k, 15), 1.0)
    resF[k] = (C[k] - C[k - 15]) / at if k >= 15 and at else None
EZ, RZ, EZF, RZF = zser(eff_raw, 240), zser(res_raw, 240), zser(effF, 240), zser(resF, 240)
def effk(ez, rz):
    if ez is None or rz is None: return 0
    if ez <= -1.5 and rz >= 0: return 1
    if ez >= 1.5 and rz <= 0: return -1
    if abs(ez) < 0.5 and abs(rz) >= 1: return 3
    if (ez > 0) == (rz > 0) and abs(rz) >= 0.5: return 2
    return 0
lb = None  # latest bubble memory
efShown = efCand = efRun = 0
r15 = 0
rows_out = []
for k, b in enumerate(B):
    at = ATR[k] or 0
    newDay = b["day"] != prevDay; prevDay = b["day"]
    if newDay: cvd = 0.0
    cvd += D[k]
    v, d = V[k], D[k]; dp = b["tvDp"]
    side = 0 if d >= 0 else 1
    h = ny_hour(b["t"]); bucket = 1 if 3 <= h < 8 else 2 if 8 <= h < 12 else 3 if 12 <= h < 17 else 0
    slot = bucket * 2 + side
    dR, vR, gR = rank(("d", slot), abs(d)), rank(("v", slot), v), rank("g", v)
    push(("d", slot), abs(d)); push(("v", slot), v); push("g", v)
    raw = 0
    if dR is not None and vR is not None and abs(dp) >= 30 and vR >= 50 and gR is not None and gR >= 40:
        raw = 4 if dR >= 99.5 else 3 if dR >= 98 else 2 if dR >= 95 else 1 if dR >= 90 else 0
    pb = lastBar[side]; clustered = pb is not None and k - pb <= 3 and raw <= lastBin[side]
    binv = 0 if clustered else raw
    if binv > 0: lastBar[side], lastBin[side] = k, binv
    bubPx = (b["h"] + b["l"] + b["c"]) / 3
    # latest bubble status (Standard preset: from bin 1, follow 0.5 ATR, decide within 5 bars, absorbed on close through bubble price)
    status_ev = None
    if binv >= 1:
        lb = dict(k=k, px=bubPx, sd=1 if d >= 0 else -1, n=0, st=0, bin=binv)
    elif lb and lb["st"] == 0:
        lb["n"] += 1; sd = lb["sd"]
        thr = C[k] < lb["px"] if sd > 0 else C[k] > lb["px"]
        fol = (H[k] - lb["px"] >= 0.5 * at) if sd > 0 else (lb["px"] - L[k] >= 0.5 * at)
        lb["st"] = -1 if thr else 1 if fol else 2 if lb["n"] >= 5 else 0
        if lb["st"] != 0: status_ev = dict(lb)
    # momentum
    np6 = 100 * ssum(D, k, 6) / max(ssum(V, k, 6), 1.0); np12 = 100 * ssum(D, k, 12) / max(ssum(V, k, 12), 1.0)
    sl = E20[k] - E20[k - 1] if k else 0
    stack = 1 if E20[k] > E50[k] and sl > 0 else -1 if E20[k] < E50[k] and sl < 0 else 0
    age = age + 1 if stack == stack_prev else 0; stack_prev = stack
    mstr = (C[k] - E20[k]) / at if at else 0
    htf = qprev.get(b["t"] // 900000, 0)
    press = stack != 0 and (np6 > 0) == (stack > 0) and abs(np6) >= 20
    hwith = stack != 0 and htf == stack
    stB = "No trend" if stack == 0 else "Strong" if press and hwith else "Building" if press or hwith else "Weak"
    state = f"Tired · {age} bars" if stack != 0 and age > 40 else "Stretched (young trend)" if stack != 0 and abs(mstr) > 2 else stB
    # trend 15 bars (0.3 ATR, holds in between)
    mv15 = C[k] - C[k - 15] if k >= 15 else 0
    r15 = 1 if at and mv15 >= 0.3 * at else -1 if at and mv15 <= -0.3 * at else r15
    # aggression (8 bars incl. this closed bar, side owns >= 60%)
    w8 = D[max(0, k - 7):k + 1]; ap, an = sum(x > 0 for x in w8), sum(x < 0 for x in w8)
    agg = 1 if ap * 100 / 8 >= 60 else -1 if an * 100 / 8 >= 60 else 0
    # effort -> result (30 min) with the panel's 2-bar confirmation
    ek = effk(EZ[k], RZ[k])
    if EZ[k] is not None:
        efRun = efRun + 1 if ek == efCand else 1; efCand = ek
        if efRun >= 2 or efShown == ek: efShown = ek
    # conviction (votes shown on the panel minus peers: aggression and effort), slow 30 / fast 15, previous-bar aggression windows
    def votes(n, ez, rz):
        pos = sum(1 for x in D[max(0, k - n):k] if x > 0); neg = sum(1 for x in D[max(0, k - n):k] if x < 0)
        aS = 1 if pos > neg else -1 if neg > pos else 0; aF = max(pos, neg) / n
        va = 0 if aF < 0.58 else aS
        kk = effk(ez, rz); ve = None if ez is None else (1 if kk == 1 else -1 if kk == -1 else (1 if (rz or 0) > 0 else -1) if kk == 2 else 0)
        return va, ve
    snDir = stack if stack != 0 else (1 if np12 >= 10 else -1 if np12 <= -10 else 0)
    def conv(va, ve):
        vs = [x for x in (va, ve) if x is not None]; nB = sum(x == 1 for x in vs); nS = sum(x == -1 for x in vs)
        if not vs: return "n/a", 0
        if snDir == 0: return f"balance B{nB}/S{nS}", (1 if nB > nS else -1 if nS > nB else 0)
        w = nB if snDir > 0 else nS; ag = nS if snDir > 0 else nB
        if ag * 2 > len(vs): return "diverging", -snDir
        cf = w / len(vs); return ("strong" if cf >= 0.99 else "moderate" if cf >= 0.5 else "weak"), (snDir if cf >= 0.5 else 0)
    cS, cSs = conv(*votes(30, EZ[k], RZ[k])); cF, cFs = conv(*votes(15, EZF[k], RZF[k]))
    rows_out.append(dict(k=k, day=b["day"], t=b["t"], o=b["o"], h=b["h"], l=b["l"], c=b["c"], v=v, atr=at,
        tvBuy=round(b["tvB"], 1), tvSell=round(b["tvS"], 1), tvDelta=round(d, 1), tvDp=round(dp, 2),
        realBuy=b["rB"], realSell=b["rS"], realDelta=b["rD"], realDp=round(b["rDp"], 2),
        pocPos=None if b["pocPos"] is None else round(b["pocPos"], 3), hiB=b["hiB"], hiS=b["hiS"], loB=b["loB"], loS=b["loS"], stkB=b["stkB"], stkS=b["stkS"],
        bubRaw=raw, bubBin=binv, bubSide=(1 if d >= 0 else -1) if binv else 0, bubPx=round(bubPx, 2), dRank=dR,
        p6=round(np6, 1), p12=round(np12, 1), cvd=round(cvd, 1), trend15=r15, mv15atr=round(mv15 / at, 2) if at else None,
        state=state, stretch=round(mstr, 2), stack=stack, age=age, htf=htf, agg8=agg, aggB=ap, aggS=an,
        effRaw=ek, effShown=efShown, convSlow=cS, convSlowSide=cSs, convFast=cF, convFastSide=cFs,
        lbStatus=status_ev["st"] if status_ev else None, lbBubbleK=status_ev["k"] if status_ev else None,
        lbSide=status_ev["sd"] if status_ev else None, lbPx=round(status_ev["px"], 2) if status_ev else None))

# ---------- the same bubble rule on the REAL (aggressor) delta, for Step 3 ----------
def bubbles(DS, DP):
    dist.clear(); hist.clear(); lastB = {0: None, 1: None}; lastN = {0: 0, 1: 0}; out = []
    for k, b in enumerate(B):
        d, v, dp = DS[k], V[k], DP[k]; side = 0 if d >= 0 else 1
        h = ny_hour(b["t"]); bucket = 1 if 3 <= h < 8 else 2 if 8 <= h < 12 else 3 if 12 <= h < 17 else 0
        slot = bucket * 2 + side
        dR, vR, gR = rank(("d", slot), abs(d)), rank(("v", slot), v), rank("g", v)
        push(("d", slot), abs(d)); push(("v", slot), v); push("g", v)
        raw = 0
        if dR is not None and vR is not None and abs(dp) >= 30 and vR >= 50 and gR is not None and gR >= 40:
            raw = 4 if dR >= 99.5 else 3 if dR >= 98 else 2 if dR >= 95 else 1 if dR >= 90 else 0
        pb = lastB[side]; binv = 0 if (pb is not None and k - pb <= 3 and raw <= lastN[side]) else raw
        if binv > 0: lastB[side], lastN[side] = k, binv
        out.append(binv * (1 if d >= 0 else -1))
    return out
tvchk = bubbles([b["tvD"] for b in B], [b["tvDp"] for b in B])
realb = bubbles([b["rD"] for b in B], [b["rDp"] for b in B])
assert all((r["bubBin"] * (r["bubSide"] or 1)) == x for r, x in zip(rows_out, tvchk))
for r, x in zip(rows_out, realb): r["realBubble"] = x

# ---------- Walls v1.0 (per session, footprint rows of 8 ticks from real aggressor trades) ----------
RS = 8
def pnr(vals, p):  # percentile_nearest_rank
    s = sorted(vals); r = max(1, math.ceil(p / 100 * len(s))); return s[r - 1]
wall_events = []; wall_state = [dict(nAct=0, nHeld=0) for _ in range(N)]
for d in DAYS:
    ks = [k for k in range(N) if B[k]["day"] == d]
    rv, rd, rbest, rbar = {}, {}, {}, {}; walls = []
    for k in ks:
        r = fp.get(k, {})
        add = collections.defaultdict(lambda: [0.0, 0.0])
        for p, (bb, ss, nn) in r.items(): row = p // RS; add[row][0] += bb + ss + nn; add[row][1] += bb - ss
        for row in sorted(add):
            vol, dd = add[row]
            rv[row] = rv.get(row, 0) + vol; rd[row] = rd.get(row, 0) + dd
            if vol > rbest.get(row, 0): rbest[row] = vol; rbar[row] = k
        c, h, l = C[k], H[k], L[k]
        for w in walls:
            if w["st"] == -1: continue
            a = k - w["born"]
            if a >= 10 and ((w["app"] > 0 and c < w["lo"] - 2) or (w["app"] < 0 and c > w["hi"] + 2)):
                w["st"] = -1; w["eatenAt"] = k
                wall_events.append(dict(kind="eaten", k=k, day=d, wid=w["id"], lo=w["lo"], hi=w["hi"], dir=-w["app"], tests=w["tests"], side=w["side"]))
            else:
                inside = l <= w["hi"] and h >= w["lo"]
                if not inside:
                    w["app"] = 1 if c > w["hi"] else -1; w["away"] += 1
                else:
                    if w["away"] >= 3:
                        w["tests"] += 1; w["st"] = 1
                        wall_events.append(dict(kind="test", k=k, day=d, wid=w["id"], lo=w["lo"], hi=w["hi"], app=w["app"], testno=w["tests"], side=w["side"], born=w["born"], created=w["created"]))
                    w["away"] = 0
        keys = list(rv)
        if len(keys) >= 5:
            thr = pnr(list(rv.values()), 87.0)
            pk = [x for x in keys if rv[x] >= thr and rv[x] >= rv.get(x - 1, 0) and rv[x] >= rv.get(x + 1, 0)]
            order = sorted(range(len(pk)), key=lambda j: -rv[pk[j]])  # stable for ties (map key order)
            kept = []
            for j in order:
                x = pk[j]
                if all(abs(q - x) > 3 for q in kept):
                    kept.append(x)
                    dd = sum(rd.get(m, 0) for m in (x - 1, x, x + 1)); lo, hi = (x - 1) * RS * TICK, (x + 2) * RS * TICK
                    done = False
                    for w in walls:
                        if lo <= w["hi"] and hi >= w["lo"]:
                            done = True
                            if w["st"] != -1: w["lo"], w["hi"], w["side"] = lo, hi, 1 if dd >= 0 else -1
                            break
                    if not done:
                        walls.append(dict(id=f"{d}#{len(walls)}", lo=lo, hi=hi, born=rbar.get(x, k), created=k, side=1 if dd >= 0 else -1, tests=0, st=0, away=0, app=0, eatenAt=None))
        wall_state[k] = dict(nAct=sum(w["st"] != -1 for w in walls), nHeld=sum(w["st"] == 1 for w in walls))
    for w in walls: wall_events.append(dict(kind="wall", day=d, wid=w["id"], created=w["created"], born=w["born"], end=w["eatenAt"] if w["eatenAt"] is not None else ks[-1], lo=w["lo"], hi=w["hi"], eaten=w["eatenAt"] is not None))
for k, r in enumerate(rows_out): r.update(wall_state[k])

with open(f"{OUT}/bars.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows_out[0])); w.writeheader(); w.writerows(rows_out)
json.dump(wall_events, open(f"{OUT}/walls_events.json", "w"))
print("bars", N, "bubbles", sum(r["bubBin"] > 0 for r in rows_out), "status", collections.Counter(r["lbStatus"] for r in rows_out if r["lbStatus"] is not None),
      "walls", sum(e["kind"] == "wall" for e in wall_events), "tests", sum(e["kind"] == "test" for e in wall_events), "eaten", sum(e["kind"] == "eaten" for e in wall_events),
      "effort onsets", sum(1 for i in range(1, N) if abs(rows_out[i]["effShown"]) == 1 and rows_out[i]["effShown"] != rows_out[i-1]["effShown"]))
