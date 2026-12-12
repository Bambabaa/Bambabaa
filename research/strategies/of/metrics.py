import numpy as np
def summary(trades, tick_value=5.0):
    if not trades: return dict(n=0)
    t = np.array([x.ticks for x in trades]); u = np.array([x.usd for x in trades]); eq = np.cumsum(u)
    days = sorted({x.day for x in trades}); dp = np.array([sum(x.usd for x in trades if x.day == d) for d in days])
    gw, gl = u[u > 0].sum(), -u[u < 0].sum()
    return dict(n=len(t), expectancy_ticks_gross=round(t.mean(), 3), expectancy_usd_net=round(u.mean(), 2), win_rate=round((u > 0).mean(), 3),
                profit_factor=round(gw / gl, 3) if gl else None, net_usd=round(u.sum(), 2), max_dd_usd=round((np.maximum.accumulate(eq) - eq).max(), 2),
                daily_sharpe_ann=round(dp.mean() / dp.std() * np.sqrt(252), 2) if len(dp) > 1 and dp.std() > 0 else None,
                days=len(days), trades_per_day=round(len(t) / len(days), 1))
def per_day(trades):
    days = sorted({x.day for x in trades})
    return [dict(day=d, n=sum(x.day == d for x in trades), net_usd=round(sum(x.usd for x in trades if x.day == d), 2),
                 ticks=round(sum(x.ticks for x in trades if x.day == d), 2)) for d in days]
