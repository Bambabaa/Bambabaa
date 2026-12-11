"""Steps 3-4: how closely TV readings track the real book, and whether any TV signal (alone, with book
confirmation, against it) beats random bars / levels. Day-block bootstrap (1,000), halves, one BH family."""
import sys, csv, json, random, collections, math
RAW, PIL, OUT = sys.argv[1:4]
ALL = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10"]
P10 = ALL[1:]                    # Dec 1 = warm-up for the P10.4 readings
H1 = set(ALL[:4])
rng = random.Random(7); brng = random.Random(11)
bars = list(csv.DictReader(open(f"{OUT}/bars.csv")))
for b in bars:
    for c in ("o", "h", "l", "c", "v", "atr", "tvDp", "realDp", "tvDelta", "realDelta"): b[c] = float(b[c] or 0)
lab = {int(r["eid"]): r for r in csv.DictReader(open(f"{OUT}/book_labels.csv"))}
LAB = list(lab.values())
WE = json.load(open(f"{OUT}/walls_events.json"))
dayk = collections.defaultdict(list)
for k, b in enumerate(bars): dayk[b["day"]].append(k)
C = [b["c"] for b in bars]; Hh = [b["h"] for b in bars]; Ll = [b["l"] for b in bars]
app = {d: json.load(open(f"{RAW}/ev_{d}.json"))["events"] for d in ALL}
pw = {d: json.load(open(f"{PIL}/walls_{d}.json"))["walls"] for d in ALL}

def last(k): return dayk[bars[k]["day"]][-1]
def move(k, s):  # 15-bar move in direction s, inside the same session
    return None if k + 15 > last(k) else (C[k + 15] - C[k]) * s
def held(k, lo, hi, up):  # first close 2 pts beyond on the approach side (1) or 2 pts through the far side (0), else None
    for j in range(k + 1, min(k + 15, last(k)) + 1):
        if up:
            if C[j] >= hi + 2: return 1
            if C[j] <= lo - 2: return 0
        else:
            if C[j] <= lo - 2: return 1
            if C[j] >= hi + 2: return 0
    return None
def rand_bars(k, n=10):
    ks = [x for x in dayk[bars[k]["day"]] if x + 15 <= last(x)]; return [rng.choice(ks) for _ in range(n)]

# ---------- bootstrap ----------
def mean_by_day(rows, key, days):
    a = {d: [0, 0.0] for d in days}
    for r in rows:
        if r["day"] in a and r.get(key) is not None: a[r["day"]][0] += 1; a[r["day"]][1] += r[key]
    return a
def st(a, ds):
    n = sum(a[d][0] for d in ds); return sum(a[d][1] for d in ds) / n if n else None
def compare(A, Bset, key, days):
    pa, pb = mean_by_day(A, key, days), mean_by_day(Bset, key, days)
    x, y = st(pa, days), st(pb, days)
    if x is None or y is None: return None
    bs = []
    for _ in range(1000):
        ds = [brng.choice(days) for _ in days]; u, v = st(pa, ds), st(pb, ds)
        if u is not None and v is not None: bs.append(u - v)
    bs.sort()
    p = min(1, 2 * min(sum(b <= 0 for b in bs) + 1, sum(b >= 0 for b in bs) + 1) / (len(bs) + 1))
    hs = [None if st(pa, [d for d in days if (d in H1) == h]) is None or st(pb, [d for d in days if (d in H1) == h]) is None
          else st(pa, [d for d in days if (d in H1) == h]) - st(pb, [d for d in days if (d in H1) == h]) for h in (True, False)]
    return dict(a=x, b=y, diff=x - y, lo=bs[int(.025 * len(bs))], hi=bs[int(.975 * len(bs)) - 1], p=p, h1=hs[0], h2=hs[1],
                n=sum(1 for r in A if r.get(key) is not None and r["day"] in days),
                nd=sum(1 for d in days if pa[d][0]))
def rate(rows, key, days):  # a rate with its day-bootstrap range (no test)
    a = mean_by_day(rows, key, days); x = st(a, days); bs = []
    for _ in range(1000):
        ds = [brng.choice(days) for _ in days]; u = st(a, ds)
        if u is not None: bs.append(u)
    bs.sort(); return x, bs[int(.025 * len(bs))], bs[int(.975 * len(bs)) - 1], sum(a[d][0] for d in days), sum(1 for d in days if a[d][0])

