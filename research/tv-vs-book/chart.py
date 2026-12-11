"""Forest chart: every comparison in the BH family. Left = rates / held (pp), right = 15-bar move (pts)."""
import json, sys, html
R = json.load(open(sys.argv[1])); out = sys.argv[2]
rows = []
for r in R["S3"]:
    if "diff" in r: rows.append(dict(lab=f'TRACK · {r["item"]} · {r["measure"][:58]}', u="pp", d=100 * r["diff"], lo=100 * r["diff_lo"], hi=100 * r["diff_hi"], q=r["q"], n=r["n"]))
for r in R["S4"]:
    pp = r["metric"] == "held"
    rows.append(dict(lab=f'EDGE · {r["signal"][:34]} · {r["group"]}' + ("" if r["vs"] == "random" else f' (vs {r["vs"]})') + (" · held" if pp else " · move"),
                     u="pp" if pp else "pts", d=r["diff"] * (100 if pp else 1), lo=r["lo"] * (100 if pp else 1), hi=r["hi"] * (100 if pp else 1), q=r["q"], n=r["n"]))
L, W, top = 560, 300, 60; H = top + 40 + 19 * len(rows)
def X(v, x0, lim): return x0 + W / 2 + max(-lim, min(lim, v)) / lim * (W / 2 - 8)
s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{L + 2 * W + 40}" height="{H}" font-family="Helvetica,Arial,sans-serif" font-size="11"><rect width="100%" height="100%" fill="#fff"/>',
     '<text x="10" y="20" font-size="14" font-weight="700">TradingView readings vs the real NQ book · difference with day-bootstrap 95% range (Dec 1–10, 8 sessions)</text>']
for u, x0, lim, title in (("pp", L, 40, "Rates / held (percentage points)"), ("pts", L + W + 20, 30, "15-bar move (points)")):
    s += [f'<text x="{x0 + W / 2}" y="{top - 12}" text-anchor="middle" font-weight="600">{title}</text>',
          f'<line x1="{X(0, x0, lim)}" y1="{top - 5}" x2="{X(0, x0, lim)}" y2="{H - 35}" stroke="#222"/>',
          f'<text x="{X(-lim, x0, lim)}" y="{H - 22}" fill="#555">−{lim}</text><text x="{X(lim, x0, lim)}" y="{H - 22}" text-anchor="end" fill="#555">+{lim}</text>']
    for i, r in enumerate(rows):
        if r["u"] != u: continue
        y = top + 8 + 19 * i; col = "#b3261e" if r["q"] < 0.05 else "#1f5fa8"
        s.append(f'<line x1="{X(r["lo"], x0, lim)}" y1="{y}" x2="{X(r["hi"], x0, lim)}" y2="{y}" stroke="{col}" stroke-width="2"/><circle cx="{X(r["d"], x0, lim)}" cy="{y}" r="3.5" fill="{col}"/>')
        if r["lo"] < -lim or r["hi"] > lim: s.append(f'<text x="{x0 + W - 2}" y="{y - 3}" text-anchor="end" fill="#999" font-size="9">clipped</text>')
for i, r in enumerate(rows):
    y = top + 8 + 19 * i
    s.append(f'<text x="10" y="{y + 4}">{html.escape(r["lab"][:92])} · n {r["n"]}{" ★" if r["q"] < 0.05 else ""}</text>')
s.append(f'<text x="10" y="{H - 6}" fill="#555">Red / ★ = q &lt; 0.05 after Benjamini–Hochberg over all {R["bh"]} comparisons. TRACK = TV label vs its book counterpart; EDGE = outcome vs random bars / levels. P10.4 readings Dec 2–10 (Dec 1 warm-up).</text></svg>')
open(out, "w").write("\n".join(s))
