import sys, json, bisect
from collections import defaultdict, Counter
dep, trd, out = sys.argv[1:4]
tr = defaultdict(list)  # ticks -> [(ms,size)]
for ln in open(trd):
    t, p, s, _ = ln.split(","); tr[int(p)].append((int(t), int(s)))
def vol(p, a, b):
    L = tr.get(p, []); i = bisect.bisect_left(L, (a, -1)); v = 0
    while i < len(L) and L[i][0] <= b: v += L[i][1]; i += 1
    return v
hist = {}  # minute -> Counter(size)
def thr_for(minute):
    if not all(m in hist for m in range(minute - 30, minute)): return None
    c = Counter()
    for m in range(minute - 30, minute): c.update(hist[m])
    n = sum(c.values()); k = 0.99 * n; acc = 0
    for s in sorted(c):
        acc += c[s]
        if acc >= k: return s
runs = {}; walls = []; thr_cache = {}; thrs = []; prev_t = None
def close(key, r, t, now, inview, mid):
    if t - r["birth"] >= 30:
        w = dict(side=key[0], price=key[1], birth=r["birth"], end=t, dur=t - r["birth"], thr=r["thr"], size=r["peak"],
                 dist=r["dist"], endkind="in_view" if inview else "left_band")
        if inview:
            gone = max(r["last10"]) - now
            v = vol(key[1], (t - 10) * 1000, t * 1000 + 999)
            f = v / gone if gone > 0 else None
            w.update(gone=gone, vol10=v, cls=("eaten" if f is not None and f >= .5 else "pulled" if f is not None and f < .2 else "mixed" if f is not None else "none"))
        walls.append(w)
for ln in open(dep):
    s, bb, ba, B, A = ln.rstrip("\n").split("|"); t = int(s); bb = int(bb); ba = int(ba); mid = (bb + ba) / 2
    lv = {}
    for side, txt in (("B", B), ("A", A)):
        for x in filter(None, txt.split(",")):
            p, z = x.split(":"); lv[(side, int(p))] = int(z)
    m = t // 60
    hist.setdefault(m, Counter()).update(lv.values())
    if m not in thr_cache: thr_cache[m] = thr_for(m); thrs.append(thr_cache[m])
    th = thr_cache[m]
    for key, r in list(runs.items()):
        now = lv.get(key)
        if now is None and abs(key[1] - mid) > 80:  # left the ±20 pt band: not seen the whole time
            close(key, r, t, 0, False, mid); del runs[key]; continue
        now = now or 0
        if now < r["thr"]:
            close(key, r, t, now, True, mid); del runs[key]; continue
        r["peak"] = max(r["peak"], now); r["last10"] = (r["last10"] + [now])[-10:]
    if th is None: continue
    for key, z in lv.items():
        if z >= th and key not in runs:
            runs[key] = dict(birth=t, thr=th, peak=z, last10=[z], dist=abs(key[1] - mid) / 4)
thrv = sorted(x for x in thrs if x is not None)
json.dump(dict(walls=walls, thr=[thrv[0], thrv[len(thrv)//2], thrv[-1]]), open(out, "w"))
iv = [w for w in walls if w["endkind"] == "in_view"]
d = sorted(w["dist"] for w in walls)
print("threshold min/median/max contracts:", thrv[0], thrv[len(thrv)//2], thrv[-1])
print("walls:", len(walls), "by side", Counter(w["side"] for w in walls), "ended in view", len(iv), "left band", len(walls) - len(iv))
print("median distance pts:", d[len(d)//2], "IQR", d[len(d)//4], d[3*len(d)//4], "share within 2.5 pts:", round(sum(x <= 2.5 for x in d)/len(d), 3))
print("classes:", Counter(w["cls"] for w in iv))
du = sorted(w["dur"] for w in walls); print("life median s:", du[len(du)//2], "size median:", sorted(w["size"] for w in walls)[len(walls)//2])
