"""Loaders and session logic. Raw files stay outside the repo; pass their directory in.
trades_<d>.csv : ts_ms, price_ticks, size, side (B buy aggressor / A sell aggressor / N none)
bars_<d>.csv   : ts_ms (bar open, UTC), open, high, low, close (points), volume
depth_<d>.txt  : sec|best_bid|best_ask|tick:size,...(bids)|tick:size,...(asks)   (1-s snapshots rebuilt from MBO)"""
from dataclasses import dataclass
from zoneinfo import ZoneInfo
import datetime as dt, numpy as np

CT = ZoneInfo("America/Chicago")

@dataclass
class Trades:
    ts: np.ndarray      # int64 ms UTC
    px: np.ndarray      # int64 price in ticks
    sz: np.ndarray      # float size
    side: np.ndarray    # +1 buy aggressor, -1 sell aggressor, 0 unknown

def load_trades(raw_dir: str, day: str) -> Trades:
    a = np.loadtxt(f"{raw_dir}/trades_{day}.csv", delimiter=",", dtype=str)
    side = np.where(a[:, 3] == "B", 1, np.where(a[:, 3] == "A", -1, 0)).astype(np.int8)
    t = Trades(a[:, 0].astype(np.int64), a[:, 1].astype(np.int64), a[:, 2].astype(float), side)
    o = np.argsort(t.ts, kind="stable")  # stable: keep exchange sequence for equal timestamps
    return Trades(t.ts[o], t.px[o], t.sz[o], t.side[o])

def load_bars(raw_dir: str, day: str, tick: float = 0.25) -> np.ndarray:
    """Returns array [ts_ms, o, h, l, c (ticks), volume]."""
    b = np.loadtxt(f"{raw_dir}/bars_{day}.csv", delimiter=",")
    b[:, 1:5] = np.round(b[:, 1:5] / tick)
    return b

def ct_time(ts_ms) -> dt.datetime:
    return dt.datetime.fromtimestamp(ts_ms / 1000, tz=dt.timezone.utc).astimezone(CT)

def session_mask(ts_ms: np.ndarray, rth_only: bool, rth=("08:30", "15:00"), flat_before_close_min: int = 0) -> np.ndarray:
    """True where trading is allowed. Uses real CT clock (handles DST via zoneinfo)."""
    if not rth_only: return np.ones(len(ts_ms), bool)
    mins = np.array([(lambda t: t.hour * 60 + t.minute)(ct_time(x)) for x in ts_ms[:: max(1, len(ts_ms) // 2000)]])
    # vectorised: offset of CT from UTC is constant within one session day -> compute once
    off = int(ct_time(int(ts_ms[0])).utcoffset().total_seconds() // 60)
    m = ((ts_ms // 60000) + off) % 1440
    h0, m0 = map(int, rth[0].split(":")); h1, m1 = map(int, rth[1].split(":"))
    return (m >= h0 * 60 + m0) & (m < h1 * 60 + m1 - flat_before_close_min)

def per_second(tr: Trades, s0: int, n: int):
    """Per-second arrays on a full clock starting at UTC second s0: signed vol, volume, trade count, last price (ffill)."""
    sec = tr.ts // 1000 - s0; k = (sec >= 0) & (sec < n); sec = sec[k]
    sv = np.bincount(sec, tr.sz[k] * tr.side[k], n); v = np.bincount(sec, tr.sz[k], n); nt = np.bincount(sec, minlength=n).astype(float)
    last = np.full(n, np.nan); last[sec] = tr.px[k]  # later trades in a second overwrite -> last price
    idx = np.where(~np.isnan(last), np.arange(n), 0); np.maximum.accumulate(idx, out=idx); last = last[idx]
    return sv, v, nt, last