S3, S4 = [], []
def r3(name, what, rows, key, days, base=None, base_rows=None):
    x, lo, hi, n, nd = rate(rows, key, days)
    row = dict(step=3, item=name, measure=what, value=x, lo=lo, hi=hi, n=n, days=nd)
    if base_rows is not None:
        c = compare(rows, base_rows, key, days); row.update(base=c["b"], diff=c["diff"], diff_lo=c["lo"], diff_hi=c["hi"], p=c["p"], h1=c["h1"], h2=c["h2"])
    S3.append(row)
def r4(signal, group, A, Bset, key, days, vs="random"):
    c = compare(A, Bset, key, days)
    nb = sum(1 for r in Bset if r.get(key) is not None and r["day"] in days)
    if c and c["n"] >= 10 and nb >= 10: S4.append(dict(step=4, signal=signal, group=group, vs=vs, metric=key, n=c["n"], days=c["nd"], a=c["a"], b=c["b"], diff=c["diff"], lo=c["lo"], hi=c["hi"], h1=c["h1"], h2=c["h2"], p=c["p"]))

# ================= STEP 3 =================
B10 = [b for b in bars if b["day"] in P10]
for b in B10:
    b["agree"] = None if b["realDelta"] == 0 else float((b["tvDelta"] >= 0) == (b["realDelta"] > 0))
    b["agree30"] = b["agree"] if abs(b["realDp"]) >= 30 else None
r3("Bar delta (all bars)", "TV close-location delta has the same sign as the real aggressor delta", B10, "agree", P10)
r3("Bar delta (real |Δ%| >= 30)", "same sign, bars where real flow was one-sided", B10, "agree30", P10)
xs = [(b["tvDp"], b["realDp"]) for b in B10]; mx = sum(a for a, _ in xs) / len(xs); my = sum(b for _, b in xs) / len(xs)
corr = sum((a - mx) * (b - my) for a, b in xs) / math.sqrt(sum((a - mx) ** 2 for a, _ in xs) * sum((b - my) ** 2 for _, b in xs))
S3.append(dict(step=3, item="Bar delta %", measure="correlation TV Δ% vs real Δ% (pooled)", value=corr, n=len(xs), days=len(P10)))
for b in B10:
    tvb, rb = int(b["bubBin"]) * (int(b["bubSide"]) or 1), int(b["realBubble"])
    b["hitP"] = None if tvb == 0 else float(rb != 0 and (rb > 0) == (tvb > 0))       # precision
    b["hitR"] = None if rb == 0 else float(tvb != 0 and (tvb > 0) == (rb > 0))        # recall
    b["sideOK"] = None if tvb == 0 else float(b["realDelta"] != 0 and (b["realDelta"] > 0) == (tvb > 0))
r3("Bubbles", "hit rate: TV bubble is also a bubble on real delta, same side (precision)", B10, "hitP", P10)
r3("Bubbles", "real-delta bubbles that TV also shows (recall; 1 - miss rate)", B10, "hitR", P10)
r3("Bubbles", "TV bubble side = real bar delta side", B10, "sideOK", P10)
# absorbed x / followed v vs book absorption at the bubble price (+-1 tick, bubble bar - 60 s to decision + 60 s)
ST = [r for r in LAB if r["kind"] == "status" and r["day"] in P10]
for r in ST:
    r["bookAbs"] = float(int(r["n_absorb"]) + int(r["n_synth"]) > 0)
    peak = float(r["rest_peak"] or 0); r["refill"] = float(float(r["traded"]) >= 2 * max(peak, 1))
    r["native"] = float(int(r["n_native"]) > 0)
ab = [r for r in ST if r["st"] == "-1"]; fo = [r for r in ST if r["st"] == "1"]
r3("Latest bubble: absorbed ✗", "book absorption / synthetic iceberg at the bubble price (vs 'followed ✓' bubbles)", ab, "bookAbs", P10, base_rows=fo)
r3("Latest bubble: absorbed ✗", "refill at the price: traded >= 2x peak resting size (vs followed)", ab, "refill", P10, base_rows=fo)
r3("Latest bubble: absorbed ✗", "native iceberg at the price (vs followed)", ab, "native", P10, base_rows=fo)
for r in ST: r["tvAbs"] = float(r["st"] == "-1")
r3("Latest bubble: absorbed ✗", "recall: bubbles with book absorption that TV calls absorbed", [r for r in ST if r["bookAbs"] == 1], "tvAbs", P10)
# wall tests: a real full-depth wall resting in the zone vs the same zone shifted 6-18 pts (same time)
TS = [r for r in LAB if r["kind"] == "test"]
def fdw(day, lo_t, hi_t, s):
    return any(lo_t <= w["price"] < hi_t and w["birth"] <= s <= w["end"] for w in pw[day])
