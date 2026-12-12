import numpy as np
def bh(p):
    p = np.asarray(p, float); o = np.argsort(p); m = len(p); q = np.empty(m)
    q[o] = np.minimum.accumulate((p[o] * m / np.arange(1, m + 1))[::-1])[::-1]; return np.minimum(q, 1)
def sign_shuffle_p(trades_by_day_fn, signals_by_day, runs, seed):
    """Null: same entry times, random direction (per signal). p = share of null expectancy >= observed."""
    rng = np.random.default_rng(seed)
    obs = np.mean([t.ticks for d, s in signals_by_day.items() for t in trades_by_day_fn(d, s)])
    null = []
    for _ in range(runs):
        ts = [t.ticks for d, s in signals_by_day.items() for t in trades_by_day_fn(d, [(a, int(rng.choice([-1, 1]))) for a, _ in s])]
        null.append(np.mean(ts) if ts else 0)
    null = np.array(null); return float(obs), float((np.sum(null >= obs) + 1) / (runs + 1)), null
