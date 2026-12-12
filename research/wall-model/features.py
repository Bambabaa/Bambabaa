"""Wall events -> features at decision time t0 = birth + 30 s (when a level first qualifies as a wall).
Only data at or before t0 is used. Labels come from how the wall ended (after t0)."""
import sys, json, bisect, numpy as np
PILOT, RAW, OUT = sys.argv[1:4]
DAYS = ["2026-12-01","2026-12-02","2026-12-03","2026-12-04","2026-12-07","2026-12-08","2026-12-09","2026-12-10","2026-12-11"]
# feature -> TV-computable?  (book = needs order-book depth)
TV = dict(side_ask=1, dist_ticks=1, round20=1, round4=1, vol30=1, vol300=1, ntr30=1, delta30_toward=1, delta300_toward=1,
          speed30_toward=1, speed120_toward=1, range300=1, rth=1, absdelta30_share=1, approach_any=1)
def parse_levels(s):
    d = {}
    if s:
        for kv in s.split(","):
            k, v = kv.split(":"); d[int(k)] = int(v)
    return d
rows = []
for day in DAYS:
    W = json.load(open(f"{PILOT}/walls_{day}.json"))["walls"]
    S, BB, BA, BL, AL = [], [], [], [], []
    for ln in open(f"{PILOT}/depth_{day}.txt"):
        s, bb, ba, b, a = ln.rstrip("\n").split("|")
        S.append(int(s)); BB.append(int(bb)); BA.append(int(ba)); BL.append(b); AL.append(a)
    S = np.array(S); BB = np.array(BB); BA = np.array(BA); MID = (BB + BA) / 2
    T = np.loadtxt(f"{RAW}/trades_{day}.csv", delimiter=",", dtype=object)
    ts = T[:, 0].astype(np.int64) // 1000; sz = T[:, 2].astype(float); sd = np.where(T[:, 3] == "B", 1.0, np.where(T[:, 3] == "A", -1.0, 0.0))
    csz = np.concatenate([[0], np.cumsum(sz)]); cdl = np.concatenate([[0], np.cumsum(sz * sd)]); cab = np.concatenate([[0], np.cumsum(np.abs(sd) * sz)])
    def tr(a, b):  # trades in seconds (a, b]
        i, j = np.searchsorted(ts, a, "right"), np.searchsorted(ts, b, "right")
        return csz[j] - csz[i], cdl[j] - cdl[i], j - i, cab[j] - cab[i]
    cache = {}
    def lv(i):
        if i not in cache: cache[i] = (parse_levels(BL[i]), parse_levels(AL[i]))
        return cache[i]
    hist = {}  # price -> list of (end, cls) of earlier walls on that price
    for w in sorted(W, key=lambda x: x["birth"]):
        t0 = w["birth"] + 30
        if w["end"] <= t0: continue
        i0 = np.searchsorted(S, t0, "right") - 1; ib = np.searchsorted(S, w["birth"], "left")
        if i0 < 300 or i0 <= ib: continue
        ask = w["side"] == "A"; p = w["price"]; sg = 1 if ask else -1  # +1 = moving toward an ask wall is up
        b0, a0 = lv(i0); own, opp = (a0, b0) if ask else (b0, a0)
        wsz = own.get(p, 0)
        if wsz == 0: continue
        path = [ (lv(k)[1] if ask else lv(k)[0]).get(p, 0) for k in range(ib, i0 + 1) ]
        mid = MID[i0]; dist = (p - mid) * sg
        sizes = sorted(own.values(), reverse=True)
        near = sum(v for k, v in own.items() if abs(k - p) <= 2 and k != p)
        between = sum(v for k, v in own.items() if (k - mid) * sg > 0 and (k - p) * sg < 0)
        tot_own, tot_opp = sum(own.values()), sum(opp.values())
        top3 = lambda d, best, s: sum(d.get(best + s * k, 0) for k in range(3))
        l3b, l3a = top3(b0, BB[i0], -1), top3(a0, BA[i0], 1)
        v30, d30, n30, ab30 = tr(t0 - 30, t0); v300, d300, n300, _ = tr(t0 - 300, t0)
        m30, m120 = MID[max(i0 - 30, 0)], MID[max(i0 - 120, 0)]
        rng = MID[max(i0 - 300, 0):i0 + 1]
        prev = hist.get(p, []); recent = [c for e, c in prev if t0 - e <= 1800]
        others = sum(1 for k, v in own.items() if v >= w["thr"] and k != p)
        hr = ((t0 // 60) % 1440) / 60  # UTC hour
        lab = w.get("cls", "away") if w["endkind"] == "in_view" else "away"
        rows.append(dict(day=day, t0=int(t0), label=lab, life_after=w["end"] - t0,
            side_ask=int(ask), dist_ticks=dist, round20=int(p % 20 == 0), round4=int(p % 4 == 0),
            size=wsz, size_x_thr=wsz / w["thr"], size_rank_side=sizes.index(wsz) + 1 if wsz in sizes else 99,
            grow30=wsz / max(path[0], 1), size_cv=float(np.std(path) / max(np.mean(path), 1e-9)), changes30=int(np.sum(np.diff(path) != 0)),
            near_pm2=near, between_size=between, own_band=tot_own, opp_band=tot_opp, band_imb=(tot_own - tot_opp) / max(tot_own + tot_opp, 1),
            l3_imb_toward=sg * (l3b - l3a) / max(l3b + l3a, 1), spread=int(BA[i0] - BB[i0]),
            vol30=v30, vol300=v300, ntr30=n30, delta30_toward=sg * d30, delta300_toward=sg * d300, absdelta30_share=abs(d30) / max(ab30, 1),
            speed30_toward=sg * (mid - m30) / 30, speed120_toward=sg * (mid - m120) / 120, range300=float(rng.max() - rng.min()),
            approach_any=int(sg * (mid - m30) > 0), other_walls_side=others, prior_walls_price30m=len(recent),
            prior_pulled_share=(sum(c == "pulled" for c in recent) / len(recent)) if recent else -1, rth=int(14.5 <= hr < 21)))
        hist.setdefault(p, []).append((w["end"], lab))
    print(day, len(rows), file=sys.stderr)
feat = [k for k in rows[0] if k not in ("day", "t0", "label", "life_after")]
json.dump(dict(rows=rows, feat=feat, tv=[f for f in feat if TV.get(f)]), open(f"{OUT}/features.json", "w"), default=float)
print(len(rows), len(feat), "features;", sum(1 for f in feat if TV.get(f)), "TV-computable")
