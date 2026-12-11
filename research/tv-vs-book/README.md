# TradingView readings vs the real NQ book

Scripts only. No market data is stored here (the data licence is personal). All inputs are read from R2 (read-only) into a local folder.

| Step | Script | What it does |
|---|---|---|
| 0 | `dec.ts` | Decode `trades/` and `ohlcv-1m/` (DBN zstd) to CSV for the front instrument (needs `orderflow-platform`) |
| 0 | `pilot.ts` | Rebuild the full order book from `mbo/` with the repo's `OrderBook`; levels within ±20 pts of mid, 1 snapshot/s |
| 0 | `pilot_walls.py` | Full-depth walls: size ≥ p99 of the last 30 min in the band, held ≥ 30 s, seen the whole time; endings eaten / pulled / mixed |
| 1 | `tv_port.py` | Port of Flow Bubbles P10.4 (bubbles, latest-bubble status, P6/P12, aggression 8, session CVD, effort → result, conviction, trend 15, state) and Walls v1.0, per closed 1m bar |
| 1 | `parity.py` | 20 random bars with the values TradingView shows, for a manual parity check |
| 2 | `book_labels.py` | Real-book labels at each TV event (resting size, pulled vs traded, icebergs / absorption, imbalance, full-depth walls) |
| 3–4 | `analyze.py` | TV vs book hit rates, and edge vs random bars / levels; day-block bootstrap, halves, Benjamini–Hochberg |
| out | `chart.py`, `png.js` | Forest chart (SVG → PNG with Playwright) |

Run order (raw = folder with `bars_<d>.csv`, `trades_<d>.csv`, `ev_<d>.json`, `mbo/<d>/`; pilot = depth and wall output):

```bash
node --experimental-strip-types pilot.ts raw/mbo/<d> pilot/depth_<d>.txt
python3 pilot_walls.py pilot/depth_<d>.txt raw/trades_<d>.csv pilot/walls_<d>.json
python3 tv_port.py raw out
python3 book_labels.py raw pilot out
python3 analyze.py raw pilot out
python3 parity.py out 2026-12-09
python3 chart.py out/results.json out/chart.svg && node png.js out/chart.svg out/chart.png
```