TSB = []
for r in TS:
    k = int(r["k"]); s = int(bars[k]["t"]) // 1000; lo_t, hi_t = round(float(r["lo"]) / .25), round(float(r["hi"]) / .25)
    r["fdw"] = float(fdw(r["day"], lo_t, hi_t, s))
    for _ in range(10):
        sh = rng.choice([-1, 1]) * round(rng.uniform(6, 18) / .25)
        TSB.append(dict(day=r["day"], fdw=float(fdw(r["day"], lo_t + sh, hi_t + sh, s))))
r3("Walls v1.0: tests", "a real full-depth wall rests in the zone at the test (vs same zone shifted 6–18 pts)", TS, "fdw", ALL, base_rows=TSB)
EA = [r for r in LAB if r["kind"] == "eaten"]
for r in EA: r["bEat"] = None if r["book_cls"] == "none" else float(r["book_cls"] == "eaten")
r3("Walls v1.0: eaten", "book also calls it eaten (traded >= 50% of the size that left)", EA, "bEat", ALL)
BU = [r for r in LAB if r["kind"] == "bubble" and r["day"] in P10]
for r in BU: r["bEat"] = None if r["book_cls"] == "none" else float(r["book_cls"] == "eaten")
r3("Bubbles", "liquidity at the bubble price was traded, not pulled (book 'eaten')", BU, "bEat", P10)
# effort absorbing vs same-side absorption events in the prior 30 min (vs random bars)
EF = [r for r in LAB if r["kind"] == "effort" and r["day"] in P10]
for r in EF: r["absSame"] = float((int(r["abs_bid30"]) if int(r["dir"]) > 0 else int(r["abs_ask30"])) > 0)
EFB = []
for r in EF:
    for kk in rand_bars(int(r["k"])):
        t1 = int(bars[kk]["t"]) + 59000
        n = sum(1 for a in app[r["day"]] if a["kind"] == "absorption" and t1 - 1800000 <= a["tMs"] <= t1 and a["side"] == ("B" if int(r["dir"]) > 0 else "A"))
        EFB.append(dict(day=r["day"], absSame=float(n > 0)))
r3("Effort → result: absorbing", "same-side app absorption in the prior 30 min (vs random bars)", EF, "absSame", P10, base_rows=EFB)

# ================= STEP 4 =================
def directional(name, rows, dirf, conf, days):
    real, rnd, cf, ct = [], [], [], []
    for r in rows:
        k = int(r["k"]); s = dirf(r); m = move(k, s)
        if m is None: continue
        x = dict(day=r["day"], move=m); real.append(x)
        c = conf(r)
        if c == 1: cf.append(x)
        elif c == -1: ct.append(x)
        for kk in rand_bars(k): rnd.append(dict(day=r["day"], move=move(kk, s)))
    r4(name, "TV alone", real, rnd, "move", days)
    r4(name, "TV + book confirms", cf, rnd, "move", days)
    r4(name, "TV + book contradicts", ct, rnd, "move", days)
    r4(name, "confirms vs contradicts", cf, ct, "move", days, vs="contradicts")
directional("Bubble (side)", BU, lambda r: int(r["side"]),
            lambda r: 0 if r["imb5"] in ("", None) else 1 if float(r["imb5"]) * int(r["side"]) >= 0.2 else -1 if float(r["imb5"]) * int(r["side"]) <= -0.2 else 0, P10)
directional("Latest bubble: absorbed ✗ (against the bubble)", ab, lambda r: -int(r["side"]), lambda r: 1 if r["bookAbs"] == 1 or r["refill"] == 1 else -1, P10)
directional("Latest bubble: followed ✓ (with the bubble)", fo, lambda r: int(r["side"]), lambda r: -1 if r["bookAbs"] == 1 or r["refill"] == 1 else 1, P10)
directional("Effort: absorbing", EF, lambda r: int(r["dir"]), lambda r: 1 if r["absSame"] == 1 else -1, P10)
directional("Walls v1.0: eaten (break direction)", EA, lambda r: int(r["dir"]),
            lambda r: 1 if r["book_cls"] == "eaten" else -1 if r["book_cls"] in ("pulled", "mixed") else 0, ALL)
