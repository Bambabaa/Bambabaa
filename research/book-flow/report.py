"""CSVs + chart: CV AUC by horizon and feature set (logistic), for next-trade side and mid direction."""
import sys, json, csv
OUT = sys.argv[1]; d = json.load(open(f"{OUT}/bf_results.json"))
for k, fn in (("res", "bf_models.csv"), ("cmp", "bf_gain_vs_candle.csv")):
    with open(f"{OUT}/{fn}", "w", newline="") as f: w = csv.DictWriter(f, list(d[k][0])); w.writeheader(); w.writerows(d[k])
HS = [1, 5, 30, 60, 300]; SETS = sorted({r["features"] for r in d["res"]}); COL = ["#8a8f98", "#2a6fdb", "#d9822b", "#1b9e5a"]
W, H = 1200, 470; s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="Inter,Arial" font-size="13"><rect width="100%" height="100%" fill="#fff"/>',
 '<text x="20" y="28" font-size="17" font-weight="600">Book vs candle: CV AUC by horizon (logistic, leave-one-day-out, Dec 1–10). 0.50 = no information</text>']
for i, (tg, title) in enumerate((("side", "Next-trade side (who trades more volume)"), ("mid", "Mid-price direction"))):
    x0, y0, pw, ph = 70 + i * 580, 70, 480, 300; lo, hi = 0.49, 0.58
    Y = lambda v: y0 + ph - (v - lo) / (hi - lo) * ph; X = lambda k: x0 + k * pw / 4
    s.append(f'<text x="{x0}" y="{y0 - 12}" font-weight="600">{title}</text>')
    for v in (0.50, 0.52, 0.54, 0.56, 0.58):
        s.append(f'<line x1="{x0}" x2="{x0 + pw}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{"#999" if v == .5 else "#eee"}"/><text x="{x0 - 8}" y="{Y(v) + 4:.1f}" text-anchor="end" fill="#666">{v:.2f}</text>')
    for k, h in enumerate(HS): s.append(f'<text x="{X(k):.1f}" y="{y0 + ph + 20}" text-anchor="middle" fill="#666">{h} s</text>')
    for j, sn in enumerate(SETS):
        pts = [(X(k), Y(next(r["cv_auc"] for r in d["res"] if r["target"] == tg and r["horizon_s"] == h and r["features"] == sn and r["model"] == "logistic"))) for k, h in enumerate(HS)]
        s.append(f'<polyline fill="none" stroke="{COL[j]}" stroke-width="2.5" points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}"/>')
        s += [f'<circle cx="{a:.1f}" cy="{b:.1f}" r="3.5" fill="{COL[j]}"/>' for a, b in pts]
for j, sn in enumerate(SETS):
    s.append(f'<rect x="{70 + j * 280}" y="{H - 40}" width="14" height="14" fill="{COL[j]}"/><text x="{90 + j * 280}" y="{H - 28}">{sn[2:]}</text>')
s.append("</svg>"); open(f"{OUT}/bf_auc_by_horizon.svg", "w").write("\n".join(s))
