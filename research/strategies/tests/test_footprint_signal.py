import numpy as np
from of.data import Trades
from of.bars import bars_from_trades, footprint, fp_stats
from of.backtest import run

def T(rows):
    a = np.array(rows, dtype=float)
    return Trades(a[:, 0].astype(np.int64), a[:, 1].astype(np.int64), a[:, 2], a[:, 3].astype(np.int8))

def test_bars_and_footprint():
    tr = T([[0, 100, 2, 1], [10, 101, 3, 1], [20, 99, 4, -1], [60000, 99, 1, -1]])
    b = bars_from_trades(tr)
    assert b[0] == [100, 101, 99, 99, 9] and b[60000] == [99, 99, 99, 99, 1]
    fp = footprint(tr); s = fp_stats(fp[0])
    assert s["delta"] == 5 - 4 and s["poc"] == 99 and fp[0][101][1] == 3 and fp[0][99][0] == 4

def test_stacked_imbalance():
    cells = {100: [0, 10], 101: [1, 12], 102: [1, 15], 103: [20, 0]}
    s = fp_stats(cells); assert s["stacked_buy"] == 3

CFG = {"execution": {"latency_ms": 50, "slippage_ticks_market": 1, "daily_loss_limit_usd": 1e9, "cooldown_s": 0},
       "instrument": {"tick_value_usd": 5.0, "commission_rt_usd": 0.0},
       "_strategy": {"stop_ticks": 4, "target_ticks": 4, "max_hold_s": 60}}

def test_backtest_target_needs_trade_through_and_latency():
    # signal at t=0; first trade after 50 ms latency is at t=100 (px 100) -> long fill 101 (1 tick slip)
    tr = T([[10, 99, 1, 1], [100, 100, 1, 1], [200, 105, 1, 1], [300, 106, 1, 1]])
    t = run(tr, [(0, 1)], CFG, "d")[0]
    assert t.px_in == 101 and t.reason == "target" and t.px_out == 105 and t.t_out == 300  # 105 touches but does not trade through

def test_backtest_stop_and_time_exit():
    tr = T([[100, 100, 1, 1], [200, 97, 1, -1]])
    t = run(tr, [(0, 1)], CFG, "d")[0]; assert t.reason == "stop" and t.px_out == 96 and t.ticks == -5
    tr = T([[100, 100, 1, 1], [70000, 102, 1, 1]])
    t = run(tr, [(0, -1)], CFG, "d")[0]; assert t.reason == "time" and t.px_in == 99

def test_signal_uses_no_future():
    from strats import s01_delta_burst as S
    rng = np.random.default_rng(0); n = 4000
    ts = np.sort(rng.integers(0, n * 1000, 20000)); px = 100 + np.cumsum(rng.integers(-1, 2, len(ts))); sd = rng.choice([-1, 1], len(ts))
    tr = T(np.c_[ts, px, np.ones(len(ts)), sd]); p = {"window_s": 10, "z_lookback_s": 600, "z_entry": 2.0, "min_move_ticks": 1, "min_trades": 1, "rth_only": False}
    full = S.signals(tr, p, {}); cut = 3000 * 1000
    k = ts < cut; tr2 = T(np.c_[ts[k], px[k], np.ones(k.sum()), sd[k]])
    part = S.signals(tr2, p, {})
    assert [s for s in full if s[0] < cut - 1000] == [s for s in part if s[0] < cut - 1000]