# wall tests: held / broken and move, vs random fixed zones born with each wall (same width, centre uniform in the range traded so far)
def ztests(k0, k1, lo, hi):
    out, away = [], 0
    for k in range(max(k0, 1), k1 + 1):
        if Hh[k] < lo or Ll[k] > hi: away += 1; continue
        if away >= 3: out.append((k, C[k - 1] > hi))
        away = 0
    return out
RW = []
for w in [e for e in WE if e["kind"] == "wall"]:
    ks = dayk[w["day"]]; k0 = w["created"] + 1; k1 = w["end"]; first = ks[0]
    lo_r, hi_r = min(Ll[first:k0]), max(Hh[first:k0]); width = w["hi"] - w["lo"]
    for _ in range(10):
        m = rng.uniform(lo_r, hi_r); lo, hi = m - width / 2, m + width / 2; n = 0
        for (k, up) in ztests(k0, k1, lo, hi):
            n += 1; h = held(k, lo, hi, up); mv = move(k, 1 if up else -1)
            RW.append(dict(day=w["day"], testno=min(n, 3), held=None if h is None else float(h), move=mv))
TR = []
for r in TS:
    k = int(r["k"]); up = int(r["app"]) > 0; h = held(k, float(r["lo"]), float(r["hi"]), up)
    TR.append(dict(day=r["day"], testno=min(int(r["testno"]), 3), fdw=r["fdw"], held=None if h is None else float(h), move=move(k, 1 if up else -1)))
for key in ("held", "move"):
    r4("Walls v1.0: tests", "TV alone", TR, RW, key, ALL)
    for t in (1, 2, 3):
        tn = f"test {t}{'+' if t == 3 else ''}"
        A = [x for x in TR if x["testno"] == t]; R = [x for x in RW if x["testno"] == t]
        r4("Walls v1.0: tests", f"{tn} · all", A, R, key, ALL)
        r4("Walls v1.0: tests", f"{tn} · real resting wall", [x for x in A if x["fdw"] == 1], R, key, ALL)
        r4("Walls v1.0: tests", f"{tn} · no resting wall", [x for x in A if x["fdw"] == 0], R, key, ALL)
    r4("Walls v1.0: tests", "real resting wall vs none", [x for x in TR if x["fdw"] == 1], [x for x in TR if x["fdw"] == 0], key, ALL, vs="no wall")

# ---------- BH over every comparison that has a p ----------
ps = sorted([(r["p"], i, t) for t, L_ in (("3", S3), ("4", S4)) for i, r in enumerate(L_) if r.get("p") is not None])
m = len(ps); prev = 1; Q = {}
for rank in range(m, 0, -1):
    p, i, t = ps[rank - 1]; prev = min(prev, p * m / rank); Q[(t, i)] = prev
for (t, i), q in Q.items(): (S3 if t == "3" else S4)[i]["q"] = q
def dump(rows, fn):
    cols = list(dict.fromkeys(c for r in rows for c in r))
    with open(f"{OUT}/{fn}", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader()
        for r in rows: w.writerow({c: (round(v, 4) if isinstance(v, float) else v) for c, v in r.items()})
dump(S3, "step3_tv_vs_book.csv"); dump(S4, "step4_edge.csv")
json.dump(dict(S3=S3, S4=S4, bh=m), open(f"{OUT}/results.json", "w"))
print("BH comparisons:", m)
for r in S3: print("S3", r["item"][:28].ljust(28), r["measure"][:60].ljust(60), f'{r["value"]:.3f}', "" if "lo" not in r else f'[{r["lo"]:.3f},{r["hi"]:.3f}]', r["n"], r["days"], "" if "diff" not in r else f'base {r["base"]:.3f} diff {r["diff"]:+.3f} [{r["diff_lo"]:+.3f},{r["diff_hi"]:+.3f}] h {r["h1"]:+.3f}/{r["h2"]:+.3f} q {r["q"]:.3f}')
for r in S4: print("S4", r["signal"][:34].ljust(34), r["group"][:28].ljust(28), r["metric"], r["n"], r["days"], f'{r["a"]:.3f} vs {r["b"]:.3f} diff {r["diff"]:+.3f} [{r["lo"]:+.3f},{r["hi"]:+.3f}] h {"" if r["h1"] is None else round(r["h1"],2)}/{"" if r["h2"] is None else round(r["h2"],2)} q {r["q"]:.3f}')
