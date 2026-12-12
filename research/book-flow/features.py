"""Per-second book + trades -> samples every 10 s with 4 feature groups and targets at several horizons."""
import sys, json, numpy as np
PILOT, RAW, OUT = sys.argv[1:4]
DAYS = ["2026-12-01","2026-12-02","2026-12-03","2026-12-04","2026-12-07","2026-12-08","2026-12-09","2026-12-10","2026-12-11"]
G = 20; HS = [1, 5, 30, 60, 300]; STEP = 10
GROUPS = {"candle": [], "trade_flow": [], "book_grid": [], "book_flow": []}
allrows = {}
for day in DAYS:
    S, BB, BA, GB, GA = [], [], [], [], []
    for ln in open(f"{PILOT}/depth_{day}.txt"):
        s, bb, ba, b, a = ln.rstrip("\n").split("|"); bb, ba = int(bb), int(ba)
        gb = np.zeros(G); ga = np.zeros(G)
        if b:
            for kv in b.split(","):
                k, v = kv.split(":"); d = bb - int(k)
                if d < G: gb[d] = int(v)
                else: break
        if a:
            for kv in a.split(","):
                k, v = kv.split(":"); d = int(k) - ba
                if d < G: ga[d] = int(v)
                else: break
        S.append(int(s)); BB.append(bb); BA.append(ba); GB.append(gb); GA.append(ga)
    S = np.array(S); s0 = S[0]; n = S[-1] - s0 + 1
    # forward-fill onto a full 1-s clock
    idx = np.searchsorted(S, np.arange(s0, s0 + n), "right") - 1
    BB = np.array(BB)[idx]; BA = np.array(BA)[idx]; GB = np.array(GB)[idx]; GA = np.array(GA)[idx]; MID = (BB + BA) / 2
    T = np.loadtxt(f"{RAW}/trades_{day}.csv", delimiter=",", dtype=object)
    ts = T[:, 0].astype(np.int64) // 1000 - s0; ok = (ts >= 0) & (ts < n); ts = ts[ok]
    sz = T[ok, 2].astype(float); sd = np.where(T[ok, 3] == "B", 1.0, np.where(T[ok, 3] == "A", -1.0, 0.0))
    SV = np.bincount(ts, sz * sd, n); V = np.bincount(ts, sz, n); NT = np.bincount(ts, minlength=n).astype(float)
    cs = lambda x: np.concatenate([[0], np.cumsum(x)])
    cSV, cV, cNT = cs(SV), cs(V), cs(NT)
    win = lambda c, t, w: c[t + 1] - c[np.maximum(t + 1 - w, 0)]
    fwd = lambda c, t, h: c[np.minimum(t + 1 + h, n)] - c[t + 1]
    # Cont OFI at best, per second
    qb, qa = GB[:, 0], GA[:, 0]
    e = np.zeros(n)
    e[1:] = (BB[1:] >= BB[:-1]) * qb[1:] - (BB[1:] <= BB[:-1]) * qb[:-1] - (BA[1:] <= BA[:-1]) * qa[1:] + (BA[1:] >= BA[:-1]) * qa[:-1]
    cE = cs(e); D5 = GB[:, :5].sum(1) - GA[:, :5].sum(1); D20 = GB.sum(1) - GA.sum(1)
    # 1-minute candles from mid (TV-like) : minute index
    mi = (np.arange(n) + s0) // 60
    t_all = np.arange(600, n - 301, STEP)
    rows = []
    for t in t_all:
        m = mi[t]; st = np.searchsorted(mi, m); prev = np.searchsorted(mi, m - 1)
        def cl(a, b):  # close location delta of mid path in seconds [a,b]
            seg = MID[a:b + 1]; h, l = seg.max(), seg.min(); return 0.0 if h == l else (2 * (seg[-1] - l) / (h - l) - 1)
        vprev = cV[st] - cV[prev]; vcur = cV[t + 1] - cV[st]
        c5 = sum(cl(np.searchsorted(mi, m - k), np.searchsorted(mi, m - k + 1) - 1) * (cV[np.searchsorted(mi, m - k + 1)] - cV[np.searchsorted(mi, m - k)]) for k in range(1, 6))
        r = dict(day=day, t=int(t + s0),
          candle_cl_prev=cl(prev, st - 1), candle_cl_cur=cl(st, t), candle_delta_prev=cl(prev, st - 1) * vprev, candle_delta_cur=cl(st, t) * vcur,
          candle_p5=c5 / max(cV[st] - cV[np.searchsorted(mi, m - 5)], 1), candle_body_prev=MID[st - 1] - MID[prev], candle_body_cur=MID[t] - MID[st],
          tf_1=win(cSV, t, 1), tf_5=win(cSV, t, 5), tf_30=win(cSV, t, 30), tf_60=win(cSV, t, 60), tf_share30=win(cSV, t, 30) / max(win(cV, t, 30), 1),
          tf_n5=win(cNT, t, 5), tf_v30=win(cV, t, 30),
          ofi_1=win(cE, t, 1), ofi_5=win(cE, t, 5), ofi_30=win(cE, t, 30), d5_chg5=D5[t] - D5[t - 5], d5_chg30=D5[t] - D5[t - 30], d20_chg30=D20[t] - D20[t - 30],
          spread=BA[t] - BB[t], mid_chg5=MID[t] - MID[t - 5], mid_chg30=MID[t] - MID[t - 30])
        for k in range(G): r[f"g_b{k}"] = GB[t, k]; r[f"g_a{k}"] = GA[t, k]
        for k in (1, 2, 5, 10, 20):
            b, a = GB[t, :k].sum(), GA[t, :k].sum(); r[f"imb_{k}"] = (b - a) / max(b + a, 1)
        r["grid_maxpos_b"] = int(np.argmax(GB[t])); r["grid_maxpos_a"] = int(np.argmax(GA[t]))
        for h in HS:
            r[f"y_side_{h}"] = float(np.sign(fwd(cSV, t, h))); r[f"y_mid_{h}"] = float(np.sign(MID[min(t + h, n - 1)] - MID[t]))
        rows.append(r)
    allrows[day] = rows; print(day, len(rows), file=sys.stderr)
k0 = allrows[DAYS[0]][0]
GROUPS["candle"] = [k for k in k0 if k.startswith("candle_")]
GROUPS["trade_flow"] = [k for k in k0 if k.startswith("tf_")]
GROUPS["book_grid"] = [k for k in k0 if k.startswith(("g_", "imb_", "grid_"))] + ["spread"]
GROUPS["book_flow"] = [k for k in k0 if k.startswith(("ofi_", "d5_", "d20_"))]
GROUPS["price_path"] = ["mid_chg5", "mid_chg30"]
json.dump(dict(rows=[r for d in DAYS for r in allrows[d]], groups=GROUPS, hs=HS), open(f"{OUT}/bf_features.json", "w"), default=float)
print({g: len(v) for g, v in GROUPS.items()})
