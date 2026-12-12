"""Tables + chart: model scores, permutation importance, univariate AUC (day-block bootstrap, BH), outcome rate by quintile for top drivers."""
import sys, json, csv, numpy as np
OUT = sys.argv[1]; D = json.load(open(f"{OUT}/features.json")); M = json.load(open(f"{OUT}/model_results.json"))
R, F, TVF = D["rows"], D["feat"], set(D["tv"]); HO = "2026-12-11"; rng = np.random.default_rng(11)
TASKS = {"A_eaten_vs_pulled": (lambda r: r["label"] in ("eaten", "pulled"), lambda r: r["label"] == "eaten", "eaten"),
         "B_price_moves_away": (lambda r: r["label"] != "mixed", lambda r: r["label"] == "away", "price moved away"),
         "C_survives_60s_more": (lambda r: True, lambda r: r["life_after"] > 60, "lives >60 s more")}
def dump(rows, fn):
    with open(f"{OUT}/{fn}", "w", newline="") as f: w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
def auc(y, p):
    o = np.argsort(p, kind="mergesort"); r = np.empty(len(p)); r[o] = np.arange(1, len(p) + 1)
    _, inv, cnt = np.unique(p, return_inverse=True, return_counts=True); r = (np.bincount(inv, r) / cnt)[inv]
    n1 = y.sum(); n0 = len(y) - n1; return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)
dump(M["res"], "wm_models.csv")
uni, quint = [], []
for tn, (keep, lab, word) in TASKS.items():
    rs = [r for r in R if keep(r) and r["day"] != HO]; y = np.array([lab(r) for r in rs], float); days = np.array([r["day"] for r in rs])
    ud = np.unique(days); idx = {d: np.where(days == d)[0] for d in ud}
    for f in F:
        x = np.array([r[f] for r in rs], float); a = auc(y, x); bs = []
        for _ in range(400):
            ii = np.concatenate([idx[d] for d in rng.choice(ud, len(ud))]); bs.append(auc(y[ii], x[ii]))
        bs = np.array(bs); p = min(1, 2 * min(np.mean(bs <= .5), np.mean(bs >= .5)) + 1 / 400)
        uni.append(dict(task=tn, feature=f, tv_computable="Y" if f in TVF else "N (book)", auc=round(a, 3),
                        lo=round(np.percentile(bs, 2.5), 3), hi=round(np.percentile(bs, 97.5), 3),
                        direction=f"higher → more {word}" if a > .5 else f"higher → less {word}", p=round(p, 4)))
# BH over every task × feature
ps = np.array([u["p"] for u in uni]); o = np.argsort(ps); q = np.empty(len(ps)); m = len(ps)
q[o] = np.minimum.accumulate((ps[o] * m / np.arange(1, m + 1))[::-1])[::-1]
for u, qq in zip(uni, q): u["q_bh"] = round(min(qq, 1), 4)
dump(sorted(uni, key=lambda u: (u["task"], -abs(u["auc"] - .5))), "wm_univariate.csv")
imp = sorted(M["imp"], key=lambda r: (r["task"], -r["auc_drop"])); dump(imp, "wm_importance.csv")
for tn, (keep, lab, word) in TASKS.items():
    top = [r["feature"] for r in imp if r["task"] == tn][:6]
    rs = [r for r in R if keep(r) and r["day"] != HO]; y = np.array([lab(r) for r in rs], float)
    for f in top:
        x = np.array([r[f] for r in rs], float); qs = np.unique(np.quantile(x, [0, .2, .4, .6, .8, 1]))
        b = np.clip(np.searchsorted(qs, x, "right") - 1, 0, len(qs) - 2)
        for k in range(len(qs) - 1):
            s = b == k
            if s.sum() >= 10: quint.append(dict(task=tn, feature=f, bucket=f"{qs[k]:.3g}–{qs[k+1]:.3g}", n=int(s.sum()), outcome_rate=round(y[s].mean(), 3)))
dump(quint, "wm_drivers_by_bucket.csv")
# chart: top-8 permutation importance per task, TV vs book coloured
W, H = 1500, 560; svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="Inter,Arial" font-size="13"><rect width="100%" height="100%" fill="#fff"/>',
    '<text x="20" y="30" font-size="18" font-weight="600">What drives each wall outcome: permutation importance (AUC drop, depth-3 boosting, leave-one-day-out CV)</text>',
    '<rect x="20" y="44" width="12" height="12" fill="#2a6fdb"/><text x="38" y="55">TV-computable</text><rect x="150" y="44" width="12" height="12" fill="#d9822b"/><text x="168" y="55">needs order book</text>']
for t, tn in enumerate(TASKS):
    x0 = 20 + t * 495; rows = [r for r in imp if r["task"] == tn][:8]; mx = max(r["auc_drop"] for r in rows)
    res = [r for r in M["res"] if r["task"] == tn and r["model"] == "boost_interact_d3"]
    a_all = next(r for r in res if r["features"] == "all"); a_tv = next(r for r in res if r["features"] == "tv_only")
    svg.append(f'<text x="{x0}" y="92" font-size="15" font-weight="600">{tn.replace("_", " ")}</text>')
    svg.append(f'<text x="{x0}" y="112" fill="#555">CV AUC all {a_all["cv_auc"]} · TV-only {a_tv["cv_auc"]} · hold-out {a_all["holdout_auc"]}</text>')
    for i, r in enumerate(rows):
        y = 135 + i * 48; w = 170 * max(r["auc_drop"], 0) / mx; c = "#2a6fdb" if r["tv"] else "#d9822b"
        svg.append(f'<text x="{x0}" y="{y + 15}">{r["feature"]}</text><rect x="{x0 + 165}" y="{y}" width="{w:.1f}" height="22" fill="{c}" rx="2"/>'
                   f'<text x="{x0 + 170 + w:.1f}" y="{y + 15}" fill="#333">{r["auc_drop"]:.3f} ({r["days_positive"]}/{r["of_days"]} days)</text>')
svg.append("</svg>"); open(f"{OUT}/wm_importance.svg", "w").write("\n".join(svg))
print("sig (q<.05):", sum(u["q_bh"] < .05 for u in uni), "of", len(uni))
for tn in TASKS:
    print("\n==", tn); [print(f'  {r["feature"]:22s} {r["auc_drop"]:.4f} {r["days_positive"]}/{r["of_days"]} tv={r["tv"]}') for r in imp if r["task"] == tn][:0]
    for r in [r for r in imp if r["task"] == tn][:6]:
        u = next(u for u in uni if u["task"] == tn and u["feature"] == r["feature"])
        print(f'  {r["feature"]:22s} drop {r["auc_drop"]:.4f} {r["days_positive"]}/{r["of_days"]}d  uniAUC {u["auc"]} q {u["q_bh"]}  ' + " | ".join(f'{b["bucket"]}:{b["outcome_rate"]}' for b in quint if b["task"] == tn and b["feature"] == r["feature"]))
