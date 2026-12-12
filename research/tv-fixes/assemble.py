"""Q6 panel table and the Step 5 integration table (row | current error | change | new error | export plot | needs book)."""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import dump
R = json.load(open(sys.argv[1])); OUT = sys.argv[2]
q6 = {r["panel_row"]: r for r in R["Q6"]}; ch = {(r["row"], r["change"]): r for r in R["CH"]}
fx = {(r["label"], r["change"]): r for r in R["S4"]}
pc = lambda x: "–" if x is None else f"{100 * x:.1f}%"
def e(row): r = q6.get(row); return "–" if not r else f'{100 * r["error_rate"]:.1f}% [{100 * r["lo"]:.0f}–{100 * r["hi"]:.0f}] n {r["n"]}'
BA = "show a side only when both live votes agree (else 'thin')"
FP = "footprint delta (request.footprint, Footprint engine)"
T = [
 dict(row="Trend (chart, 10-bar breakout)", current=e("Trend (chart, 10-bar breakout)"), check="direction vs real delta over the next 15 bars",
      change="none found: no TV condition moved the error away from ~50%", new="–", shows="unchanged", export="N", book="N"),
 dict(row="Trend 15 bars", current=e("Trend 15 bars"), check="direction vs real delta over the next 15 bars", change="none found (≈ coin flip on forward flow)", new="–", shows="unchanged", export="N", book="N"),
 dict(row="State (stretch)", current="Stretched " + e("State: Stretched (young trend)").split(" [")[0] + " · Strong " + e("State: Strong").split(" [")[0] + " · Building " + e("State: Building").split(" [")[0] + " · Weak " + e("State: Weak").split(" [")[0] + " · Tired " + e("State: Tired").split(" [")[0],
      check="trend side vs real delta over the next 15 bars", change="none found; 'Stretched' and 'Strong' are wrong more often than 'Weak' (flow tends not to persist after them)", new="–", shows="unchanged", export="N", book="N"),
 dict(row="Pressure 6 bars", current=e("Pressure 6 bars"), check="sign vs real aggressor P6", change=f"{FP} as a panel-only series", new=pc(ch[("Pressure 6 bars", "delta from footprint")]["new_error"]) + " (by construction) · 15 s: " + pc(ch[("Pressure 6 bars", "delta from 15 s intrabars")]["new_error"]),
      shows="same gauge, real aggressor split", export="N if panel-only; Y if the engine delta is switched (Buy/Sell volume, bins, Sent rows) → add new plots instead", book="N (needs TV Premium footprint + seconds data)"),
 dict(row="Pressure 12 bars", current=e("Pressure 12 bars"), check="sign vs real aggressor P12", change=f"{FP} as a panel-only series", new=pc(ch[("Pressure 12 bars", "delta from footprint")]["new_error"]) + " · 15 s: " + pc(ch[("Pressure 12 bars", "delta from 15 s intrabars")]["new_error"]),
      shows="same gauge", export="N if panel-only; else Y", book="N (TV footprint)"),
 dict(row="Latest bubble (followed / absorbed / stalled)", current="followed " + e("Latest bubble: followed ✓") + " · absorbed " + e("Latest bubble: absorbed ✗"),
      check="followed: no refill and real delta after on the bubble side; absorbed: refill at the price", change="none of the 4 TV filters helped (bin ≥ 2: +3 pp, not significant); the bubble source is the real lever",
      new="–", shows="unchanged", export="N", book="refill check itself needs the book (platform feature)"),
 dict(row="Strongest · burst", current="burst Δ side " + e("Strongest · burst (bar volume ≥ 3× median): Δ side") + " · strongest 5m side " + e("Strongest 5m bubble: side"),
      check="side vs real bar delta", change=f"{FP}", new="0% by construction", shows="same", export="Y (Burst Δ %, Bubble bin) → add new plots", book="N (TV footprint)"),
 dict(row="Session CVD", current=e("Session CVD (15-bar change)"), check="sign of the 15-bar change vs real CVD", change=f"{FP} as a panel-only series", new=pc(ch[("Session CVD (15-bar change)", "delta from footprint")]["new_error"]) + " · 15 s: " + pc(ch[("Session CVD (15-bar change)", "delta from 15 s intrabars")]["new_error"]),
      shows="same values in real contracts", export="N if panel-only (CVD is not plotted; 'CVD absorbed' export reads the engine CVD)", book="N (TV footprint)"),
 dict(row="Aggression", current="8 bars " + e("Aggression 8 bars") + " · 15 bars " + e("Aggression 15 bars"), check="owner side (60% rule) vs the same rule on real delta",
      change="window 5 bars (panel calibration)", new=e("Aggression 5 bars"), shows="'buyers 3/5' style", export="N (panel window; 'Sent aggression' export uses the 30-min engine window)", book="N"),
 dict(row="Effort → result", current=e("Effort → result: absorbing"), check="'absorbing' vs real 30-bar delta on the absorbed side", change=f"{FP}",
      new=pc(ch[("Effort → result: absorbing", "delta from footprint")]["new_error"]) + f' (n {ch[("Effort → result: absorbing", "delta from footprint")]["n"]}) · 15 s: ' + pc(ch[("Effort → result: absorbing", "delta from 15 s intrabars")]["new_error"]),
      shows="'absorbing' fires ~5× more often on real delta", export="Y ('Sent effort code') → add a new plot", book="N (TV footprint)"),
 dict(row="Conviction slow / fast", current="slow " + e("Conviction slow (30m)") + " · fast " + e("Conviction fast (15m)"), check="side vs real delta over the next 30 / 15 bars",
      change="footprint delta, or 'side only when both votes agree'", new=f'footprint {pc(ch[("Conviction slow (30m)", "delta from footprint")]["new_error"])} / {pc(ch[("Conviction fast (15m)", "delta from footprint")]["new_error"])} · both agree {pc(ch[("Conviction slow (30m)", BA)]["new_error"])} / {pc(ch[("Conviction fast (15m)", BA)]["new_error"])}',
      shows="no fix: ≈ coin flip on forward flow either way", export="N (panel); 'Sent conviction' export unchanged", book="N"),
 dict(row="Peers", current="not testable here", check="needs ES1! / VIX (not in the bucket)", change="–", new="–", shows="unchanged", export="N", book="–"),
]
dump(T, f"{OUT}/q6_panel_table.csv")
I = [dict(row=t["row"], current_error=t["current"], proposed_change=t["change"], new_error=t["new"], touches_export_plot=t["export"], needs_book=t["book"]) for t in T]
dump(I, f"{OUT}/step5_integration.csv")
for t in I: print(" | ".join(str(t[c]) for c in t))
