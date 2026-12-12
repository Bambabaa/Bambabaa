"""Bars and footprint built from the trade tape."""
import numpy as np
from collections import defaultdict

def bars_from_trades(tr, span_ms=60000):
    """-> dict bar_open_ms -> [o,h,l,c,volume] in ticks; empty bars omitted."""
    out = {}
    key = tr.ts // span_ms * span_ms
    for k, p, s in zip(key, tr.px, tr.sz):
        b = out.get(k)
        if b is None: out[k] = [p, p, p, p, s]
        else: b[1] = max(b[1], p); b[2] = min(b[2], p); b[3] = p; b[4] += s
    return out

def footprint(tr, span_ms=60000):
    """-> dict bar_open_ms -> {price_ticks: [bid_vol (sell aggressor), ask_vol (buy aggressor)]}"""
    fp = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0]))
    for k, p, s, d in zip(tr.ts // span_ms * span_ms, tr.px, tr.sz, tr.side):
        if d > 0: fp[k][p][1] += s
        elif d < 0: fp[k][p][0] += s
    return fp

def fp_stats(cells):
    """delta, POC, stacked diagonal imbalances (ask[p] vs bid[p-1], ratio>=3)."""
    ps = sorted(cells); bid = {p: cells[p][0] for p in ps}; ask = {p: cells[p][1] for p in ps}
    delta = sum(ask.values()) - sum(bid.values())
    poc = max(ps, key=lambda p: bid[p] + ask[p]) if ps else None
    buy_imb = [p for p in ps if ask[p] >= 3 * max(bid.get(p - 1, 0), 1) and ask[p] >= 5]
    sell_imb = [p for p in ps if bid[p] >= 3 * max(ask.get(p + 1, 0), 1) and bid[p] >= 5]
    def stacked(lst):
        best = run = 1 if lst else 0
        for a, b in zip(lst, lst[1:]): run = run + 1 if b == a + 1 else 1; best = max(best, run)
        return best
    unfinished_high = bool(ps) and bid[ps[-1]] > 0 and ask[ps[-1]] > 0   # both sides traded at the extreme
    unfinished_low = bool(ps) and bid[ps[0]] > 0 and ask[ps[0]] > 0
    return dict(delta=delta, poc=poc, stacked_buy=stacked(buy_imb), stacked_sell=stacked(sell_imb),
                unfinished_high=unfinished_high, unfinished_low=unfinished_low)
