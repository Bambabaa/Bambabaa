"""Event-driven backtest on the trade tape.
Fills: market orders fill at the first trade after signal_time + latency, +/- slippage ticks.
Targets are passive limits: filled only when price trades THROUGH the target by >=1 tick (no queue-priority assumption).
Stops: market on first trade at/through the stop, +/- slippage. Time exit: market at first trade after max_hold."""
from dataclasses import dataclass, field
import numpy as np

@dataclass
class Trade:
    day: str; side: int; t_sig: int; t_in: int; px_in: int; t_out: int; px_out: int; reason: str
    ticks: float = 0.0; usd: float = 0.0

def run(tr, signals, cfg, day):
    """signals: list of (t_ms, side +1/-1), time ordered. Returns list[Trade]."""
    ex, ins, sp = cfg["execution"], cfg["instrument"], cfg["_strategy"]
    lat, slip = ex["latency_ms"], ex["slippage_ticks_market"]
    out, busy_until, pnl_day = [], -1, 0.0
    for t_sig, d in signals:
        if t_sig < busy_until or pnl_day <= -ex["daily_loss_limit_usd"]: continue
        i = np.searchsorted(tr.ts, t_sig + lat, "right")
        if i >= len(tr.ts): break
        px_in = tr.px[i] + d * slip; t_in = tr.ts[i]
        stop = px_in - d * sp["stop_ticks"]; tgt = px_in + d * sp["target_ticks"]; t_end = t_in + sp["max_hold_s"] * 1000
        j = i + 1; reason = "time"; px_out = None; t_out = None
        while j < len(tr.ts) and tr.ts[j] <= t_end:
            p = tr.px[j]
            if d * (p - stop) <= 0: px_out, t_out, reason = p - d * slip, tr.ts[j], "stop"; break
            if d * (p - tgt) >= 1: px_out, t_out, reason = tgt, tr.ts[j], "target"; break
            j += 1
        if px_out is None:
            j = min(j, len(tr.ts) - 1); px_out, t_out = tr.px[j] - d * slip, tr.ts[j]
        ticks = d * (px_out - px_in); usd = ticks * ins["tick_value_usd"] - ins["commission_rt_usd"]
        out.append(Trade(day, d, int(t_sig), int(t_in), int(px_in), int(t_out), int(px_out), reason, float(ticks), float(usd)))
        pnl_day += usd; busy_until = t_out + ex["cooldown_s"] * 1000
    return out
