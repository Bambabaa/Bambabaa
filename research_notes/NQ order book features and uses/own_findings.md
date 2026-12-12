# Our own findings: NQ MBO data, Dec 1-11 2026 (CME Globex, front month, sessions 23:00-22:00 UTC)

All results are descriptive. Validation: leave-one-day-out CV on Dec 1-10; Dec 11 held out and scored once.

## Wall study (resting levels >= rolling 99th-percentile size, living >= 30 s)

About 1,100-1,250 walls per day; 9,839 over 9 days.

How walls end:
- left the ±20-pt view (price moved away): about 42%
- pulled (cancelled, <20% traded): about 37%
- eaten (>=50% traded): about 20%

Median wall life is about 48 s and median size about 12 contracts. Median distance from mid is about 15.75 pts; only 2.8% sit within 2.5 pts of the mid.

"Wall test" readings from a chart-only indicator found no real resting wall 82% of the time.

Model results (AUC from CV / hold-out):

| Question | AUC | Main driver |
|---|---|---|
| Eaten vs pulled | 0.82 / 0.81 | Wall size relative to recent walls (eaten 13% at threshold size, 61% at >=1.8x) |
| Price moves away first | 0.76 / 0.75 | Distance to mid (13% near, 71% far) |
| Lives >60 s more | 0.68 / 0.66 (weak) | Busy 5-min volume (27% quiet, 11% busy) |

Other drivers of eaten vs pulled:
- Price speed toward the wall: 24% eaten when price drifts away, 61% when it moves fast toward it.
- Large size resting between price and the wall shields it: 55% eaten when that gap is thin, 27% when thick.
- Walls at round prices (every 5 pts) are pulled more: 30% eaten vs 39% elsewhere.
- Repeat walls at the same price are pulled more.

Book-only features add about 0.09 AUC over chart-computable features for eaten vs pulled.

## Delta estimate vs real aggressor

The 1-minute candle close-location delta estimate gets the bar's real aggressor side wrong 32% of the time. It is worst on slow bars (<0.3 ticks/s: about 50% wrong) and best on fast bars (21% wrong). Using 15-s intrabars gives no gain. A footprint (real aggressor) delta removes this error by construction.

## Book-only predictability (1-s snapshots, sampled every 10 s, about 44k training samples)

Next-trade side (who trades more volume over the next h seconds), AUC:

| Horizon | All book components |
|---|---|
| 1 s | 0.545 |
| 5 s | 0.557 |
| 30 s | 0.567 |
| 60 s | 0.567 |
| 300 s | 0.562 |

On hold-out Dec 11 the range is 0.53-0.56.

By component:
- Queue imbalance (1-20 ticks) and the volume grid (±20 ticks) each reach about 0.56 alone at 30-60 s.
- Order-flow imbalance, depth change and executions fade after about 5 s.
- More resting bid depth is followed by more SELL aggression, and vice versa: aggressors trade into the side where liquidity rests.

Mid-price direction:
- 0.523 AUC at 1 s, where best-level imbalance points to the next tick and last second's order-flow imbalance slightly reverses.
- About 0.50 (nothing) from 30 s on.

Brier skill is <=0.02 throughout. The effects are real but weak.

## Comparison with Lucchese, Pakkanen and Veraart 2023 (arXiv 2211.13777, Nasdaq stocks)

That paper finds predictability up to roughly 50-300 book events (ms to about 0.5 s). On NQ at >=1 s, mid-direction predictability is essentially gone, consistent with fast decay.

## Caveats

- Thin data: 9 days in one December week.
- NQ only (no MNQ data).
- 1-s snapshots, so sub-second effects are not seen.
- Labels come from our own rules.
