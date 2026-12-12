# TV fixes diagnosis (P10.4 + Walls v1.0 vs the real book)

These scripts use the real order book and trades (NQ, Dec 1–10) as ground truth, to find when the TradingView readings are wrong and which conditions would fix them. No raw data is kept here. This folder holds only the scripts and two summary tables.

- `common.py`: loaders, the bubble rule, the panel rows recomputed for any delta source, the day-block bootstrap and Benjamini–Hochberg (BH) correction.
- `diag.py`: Step 0 (delta source), Steps 1–4, the Q6 panel rows, Phase 1 checks and the proposed changes. Run it as `python3 -I diag.py <raw> <pilot> <tvb_out> <out>`. It needs the `research/tv-vs-book` outputs.
- `chart.py`: the chart of error rate by condition.
- `assemble.py`: builds `q6_panel_table.csv` and `step5_integration.csv`.

Caveats:
- There is no hold-out, because Dec 11 was incomplete. Validation is leave-one-day-out only.
- Footprint fixes show 0% error by construction.
- The body-size thresholds were picked in-sample.
- Peers were not rebuilt.
