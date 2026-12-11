"""Step 2: real-book labels for every TV event. Book = full-depth rebuild from mbo/ (+-20 pts, 1 snapshot/s);
trades = aggressor trades; app events = native / synthetic icebergs and absorption (events/<d>.v3.json);
full-depth walls = p99 of the last 30 min in the +-20 pt band, >= 30 s, seen the whole time (pilot rule).
For each event: resting size before / after / peak at the price, size gone, traded volume there,
eaten (traded >= 50% of gone) / pulled (< 20%) / mixed, app events within +-1 tick and +-60 s,
book imbalance within 5 ticks of the touch, and whether a full-depth wall rests there."""
import sys, csv, json, bisect, collections
RAW, PIL, OUT = sys.argv[1:4]
TICK = 0.25
bars = list(csv.DictReader(open(f"{OUT}/bars.csv")))
T = [int(b["t"]) for b in bars]; DAY = [b["day"] for b in bars]
WE = json.load(open(f"{OUT}/walls_events.json"))
EV = []  # (eid, day, kind, ticks(list), s0, s1, extra)
def add(kind, k, ticks, s0, s1, **x):
    EV.append(dict(eid=len(EV), kind=kind, k=k, day=DAY[k], ticks=sorted(set(ticks)), s0=s0, s1=s1, **x))
for k, b in enumerate(bars):
    t = T[k] // 1000
    if int(b["bubBin"]) > 0:
        p = round(float(b["bubPx"]) / TICK); add("bubble", k, [p - 1, p, p + 1], t - 1, t + 59, side=int(b["bubSide"]), bin=int(b["bubBin"]))
    if b["lbStatus"] not in ("", None):
        kb = int(b["lbBubbleK"]); p = round(float(b["lbPx"]) / TICK)
        add("status", k, [p - 1, p, p + 1], T[kb] // 1000 - 1, t + 59, st=int(b["lbStatus"]), side=int(b["lbSide"]), kb=kb)
    if k and abs(int(b["effShown"])) == 1 and b["effShown"] != bars[k - 1]["effShown"]:
        add("effort", k, [], t + 59, t + 59, dir=int(b["effShown"]))
for e in WE:
    if e["kind"] in ("test", "eaten"):
        k = e["k"]; t = T[k] // 1000; zt = list(range(round(e["lo"] / TICK), round(e["hi"] / TICK)))
        if e["kind"] == "test": add("test", k, zt, t - 1, t + 59, lo=e["lo"], hi=e["hi"], app=e["app"], testno=e["testno"], wid=e["wid"])
        else: add("eaten", k, zt, t - 61, t + 59, lo=e["lo"], hi=e["hi"], dir=e["dir"], wid=e["wid"])

# requests per day: second -> [(eid, ticks)]
req = collections.defaultdict(lambda: collections.defaultdict(list))
for e in EV:
    for s in range(e["s0"], e["s1"] + 1): req[e["day"]][s].append(e["eid"])
size_ts = {e["eid"]: [] for e in EV}  # per-second summed resting size at the event ticks
imb = {}
for day in sorted(req):
    R = req[day]
    for line in open(f"{PIL}/depth_{day}.txt"):
        s = int(line[:line.index("|")])
        if s not in R: continue
        _, bb, ba, Bs, As = line.rstrip("\n").split("|"); bb, ba = int(bb), int(ba)
        lv = {}
        for txt in (Bs, As):
            for x in filter(None, txt.split(",")):
                p, z = x.split(":"); lv[int(p)] = lv.get(int(p), 0) + int(z)
        bidN = sum(z for p, z in lv.items() if bb - 4 <= p <= bb); askN = sum(z for p, z in lv.items() if ba <= p <= ba + 4)
        for eid in R[s]:
            e = EV[eid]
            size_ts[eid].append(sum(lv.get(p, 0) for p in e["ticks"]))
            if s == e["s1"]: imb[eid] = (bidN - askN) / (bidN + askN) if bidN + askN else 0.0
    print("book", day, flush=True)

# trades by tick, app events, pilot walls
tr = collections.defaultdict(lambda: collections.defaultdict(list))
for day in sorted(req):
    for l in open(f"{RAW}/trades_{day}.csv"):
        t, p, z, _ = l.split(","); tr[day][int(p)].append((int(t), int(z)))
app = collections.defaultdict(list)
for day in sorted(req):
    for x in json.load(open(f"{RAW}/ev_{day}.json"))["events"]:
        app[day].append((x["tMs"], x["ticks"], x["kind"], x["side"], x.get("phase"), (x.get("end") or {}).get("reason")))
pw = collections.defaultdict(list)
for day in sorted(req):
    for w in json.load(open(f"{PIL}/walls_{day}.json"))["walls"]:
        pw[day].append((w["price"], w["birth"], w["end"], w["side"]))

rows = []
for e in EV:
    day, ts = e["day"], size_ts[e["eid"]]
    r = dict(eid=e["eid"], kind=e["kind"], k=e["k"], day=day)
    for key in ("side", "bin", "st", "kb", "dir", "lo", "hi", "app", "testno", "wid"):
        if key in e: r[key] = e[key]
    if e["ticks"]:
        before, after, peak = (ts[0], ts[-1], max(ts)) if ts else (None, None, None)
        gone = peak - after if ts else None
        vol = sum(z for p in e["ticks"] for (t, z) in tr[day].get(p, []) if e["s0"] * 1000 <= t <= e["s1"] * 1000 + 999)
        f = vol / gone if gone else None
        cls = "none" if not gone else "eaten" if f >= 0.5 else "pulled" if f < 0.2 else "mixed"
        lo_t, hi_t = e["ticks"][0] - 1, e["ticks"][-1] + 1
        near = [a for a in app[day] if lo_t <= a[1] <= hi_t and (e["s0"] - 60) * 1000 <= a[0] <= (e["s1"] + 60) * 1000]
        r.update(rest_before=before, rest_after=after, rest_peak=peak, gone=gone, traded=vol, book_cls=cls,
                 n_native=sum(a[2] == "native-icebergs" for a in near), n_synth=sum(a[2] == "synthetic-icebergs" for a in near),
                 n_absorb=sum(a[2] == "absorption" for a in near),
                 absorb_sides="".join(sorted(set(a[3] for a in near if a[2] == "absorption"))))
        s_test = e["s0"] + 1
        r["fd_wall"] = int(any(lo_t + 1 <= p <= hi_t - 1 and b0 <= s_test <= b1 for (p, b0, b1, sd) in pw[day]))
    if e["kind"] == "effort":
        t1 = e["s1"] * 1000
        win = [a for a in app[day] if a[2] == "absorption" and t1 - 1800000 <= a[0] <= t1]
        r.update(abs_bid30=sum(a[3] == "B" for a in win), abs_ask30=sum(a[3] == "A" for a in win))
    r["imb5"] = round(imb.get(e["eid"], 0.0), 3) if e["eid"] in imb else None
    rows.append(r)
cols = sorted({c for r in rows for c in r}, key=lambda c: (c not in ("eid", "kind", "k", "day"), c))
with open(f"{OUT}/book_labels.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
print(collections.Counter(r["kind"] for r in rows), collections.Counter((r["kind"], r.get("book_cls")) for r in rows))
