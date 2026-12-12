"""Sanity checks on real data. Set OF_RAW to the local raw directory; skipped otherwise (no data in the repo)."""
import os, pytest, numpy as np
from of.data import load_trades, load_bars
from of.bars import bars_from_trades
RAW = os.environ.get("OF_RAW")
pytestmark = pytest.mark.skipif(not RAW, reason="OF_RAW not set")
DAYS = sorted(f[7:17] for f in os.listdir(RAW) if f.startswith("trades_") and f.endswith(".csv")) if RAW else []

@pytest.mark.parametrize("day", DAYS)
def test_rebuilt_bars_match_vendor_bars(day):
    tr = load_trades(RAW, day); mine = bars_from_trades(tr); ref = load_bars(RAW, day)
    n = len(ref); vol_ok = ohlc_ok = 0
    for r in ref:
        m = mine.get(int(r[0]))
        if m is None: continue
        vol_ok += int(m[4] == r[5]); ohlc_ok += int(m[1] == r[2] and m[2] == r[3] and m[3] == r[4])
    assert vol_ok / n >= 0.99 and ohlc_ok / n >= 0.99, (vol_ok / n, ohlc_ok / n)

@pytest.mark.parametrize("day", DAYS)
def test_aggressor_coverage(day):
    tr = load_trades(RAW, day)
    assert (tr.side == 0).mean() < 0.02 and np.all(np.diff(tr.ts) >= 0)
