"""Run S01: fixed-parameter backtest per day, walk-forward parameter selection by day, sign-shuffle test.
Usage: python3 run_s01.py <raw_dir> <out_dir> [config]"""
import sys, os, json, copy, itertools, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from of.data import load_trades
from of import backtest, metrics, validate
from strats import s01_delta_burst as S

RAW, OUT = sys.argv[1], sys.argv[2]; CFG = json.load(open(sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(__file__), "config/default.json")))
os.makedirs(OUT, exist_ok=True)
DAYS = sorted(f[7:17] for f in os.listdir(RAW) if f.startswith("trades_") and f.endswith(".csv"))
TR = {d: load_trades(RAW, d) for d in DAYS}
def cfg_with(p):
    c = copy.deepcopy(CFG); c["_strategy"] = p; return c
def run_day(d, p, sigs=None):
    c = cfg_with(p); sigs = S.signals(TR[d], p, c["execution"]) if sigs is None else sigs
    return backtest.run(TR[d], sigs, c, d)
base = CFG["s01_delta_burst"]
# 1) fixed default parameters, all days
fixed = [t for d in DAYS for t in run_day(d, base)]
# 2) walk-forward: choose grid point on prior days only, trade the next day once
grid = CFG["walk_forward"]["grid"]; keys = list(grid); wf, choice = [], []
cache = {}
for combo in itertools.product(*grid.values()):
    p = dict(base, **dict(zip(keys, combo)))
    for d in DAYS: cache[(combo, d)] = run_day(d, p)
for k, d in enumerate(DAYS):
    if k < CFG["walk_forward"]["min_train_days"]: continue
    best, bscore = None, -1e9
    for combo in itertools.product(*grid.values()):
        tt = [t for dd in DAYS[:k] for t in cache[(combo, dd)]]
        if len(tt) < CFG["walk_forward"]["min_trades"]: continue
        sc = np.mean([t.ticks for t in tt])
        if sc > bscore: best, bscore = combo, sc
    if best is None: continue
    choice.append(dict(test_day=d, **dict(zip(keys, best)), train_expectancy_ticks=round(bscore, 3)))
    wf += cache[(best, d)]
# 3) sign-shuffle on fixed params: are the entry DIRECTIONS better than random at the same times?
sig = {d: S.signals(TR[d], base, cfg_with(base)["execution"]) for d in DAYS}
obs, p_shuf, null = validate.sign_shuffle_p(lambda d, s: run_day(d, base, s), sig, CFG["validation"]["shuffle_runs"], CFG["validation"]["seed"])
res = dict(days=DAYS, fixed=metrics.summary(fixed), walk_forward=metrics.summary(wf), wf_choices=choice,
           shuffle=dict(observed_expectancy_ticks=round(obs, 3), null_mean=round(float(null.mean()), 3), null_p95=round(float(np.percentile(null, 95)), 3), p=round(p_shuf, 4)),
           exit_reasons={r: sum(t.reason == r for t in fixed) for r in ("target", "stop", "time")})
json.dump(res, open(f"{OUT}/s01_results.json", "w"), indent=1)
for name, rows in (("s01_per_day_fixed.csv", metrics.per_day(fixed)), ("s01_per_day_walkforward.csv", metrics.per_day(wf)), ("s01_wf_choices.csv", choice)):
    if rows:
        with open(f"{OUT}/{name}", "w", newline="") as f: w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
print(json.dumps({k: v for k, v in res.items() if k != "wf_choices"}, indent=1))
