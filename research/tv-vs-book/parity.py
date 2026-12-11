"""20 random closed bars on one day with the values TradingView shows (data window / panel), for a manual parity check."""
import sys, csv, random, datetime
OUT, DAY = sys.argv[1], sys.argv[2]
R = [r for r in csv.DictReader(open(f"{OUT}/bars.csv")) if r["day"] == DAY]
rng = random.Random(3); pick = sorted(rng.sample(range(60, len(R) - 1), 20))
cols = ["time_CT", "open", "high", "low", "close", "volume", "DW Buy volume", "DW Sell volume", "DW Bubble bin shown", "Panel P6 %", "Panel P12 %",
        "Panel Session CVD (Daily)", "Panel Trend 15 bars", "Panel State", "Panel Aggression (Fast preset, 8 bars)", "Panel Effort → result", "Walls DW Active walls", "Walls DW Held walls"]
eff = {"1": "absorbing sells ▲", "-1": "absorbing buys ▼", "2": "efficient", "3": "drifting (thin)", "0": "mixed"}
with open(f"{OUT}/parity_{DAY}.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(cols)
    for i in pick:
        r = R[i]; t = datetime.datetime.fromtimestamp(int(r["t"]) / 1000 - 6 * 3600, datetime.timezone.utc)
        tr = {"1": "▲ Up", "-1": "▼ Down", "0": "– Flat"}[r["trend15"]] + f' · {float(r["mv15atr"]):+.1f} ATR'
        ag = int(r["agg8"]); a = f'buyers {r["aggB"]}/8' if ag > 0 else f'sellers {r["aggS"]}/8' if ag < 0 else f'even {r["aggB"]} | {r["aggS"]}'
        w.writerow([t.strftime("%Y-%m-%d %H:%M"), r["o"], r["h"], r["l"], r["c"], int(float(r["v"])), round(float(r["tvBuy"])), round(float(r["tvSell"])), r["bubBin"],
                    round(float(r["p6"])), round(float(r["p12"])), round(float(r["cvd"])), tr, r["state"] + f' · {float(r["stretch"]):+.1f} ATR', a, eff[r["effShown"]], r["nAct"], r["nHeld"]])
print(open(f"{OUT}/parity_{DAY}.csv").read())
