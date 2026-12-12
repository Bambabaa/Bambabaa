"""Chart: CV AUC by book component and horizon, for next-trade side and mid direction."""
import sys, json
OUT = sys.argv[1]; d = json.load(open(f"{OUT}/book_results.json")); HS = [1, 5, 30, 60, 300]
GN = ["ALL book", "queue_imbalance", "volume_grid", "order_flow_imbalance", "depth_change", "executions", "recent_mid_move"]
COL = ["#111", "#2a6fdb", "#7c4dce", "#d9822b", "#c23b5c", "#1b9e5a", "#8a8f98"]
W, H = 1200, 490; s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="Inter,Arial" font-size="13"><rect width="100%" height="100%" fill="#fff"/>',
 '<text x="20" y="28" font-size="17" font-weight="600">NQ order book: how much each component tells about the next seconds (CV AUC, Dec 1–10; 0.50 = nothing)</text>']
for i, (tg, title) in enumerate((("side", "Next-trade side (who trades more volume)"), ("mid", "Mid-price direction"))):
    x0, y0, pw, ph = 70 + i * 580, 70, 480, 300; lo, hi = 0.47, 0.58
    Y = lambda v: y0 + ph - (v - lo) / (hi - lo) * ph; X = lambda k: x0 + k * pw / 4
    s.append(f'<text x="{x0}" y="{y0 - 12}" font-weight="600">{title}</text>')
    for v in (0.48, 0.50, 0.52, 0.54, 0.56, 0.58):
        s.append(f'<line x1="{x0}" x2="{x0 + pw}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{"#999" if v == .5 else "#eee"}"/><text x="{x0 - 8}" y="{Y(v) + 4:.1f}" text-anchor="end" fill="#666">{v:.2f}</text>')
    for k, h in enumerate(HS): s.append(f'<text x="{X(k):.1f}" y="{y0 + ph + 20}" text-anchor="middle" fill="#666">{h} s</text>')
    for j, g in enumerate(GN):
        pts = [(X(k), Y(next(r["cv_auc"] for r in d["res"] if r["target"] == tg and r["horizon_s"] == h and r["features"] == g))) for k, h in enumerate(HS)]
        s.append(f'<polyline fill="none" stroke="{COL[j]}" stroke-width="{3.5 if j == 0 else 2}" points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}"/>')
for j, g in enumerate(GN):
    s.append(f'<rect x="{40 + j * 165}" y="{H - 45}" width="14" height="14" fill="{COL[j]}"/><text x="{60 + j * 165}" y="{H - 33}">{g.replace("_", " ")}</text>')
s.append("</svg>"); open(f"{OUT}/book_auc_by_component.svg", "w").write("\n".join(s))
