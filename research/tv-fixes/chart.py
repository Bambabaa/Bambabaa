"""Chart: error rate by condition bucket for Q1-Q4 (day-bootstrap 95% range); dashed line = the label's overall error rate."""
import json, sys, html
R = json.load(open(sys.argv[1])); out = sys.argv[2]
labels = [r["label"] for r in R["S1"]]; base = {r["label"]: r["error_rate"] for r in R["S1"]}
conds = ["range_vs_median60", "close_location", "volume_rank240", "speed_ticks_per_s", "trade_count_rank240", "wall_age_bars", "test_number", "wall_size_rank", "dist_to_wall_pts", "bubble_bin", "bars_to_decision"]
nice = {"range_vs_median60": "bar range ÷ median (60)", "close_location": "close location", "volume_rank240": "volume rank (240)", "speed_ticks_per_s": "speed (ticks/s)",
        "trade_count_rank240": "trade-count rank* (needs book)", "wall_age_bars": "wall age (bars)", "test_number": "test number", "wall_size_rank": "wall size rank",
        "dist_to_wall_pts": "distance at open (pts)", "bubble_bin": "bubble bin", "bars_to_decision": "bars to decision"}
cells = {}
for r in R["S2"]: cells.setdefault((r["label"], r["condition"]), []).append(r)
used = [c for c in conds if any((l, c) in cells for l in labels)]
cw, ch, lw, top = 190, 150, 170, 70; W = lw + cw * len(used) + 20; H = top + ch * len(labels) + 50
s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="Helvetica,Arial,sans-serif" font-size="10"><rect width="100%" height="100%" fill="#fff"/>',
     '<text x="10" y="20" font-size="14" font-weight="700">When the TradingView reading is wrong: error rate by condition (vs the real NQ book, Dec 1–10)</text>',
     '<text x="10" y="38" fill="#555">Bars = error rate per bucket with day-bootstrap 95% range · dashed = overall error rate · red = bucket differs from the rest, q &lt; 0.05 (BH over all reported) · buckets with n &lt; 10 not shown</text>']
for j, c in enumerate(used): s.append(f'<text x="{lw + cw * j + cw / 2}" y="{top - 8}" text-anchor="middle" font-weight="600">{html.escape(nice[c])}</text>')
for i, l in enumerate(labels):
    y0 = top + ch * i
    s.append(f'<text x="10" y="{y0 + ch / 2}" font-weight="600">{html.escape(l[:26])}</text><text x="10" y="{y0 + ch / 2 + 14}" fill="#555">overall {100 * base[l]:.0f}%</text>')
    for j, c in enumerate(used):
        rows = cells.get((l, c))
        x0 = lw + cw * j; ph = ch - 40; Y = lambda v: y0 + 10 + ph * (1 - v)
        s.append(f'<rect x="{x0 + 5}" y="{y0 + 10}" width="{cw - 10}" height="{ph}" fill="#f6f6f6"/>')
        if not rows: continue
        s.append(f'<line x1="{x0 + 5}" x2="{x0 + cw - 5}" y1="{Y(base[l])}" y2="{Y(base[l])}" stroke="#444" stroke-dasharray="3,3"/>')
        bw = (cw - 20) / len(rows)
        for m, r in enumerate(rows):
            x = x0 + 10 + bw * m; col = "#b3261e" if r["q"] < 0.05 else "#7aa6d6"
            s.append(f'<rect x="{x + 2}" y="{Y(r["error_rate"])}" width="{bw - 4}" height="{y0 + 10 + ph - Y(r["error_rate"])}" fill="{col}" opacity="0.85"/>')
            s.append(f'<line x1="{x + bw / 2}" x2="{x + bw / 2}" y1="{Y(r["hi"])}" y2="{Y(r["lo"])}" stroke="#222"/>')
            s.append(f'<text x="{x + bw / 2}" y="{y0 + ph + 22}" text-anchor="middle" font-size="8.5" fill="#333">{html.escape(r["bucket"])}</text>')
        s.append(f'<text x="{x0 + 7}" y="{y0 + 19}" font-size="8" fill="#777">100%</text>')
s.append(f'<text x="10" y="{H - 10}" fill="#555">*Trade count is not available to Pine on a futures chart: shown for diagnosis only. Q1 bar delta sign uses the default close-location delta; Q2 compares with the same bubble rule run on real aggressor delta.</text></svg>')
open(out, "w").write("\n".join(s))
