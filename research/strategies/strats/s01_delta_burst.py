"""S01 Delta burst continuation (reference template).
Thesis: a burst of one-sided aggression (z-scored signed volume over a short window) that also moves price
marks an informed or forced participant (stop cascade, inventory dump) still working; the other side is
passive liquidity providers who get run over. Hypothesis only: continuation over the next ~60 s.
Data: trades with aggressor side. Clock: 1 s."""
import numpy as np
from of.data import per_second, session_mask

def features(tr, s0, n, p):
    sv, v, nt, last = per_second(tr, s0, n)
    c = np.concatenate([[0], np.cumsum(sv)]); cn = np.concatenate([[0], np.cumsum(nt)])
    W = p["window_s"]; t = np.arange(n)
    dW = c[t + 1] - c[np.maximum(t + 1 - W, 0)]
    nW = cn[t + 1] - cn[np.maximum(t + 1 - W, 0)]
    mv = last - np.concatenate([np.full(W, np.nan), last[:-W]])
    # rolling std of dW over the look-back, using only the past (shifted by one window: no overlap with the current burst)
    L = p["z_lookback_s"]; c1 = np.concatenate([[0], np.cumsum(dW)]); c2 = np.concatenate([[0], np.cumsum(dW ** 2)])
    lo = np.maximum(t - W - L, 0); hi = np.maximum(t - W, 0); m = np.maximum(hi - lo, 1)
    mu = (c1[hi] - c1[lo]) / m; sd = np.sqrt(np.maximum((c2[hi] - c2[lo]) / m - mu ** 2, 1e-9))
    z = np.where(hi - lo >= L // 2, (dW - mu) / sd, np.nan)
    return dict(z=z, move=mv, ntr=nW, last=last)

def signals(tr, p, ex):
    """-> list of (t_ms, side) at the END of the triggering second (only information up to that second)."""
    s0 = int(tr.ts[0] // 1000); n = int(tr.ts[-1] // 1000 - s0 + 1)
    f = features(tr, s0, n, p)
    t_ms = (np.arange(n) + s0 + 1) * 1000 - 1
    ok = session_mask(t_ms, p.get("rth_only", True), flat_before_close_min=ex.get("flat_before_close_min", 0))
    z, mv = f["z"], f["move"]
    long_ = ok & (z >= p["z_entry"]) & (mv >= p["min_move_ticks"]) & (f["ntr"] >= p["min_trades"])
    short = ok & (z <= -p["z_entry"]) & (mv <= -p["min_move_ticks"]) & (f["ntr"] >= p["min_trades"])
    out = [(int(t_ms[i]), 1) for i in np.where(long_)[0]] + [(int(t_ms[i]), -1) for i in np.where(short)[0]]
    return sorted(out)
