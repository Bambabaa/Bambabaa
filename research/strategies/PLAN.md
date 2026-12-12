# NQ order-flow strategy research plan

**Status:** research only. None of these strategies has been shown to be profitable. Every expectation below is a **hypothesis** unless it is marked **[measured]**, in which case it comes from a real run on the 9-day sample described in §0.

---

## 0. Assumptions

These were settled without asking; the reasons are given.

| # | Assumption | Why |
|---|---|---|
| A1 | **Data available:** `glbx.mdp3/NQ.c.0/` in R2, 9 complete sessions from Dec 1 to Dec 11 2026, with these types:<br>• `mbo/` (92 × 15-min `.dbn.zst` files per day, about 0.8 GB per day)<br>• `trades/` (aggressor side B/A/N)<br>• `ohlcv-1m/`<br>• `footprint-1m/` (v2 JSON)<br>• `events/` (v3 JSON) | Listed read-only from R2 |
| A2 | **"Events" are microstructure detections, not an economic calendar.** Per day, e.g. Dec 2: 823 native iceberg detected/ended pairs, 106 synthetic iceberg pairs and 19 absorption-ended events. Fields include `kind`, `label` (observed or inferred), `phase`, `tMs`, `startMs`, `side`, `ticks`, `volume`, `refills`, `shown`, `remaining` and `threshold`. | Inspected `events/<d>.v3.json` |
| A3 | **Front month only**, instrument 261401. NQ only; no MNQ, ES or VIX data. | Bucket contents |
| A4 | **Timestamps are UTC nanoseconds** (`ts_recv`), stored as ms in the CSVs. A session runs 17:00–16:00 CT (23:00–22:00 UTC in December). RTH (regular trading hours) is 08:30–15:00 CT. CT is computed with `zoneinfo`, so daylight saving is handled. | Exchange convention |
| A5 | **Costs:** $4.50 per contract round trip (commission plus exchange fees, a retail estimate); 1 tick of slippage on each market order; 50 ms latency; 1 contract. | Configurable in `config/default.json` |
| A6 | **The framework is this repo's research layout:** Python with numpy, plus the TypeScript decoders and `OrderBook` in `orderflow-platform`. The production book rebuild stays in TypeScript, and the Python `OrderBook` is the tested reference. | The existing code |
| A7 | **No raw data in git.** Scripts read a local raw directory; only code and summaries are committed. | Data licence |

**Clarifying questions:** none were needed for the architecture. Open data questions are in §6.

---

## 1. Strategy catalogue

### Notation used in the formulas

| Symbol | Meaning |
|---|---|
| `sv(t)` | signed aggressor volume in second t (buy is +, sell is −) |
| `V(t)` | volume in second t |
| `D_W` | `Σ sv` over the last W seconds |
| `CVD` | session cumulative delta |
| `B_k`, `A_k` | resting size at the k-th tick from the best bid/ask |
| `I_k` | `(ΣB_1..k − ΣA_1..k) / (ΣB + ΣA)` |
| `OFI` | Cont–Kukanov–Stoikov order-flow imbalance at the best bid and offer |
| `μp` | microprice: `(bid·A_1 + ask·B_1) / (A_1 + B_1)` |
| `z(x)` | `(x − mean) / sd` over the previous L seconds, with no overlap with the current window |
| `px` | last trade price |

### Column definitions
- **Freq** is the hypothesised number of trades per RTH day.
- **Diff** is backtest difficulty, from 1 (easy) to 5 (hard).
- **Feas** is retail feasibility, from 1 (not feasible) to 5 (easy).
- **Default exits:** each block lists only its strategy-specific parameters. All use 1 contract, a hard stop, a time stop, and flat 5 minutes before 15:00 CT.

### A. Order flow (trades with aggressor side)

**S01 Delta burst continuation** (reference template; code in `strats/s01_delta_burst.py`)

| Field | Detail |
|---|---|
| Thesis | A burst of one-sided aggression that also moves price comes from a forced or informed participant (a stop cascade or inventory liquidation). The other side is passive liquidity that gets run over. |
| Data | Trades |
| Signal | Long when all hold:<br>• `z(D_W) ≥ 3.0` (W = 10 s, L = 1,800 s)<br>• `px − px(t−W) ≥ 2` ticks<br>• trades in the window ≥ 20<br>Short is the mirror image. |
| Entry, stop, target, hold | Market order. Stop 8 ticks, target 8 ticks, maximum hold 60 s. |
| Frequency, columns | About 55 a day **[measured]**. Columns: `ts`, `px`, `size`, `side`. |
| Risks | Slippage on the burst; entering late after the impulse |
| Diff / Feas | 2 / 4 |

**[measured, 9 days]**
- Gross −2.33 ticks per trade; net −$16.1 per trade (n = 527).
- Walk-forward net −$16.5 per trade (n = 325, 6 test days).
- Direction vs random entry direction: shuffle p = 0.24, so no directional skill.

**S02 Delta exhaustion fade**

| Field | Detail |
|---|---|
| Thesis | At the end of a one-sided run, aggressors run out (late chasers). The other side is responsive passive traders who absorb. |
| Data | Trades |
| Signal | Over the last 120 s, the price change is ≥ 12 ticks and `z(D_120) ≥ 2.5`. Then over the last 15 s, `|D_15|` is < 30% of its 120-s average rate while price makes no new high. Short on that. |
| Entry, stop, target, hold | Market. Stop 1 tick beyond the run extreme. Target: 50% retrace of the run. Maximum hold 5 min. |
| Frequency, columns | 2–6 a day. Trades columns. |
| Risks | Catching a trend leg; few events |
| Diff / Feas | 2 / 4 |

**S03 CVD–price divergence**

| Field | Detail |
|---|---|
| Thesis | Price makes a new swing high while CVD makes a lower high: passive sellers absorb the buying. |
| Data | Trades and bars |
| Signal | Swing pivots use 5 bars on each side, confirmed only after 5 bars. Divergence: `px_high2 > px_high1` and `CVD_high2 < CVD_high1 − 0.5·sd(ΔCVD_5m)`. |
| Entry, stop, target, hold | Market on the next bar after confirmation. Stop above the high plus 2 ticks. Target at the prior pivot low. Maximum hold 30 min. |
| Frequency, columns | 1–4 a day. Bars plus per-bar delta. |
| Risks | Pivot confirmation lag; easy to see divergences that later fail |
| Diff / Feas | 2 / 5 |

**S04 Absorption at extreme**

| Field | Detail |
|---|---|
| Thesis | Heavy aggression into a price that does not give way means a large passive participant is defending it. The aggressors are on the other side. |
| Data | Trades plus MBO (optional) |
| Signal | At price p over the last 30 s: aggressor volume ≥ 3× the median 30-s volume at a single price, and price has not traded through p by more than 1 tick. With MBO, also require the resting queue at p to be refilled at least twice. |
| Entry, stop, target, hold | Market away from p. Stop 2 ticks through p. Target 8 ticks. Maximum hold 3 min. |
| Frequency, columns | 3–10 a day. Trades, plus MBO adds/fills at p. |
| Risks | Absorption gives way when the absorber is done |
| Diff / Feas | 3 / 3 |

**S05 Stacked imbalance continuation**

| Field | Detail |
|---|---|
| Thesis | Three or more consecutive diagonal 3:1 buy imbalances in a bar show initiative buyers lifting several levels, with responsive sellers overwhelmed. |
| Data | Trades (footprint) |
| Signal | `fp_stats(bar).stacked_buy ≥ 3`, with each imbalance cell ≥ 5 contracts, on a completed 1-minute bar. |
| Entry, stop, target, hold | Limit order at the lowest imbalance price during the next 2 bars. Stop 2 ticks below the stack. Target: the bar high plus the stack height. Maximum hold 10 min. |
| Frequency, columns | 2–8 a day. Footprint cells. |
| Risks | Limit not filled (selection bias); thresholds are platform settings |
| Diff / Feas | 2 / 5 |

**S06 Initiative vs responsive at value edges**

| Field | Detail |
|---|---|
| Thesis | Breaking above the prior session's value-area high with positive delta is initiative activity; failing back inside with negative delta is responsive. |
| Data | Trades and bars |
| Signal | Take the prior RTH value area (70% of volume around the POC). Initiative: a 5-minute close above VAH with `D_5m > 0` and `z(V_5m) ≥ 1`. Responsive: a re-entry below VAH within 15 min with `D_5m < 0`. |
| Entry, stop, target, hold | Initiative: market, target 1× the value-area width. Responsive: market toward the POC. Stop at VAH ± 6 ticks. Hold up to 60 min. |
| Frequency, columns | 0–2 a day. Bars and trades. |
| Risks | Few events; regime-dependent |
| Diff / Feas | 2 / 5 |

**S07 Block / sweep follow**

| Field | Detail |
|---|---|
| Thesis | One aggressive order that sweeps 3 or more price levels within 100 ms is urgency. The other side is resting liquidity. |
| Data | Trades (raw, not re-aggregated) plus MBO for the clean version |
| Signal | Re-aggregate prints that share the same `ts_event` and aggressor side into one order (split-print reconstruction). A sweep is total size ≥ 99th percentile of the last 30 min and ≥ 3 levels crossed. |
| Entry, stop, target, hold | Market in the sweep direction within 1 s. Stop 6 ticks. Target 6 ticks. Maximum hold 30 s. |
| Frequency, columns | 5–20 a day. `ts_event`, `sequence`, trades. |
| Risks | Latency (HFT reacts in microseconds); crowded |
| Diff / Feas | 3 / 2 |

### B. Footprint and auction

**S08 POC migration**

| Field | Detail |
|---|---|
| Thesis | When the volume point of control (POC) of 3 consecutive 5-minute bars climbs, value is accepted higher. |
| Data | Footprint |
| Signal | `POC_t > POC_{t−1} > POC_{t−2}` with every step ≥ 2 ticks, and the sum of their deltas > 0. |
| Entry, stop, target, hold | Limit at the latest POC. Stop 2 ticks below `POC_{t−2}`. Maximum hold 30 min (exit on a time stop or a POC reversal). |
| Frequency, columns | 1–5 a day. Footprint. |
| Risks | Lag |
| Diff / Feas | 2 / 5 |

**S09 Unfinished auction revisit**

| Field | Detail |
|---|---|
| Thesis | A bar high where both bid and ask traded is an unfinished auction, which tends to be revisited (a hypothesis to test). |
| Data | Footprint |
| Signal | `unfinished_high` on a 5-minute or 30-minute bar, and price is now 8 or more ticks below that high. |
| Entry, stop, target, hold | Market toward the high, with the target at the high. Stop 8 ticks. Maximum hold 60 min. |
| Frequency, columns | 2–6 a day. Footprint. |
| Risks | The "revisit" may just be the base rate of price wandering; test against a random-level control |
| Diff / Feas | 2 / 5 |

**S10 Volume node reaction (HVN/LVN)**

| Field | Detail |
|---|---|
| Thesis | Price slows at high-volume nodes and travels quickly through low-volume nodes. |
| Data | Trades (profile) |
| Signal | Build a rolling 5-session profile and find its nodes (local maxima or minima of the smoothed profile). When price enters an LVN with `z(speed) ≥ 1`, trade in the direction of travel until the next HVN. |
| Entry, stop, target, hold | Market. Target: the next HVN. Stop 6 ticks. Maximum hold 15 min. |
| Frequency, columns | 1–4 a day. Trades. |
| Risks | Needs more history than 9 days for a stable profile |
| Diff / Feas | 3 / 4 |

**S11 VWAP interaction with delta confirmation**

| Field | Detail |
|---|---|
| Thesis | A first pullback to session VWAP (volume-weighted average price) during a trend, met by delta flipping in the trend direction, means the dip is being bought. |
| Data | Trades |
| Signal | Trend: `px > VWAP` for 30 of the last 30 minutes. Then price touches VWAP ± 2 ticks and `D_60s` flips positive. |
| Entry, stop, target, hold | Market. Stop 8 ticks below VWAP. Target at the session high. Maximum hold 45 min. |
| Frequency, columns | 0–3 a day. Trades. |
| Risks | Regime-dependent; widely crowded |
| Diff / Feas | 1 / 5 |

### C. MBO / order book

**S12 Queue imbalance plus microprice (passive skew)**

| Field | Detail |
|---|---|
| Thesis | When `I_1 > 0.6`, the next mid move tends to be up **[measured: weak, AUC 0.52 at 1 s]**. Rather than taking, a passive bid gets filled less often when the move goes against it, i.e. less adverse selection. |
| Data | MBO |
| Signal | Join the bid when `I_1 ≥ 0.6` and `μp − mid ≥ 0.1` tick. Cancel when `I_1 < 0.3`. |
| Entry, stop, target, hold | Passive limit. Exit passively at +1 tick, or at market after 10 s or at −2 ticks. |
| Frequency, columns | 100+ a day. MBO book state per event. |
| Risks | **Queue priority is decisive**: needs the queue-position model; latency |
| Diff / Feas | 5 / 1 |

**S13 Liquidity pulling / spoof-pull detector (fade the fake wall)**

| Field | Detail |
|---|---|
| Thesis | A large resting wall that is cancelled as price approaches was not real. The participant who placed it wanted price to move the other way; trade the side the wall pretended to block. |
| Data | MBO |
| Signal | Wall: size ≥ 99th percentile of recent levels and age ≥ 30 s. Pull: ≥ 80% of its size is cancelled with no trades while price is within 4 ticks and moving toward it. **[measured]** In our data, "pulled vs eaten" is predictable at AUC 0.81, and 37% of walls are pulled. |
| Entry, stop, target, hold | Market in the direction of approach within 1 s of the pull. Stop 6 ticks. Target 10 ticks. Maximum hold 2 min. |
| Frequency, columns | 5–20 a day. MBO add/cancel by order id. |
| Risks | Latency (the pull is visible to everyone); legal context of spoofing, though trading on it is fine |
| Diff / Feas | 4 / 2 |

**S14 Wall-eaten breakout**

| Field | Detail |
|---|---|
| Thesis | When a real wall is consumed by aggressors (not pulled), the defender has been overwhelmed. |
| Data | MBO plus trades |
| Signal | Same wall definition as S13. Eaten: traded volume at the wall price is ≥ 50% of the size that vanished in 10 s, and price trades 1 tick through. |
| Entry, stop, target, hold | Market through the wall price. Stop 4 ticks back inside. Target 12 ticks. Maximum hold 3 min. |
| Frequency, columns | 3–10 a day. MBO plus trades. |
| Risks | Many walls end "left behind" (42%), so few events |
| Diff / Feas | 4 / 3 |

**S15 Queue depletion race**

| Field | Detail |
|---|---|
| Thesis | When the best-ask queue drains fast (fills plus cancels) and no adds replenish it, the next tick is likely up. |
| Data | MBO |
| Signal | `depletion_rate = (fills + cancels at the ask over 2 s) / A_1(t−2s)` ≥ 0.7, with the add rate at the ask below 0.2× its median. |
| Entry, stop, target, hold | Market buy. Exit +2 ticks, −2 ticks, or after 5 s. |
| Frequency, columns | 50+ a day. MBO. |
| Risks | Sub-second effect; latency kills it at retail speeds |
| Diff / Feas | 5 / 1 |

**S16 Iceberg defence**

| Field | Detail |
|---|---|
| Thesis | Repeated refills at one price are a hidden large order defending it. |
| Data | Events (native/synthetic icebergs) and MBO |
| Signal | An iceberg event with `refills ≥ 5`, `volume ≥ 50` and price within 2 ticks. |
| Entry, stop, target, hold | Limit 1 tick in front of the iceberg. Stop 2 ticks through. Target 8 ticks. Exit when an `ended` event arrives. |
| Frequency, columns | 5–15 a day. Event fields. |
| Risks | Detector false positives; HFT mimicry; native icebergs are rare in size |
| Diff / Feas | 3 / 3 |

**S17 Add/cancel rate regime**

| Field | Detail |
|---|---|
| Thesis | A high cancel-to-add ratio means fragile, flickering liquidity, so moves extend further. Use it as a **regime filter**, not as a standalone signal. |
| Data | MBO |
| Signal | `CAR = cancels / adds` over 30 s within ±10 ticks, with `z(CAR) ≥ 1.5` marking a fragile regime. |
| Use | Gates S01, S07 and S14: trade only in the fragile regime. Gates S12: off in the fragile regime. |
| Frequency, columns | A filter. MBO. |
| Risks | — |
| Diff / Feas | 3 / 3 |

**S18 Depth-weighted pressure (slow book)**

| Field | Detail |
|---|---|
| Thesis | **[measured]** Heavy resting bid depth within 20 ticks is followed by more *selling* over the next 30–60 s: aggressors trade into liquidity (AUC 0.56). |
| Data | MBO (1-s snapshots suffice) |
| Signal | `I_20 ≥ +0.4` gives an expected sell-aggressor tilt. |
| Use | **Context only.** This tells who trades next, not where price goes; mid-direction AUC is about 0.50 **[measured]**. A tradeable version is unlikely. |
| Frequency, columns | — Book snapshots. |
| Risks | — |
| Diff / Feas | 2 / 3 |

### D. Events

**S19 Absorption-event continuation or fade**

| Field | Detail |
|---|---|
| Thesis | `absorption` "ended" events (`volume ≥ threshold` at a price): test both branches. A hold suggests a fade of the aggressors; a break suggests continuation. |
| Data | Events plus trades |
| Signal | At an event's `tMs`, take its `side` and `ticks`. If price trades 2 ticks through within 60 s, follow the break; otherwise fade it. |
| Entry, stop, target, hold | Market. Stop 4 ticks. Target 8 ticks. Maximum hold 5 min. |
| Frequency, columns | About 19 a day (the Dec 2 count). Event fields. |
| Risks | Few events; detector-defined |
| Diff / Feas | 2 / 3 |

**S20 Macro release reaction**

| Field | Detail |
|---|---|
| Thesis | Order-flow imbalance in the first 5 s after CPI/NFP/FOMC tells you whether the move continues. |
| Data | Needs a calendar that **is not in Events today** (see §6) |
| Signal | `D_5s` after the release plus whether the book was refilled |
| Entry, stop, target, hold | — |
| Frequency, columns | About 2 a month |
| Risks | — |
| Diff / Feas | 3 / 2 |
| Status | **Blocked on data.** It needs at least 2 years of releases to say anything. |

### E. Bars-only baselines (benchmarks every strategy must beat)

| Code | Name | Data | Rule | Frequency | Diff / Feas |
|---|---|---|---|---|---|
| B1 | Random entry | Bars | Same times and exits as the tested strategy, random direction (the shuffle test) | — | 1 / 5 |
| B2 | Opening-range breakout | Bars | 08:30–08:45 CT range. Market on a 1-minute close outside it. Stop at the other side. Exit at 15:00. | ≤ 1 | 1 / 5 |
| B3 | 5-minute momentum | Bars | The sign of the last 15-minute return, held for 15 minutes. Stop 12 ticks. | About 20 | 1 / 5 |
| B4 | Mean reversion to VWAP | Bars | `|px − VWAP| ≥ 2 sd` of the 1-minute residual. Fade to VWAP. | 2–6 | 1 / 5 |

### F. Hybrids and regime filters

| Code | Hybrid | Components | Diff / Feas |
|---|---|---|---|
| H1 | S01 gated by S17 (fragile regime) and by absence of a real wall ahead (S13/S14 model probability below 0.3) | Trades + MBO | 4 / 3 |
| H2 | S04 absorption confirmed by S16 iceberg event and refill count | Trades + Events + MBO | 3 / 3 |
| H3 | S03 divergence plus S08 POC failure | Trades + footprint | 2 / 5 |
| R1 | Volatility regime: `range300` tercile; run mean-reversion strategies in the low tercile and momentum in the high | Bars | 1 / 5 |

---

## 2. Implementation plan (shared; each strategy's specifics follow in the table)

### 2.1 Data pipeline
- **Load**
  - Pull from R2 read-only. Decode `.dbn.zst` with the existing TS decoders (`tools/dec.ts`, `pilot.ts`).
  - Trades become CSV `ts_ms, price_ticks, size, side`.
  - 1-minute bars become CSV.
  - MBO becomes either 1-second depth snapshots (`depth_<d>.txt`) or an event-level Parquet file, partitioned `day=/hour=`, with columns `ts_recv, ts_event, sequence, action, side, price_ticks, size, order_id, flags`.
- **Clean**
  - Front month only (filter by instrument id).
  - Stable-sort by `(ts_recv, sequence)`.
  - Drop trades whose side is 'N' from delta, but keep them in volume.
  - Check that the book is never crossed (`OrderBook.check`).
- **Align**
  - Keep everything in UTC ms internally, on a 1-second master clock built with forward-fill.
  - Derive the CT clock with `zoneinfo`, never with a hard-coded −6 hours.
  - Bars are labelled by their open time, so a bar is usable only after it closes (open + 60 s).
- **Sessions**
  - The Globex session runs 17:00–16:00 CT; daily data files are keyed by CT trade date.
  - RTH is 08:30–15:00 CT.
  - The first hour of Globex and the 15:00–16:00 window are excluded by default, because both have different liquidity.
- **Large MBO**
  - Process each day as 92 chunks of 15 minutes, carrying book state across chunks. Peak memory is about 500 MB in TS **[measured]**.
  - Write features, not raw book state, per second or per event.
  - Use Parquet with zstd, or the existing text snapshots for prototypes.

### 2.2 Feature engineering

| Feature | Definition | Source | Method |
|---|---|---|---|
| `sv, V, NT` | Signed volume, volume and trade count per second | Trades | `np.bincount` (see `of/data.per_second`) |
| `D_W, CVD` | Windowed and session-cumulative delta | Trades | Cumulative sums |
| `z(x)` | Past-only z-score | Any | Rolling sums, shifted by the window so they don't overlap it |
| Footprint cells, POC, imbalance, unfinished auction | Bid and ask volume by price per bar | Trades | `of/bars.footprint`, `fp_stats` |
| Value area, VWAP, profile nodes | Standard definitions | Trades | Session accumulation |
| `B_k, A_k, I_k, μp, spread` | Book state | MBO | `OrderBook.depth`, at each event or second |
| `OFI_1` | Cont–Kukanov–Stoikov e_n summed over the window | MBO best levels | Per event |
| Add, cancel and fill rates per side and band; `CAR` | Event counts | MBO | Count actions by side within ±k ticks |
| Queue ahead of our order | Sum of the sizes of orders ahead in the FIFO queue | MBO | `OrderBook.queue_ahead` |
| Wall lifecycle (birth, size vs p99, outcome) | As in `research/wall-model` | MBO + trades | `pilot_walls.py` |
| Iceberg and absorption flags | Vendor events | Events | Join on `tMs`, ticks and side |
| Split-print re-aggregation | Prints sharing `ts_event` and side form one order | Trades (raw) | Group-by |

**MBO reconstruction logic** (`of/book.py`, with the TS equivalent in production):
- State per `order_id` is side, price and size.
- **A** (add) appends the order to the FIFO queue at its price.
- **C** (cancel) removes it, partially or fully.
- **M** (modify): a price change or size increase means remove and re-add, so the order loses priority. A size decrease reduces it in place and keeps priority.
- **F** (fill) reduces size.
- **T** (trade print) does not change the book.
- **R** (clear) resets it.
- Invariants: the book is never crossed; each level's size equals the sum of its orders; there are no duplicate ids.

### 2.3 Signal module (interface)

```python
# strats/sNN_name.py
def features(tr: Trades, s0: int, n: int, p: dict, book=None, events=None) -> dict[str, np.ndarray]
def signals(tr: Trades, p: dict, ex: dict, book=None, events=None) -> list[tuple[int, int]]   # (t_ms, side ±1), time ordered
```
- Parameters live under the strategy's key in `config/default.json`, and the walk-forward grid lives under `walk_forward.grid`.
- A signal at second t may use only data with a timestamp at or before the end of second t.

### 2.4 Backtest design
- **Event-driven on the trade tape** (`of/backtest.run`), not vectorised.
  - Exits are path-dependent (stop, target, time), and passive fills depend on the trade sequence.
  - Daily risk and cooldown rules need state.
  - Vectorised code is used only for features.
- **Fill model**
  - Market orders fill at the first trade after `t_sig + latency` (50 ms), plus or minus 1 tick of slippage.
  - Passive limit orders, for targets and S05/S12/S16 entries, fill **only when price trades through by 1 tick or more**. That is conservative: it assumes we're last in the queue.
  - Stage 3 replaces this with an MBO queue model: the order fills when the cumulative fills at its price exceed `queue_ahead` at the moment it was placed.
  - Stops are market orders, triggered by the first trade at or through the stop level.
- **Costs**
  - Tick 0.25 = $5. Commission and fees are $4.50 round trip (configurable).
  - Run sensitivity at 0, 1 and 2 ticks of slippage.
- **Sizing and risk**
  - 1 contract, at most 1 position.
  - Daily loss limit $1,000, a cooldown after each exit, and flat 5 minutes before the RTH close.

### 2.5 Validation
- **Walk-forward by day**
  - An expanding window with at least 3 training days. Pick parameters on past days only, then trade the next day once.
  - Implemented in `run_s01.py`.
- **Shuffle tests**
  - **Sign shuffle:** the same entry times with random direction (implemented). This separates direction skill from the cost of trading.
  - **Time shuffle:** the same directions at random times within the session. Not yet implemented.
- **Minimum trades**
  - At least 30 trades in training to select a parameter set.
  - At least 100 out-of-sample trades before any statement is made.
  - Fewer than 10 per group is not reported.
- **Parameter sensitivity**
  - Report the whole grid. A result counts only if its neighbouring grid points have the same sign.
- **What 9 days can prove**
  - With about 50 trades a day and per-trade standard deviation around 8 ticks, the standard error over 450 trades is about 0.4 ticks.
  - That's enough to reject large edges or large losses (S01: −2.3 ± 0.4 ticks).
  - It is not enough to confirm an edge of about 0.5 tick, and nothing about other regimes.
  - Strategies with 0–5 trades a day (S03, S06, S09, S11, S19, S20) **cannot be evaluated on 9 days**. They need months of data.

### 2.6 Bias controls
- **Look-ahead**
  - Signals use end-of-second times.
  - Bars count only after they close.
  - Swing pivots count only once confirmed.
  - Z-scores use past-only, non-overlapping windows.
  - A unit test (`test_signal_uses_no_future`) checks that truncating future data doesn't change earlier signals.
- **Aggressor side**
  - Use exchange aggressor flags only. Never the candle close-location estimate, which is wrong on 32% of bars **[measured]**.
  - Trades with no side are excluded from delta.
  - Split prints are re-aggregated before any "big trade" logic.
- **Overfitting**
  - Small grids, set before seeing results.
  - Walk-forward selection only.
  - Thresholds are frozen before each hold-out day is scored.
  - `holdout_log.csv` records the date, strategy, config hash and result.
- **Data snooping across strategies**
  - Every strategy, variant and grid point tested counts in one family.
  - Report shuffle p-values corrected for false discovery (Benjamini–Hochberg, `of/validate.bh`) across all strategies.
  - Report how many strategies were tried, including failures such as S01.

### 2.7 Metrics and reporting
- `of/metrics.summary` reports:
  - number of trades;
  - gross expectancy in ticks;
  - net expectancy in $;
  - win rate and profit factor;
  - net P&L and maximum drawdown;
  - annualised daily Sharpe, flagged as meaningless with fewer than 60 days;
  - trades per day.
- `per_day` gives the per-day breakdown, and exit reasons are counted.
- Always shown alongside: the B1 random-direction baseline and a cost-free variant.

### 2.8 Code layout (matches this repo)

```
research/strategies/
  config/default.json         instrument, sessions, execution, per-strategy params, walk-forward grid
  of/data.py                  loaders, CT/RTH session logic, per-second clock
  of/book.py                  MBO OrderBook (reference)
  of/bars.py                  bars + footprint from trades, footprint stats
  of/backtest.py              event-driven engine and fill model
  of/metrics.py  of/validate.py
  strats/s01_delta_burst.py   reference strategy (template for S02–S19)
  run_s01.py                  fixed + walk-forward + sign-shuffle runner
  tests/                      unit tests + real-data sanity checks (OF_RAW=<dir>)
orderflow-platform (TS)       MBO decode + production OrderBook + feature export (Stage 1)
```

### 2.9 Tests (implemented: 28 pass)
- **Book** (`tests/test_book.py`): add, cancel and fill levels; modify priority rules (size down keeps priority, size up or price change loses it); trade prints; clear; crossed-book and duplicate-add detection.
- **Footprint and signal** (`tests/test_footprint_signal.py`): bars and footprint aggregation; stacked imbalance; fill model (latency, slippage, target needing a trade-through, stop, time exit); no look-ahead.
- **Real data** (`tests/test_real_data.py`, needs `OF_RAW`):
  - 1-minute bars rebuilt from trades match vendor `ohlcv-1m` on ≥ 99% of bars for all 9 days **[measured: pass]**.
  - Fewer than 2% of trades lack an aggressor side, and timestamps never go backwards **[pass]**.
- **To add:**
  - The Python and TS `OrderBook` must agree on one day's MBO: identical top 10 levels every second.
  - A queue-model fill test.

### 2.10 Path to production
- **All strategies are research-only until they pass §2.5 on at least 60 out-of-sample days.**
- **Data:**
  - Live MBO from Databento Live or a CME MDP 3.0 feed, through a broker API such as Rithmic or CQG.
  - Retail feeds often cap depth at 10 levels and may lack order ids. S12–S17 need true MBO.
- **Latency:**
  - S07, S12, S13 and S15 need sub-millisecond colocation to be realistic, so they're feasibility 1–2. Treat them as context features.
  - S01–S06, S08–S11, S14, S16 and S19 tolerate 50–500 ms.
- **Orders:**
  - Use bracket orders (OCO stop plus target), placed as exchange-native stop orders.
  - Use self-match prevention.
  - Throttle to stay within CME messaging-efficiency limits.
- **Monitoring:**
  - Compare live fills with model fills (slippage drift).
  - Feature drift (z-score distributions).
  - Daily reconciliation of the P&L.
- **Kill switches:**
  - The daily loss limit.
  - Flatten when the market-data feed goes stale (no update for more than 2 s) or the book is crossed.
  - A maximum order rate.
  - Flatten and stop if the broker connection is lost.

---

## 3. Per-strategy specifics

These are additions to §2. Effort is in person-days, after the shared components are built.

| Strategy | Pipeline / feature additions | Backtest specifics | Validation note | Effort |
|---|---|---|---|---|
| S01 | Done | Market in, bracket out | Done: negative, no skill | 0 |
| S02, S03 | Swing pivots with confirmation lag | Market | Too few events on 9 days | 1 each |
| S04 | Per-price 30-s volume; MBO refill counter (optional) | Market | Sign and time shuffles | 2 |
| S05, S08, S09 | 5-minute/30-minute footprint; fill-at-limit model | Limit entries | Selection bias of limit fills: report the fill rate | 2 |
| S06, S10, S11 | Value area, profile and VWAP library | Market | Needs months | 2 |
| S07 | Split-print re-aggregation (`ts_event` grouping) | Latency sensitivity at 0, 50, 250 ms | — | 2 |
| S12, S15 | Event-level MBO features; queue model | **Queue-position fill model is required** | Research-only | 5 |
| S13, S14 | Wall lifecycle (reuse `wall-model`), live pull and eaten flags | Market | AUC tests exist; now test P&L | 3 |
| S16, S19 | Events join | Market or limit | — | 1 each |
| S17, R1 | Regime features | Filters on other strategies | Count as extra tests in the multiple-comparison family | 1 each |
| B1–B4 | Bars | Market | Benchmarks | 1 total |

---

## 4. Roadmap

| Strategy | Data | Hold | Diff | Feas | 9-day sample adequate? |
|---|---|---|---|---|---|
| S01 Delta burst | Trades | ≤ 60 s | 2 | 4 | Yes, enough to reject (done) |
| S02 Exhaustion fade | Trades | ≤ 5 min | 2 | 4 | Thin |
| S03 CVD divergence | Trades, bars | ≤ 30 min | 2 | 5 | No |
| S04 Absorption | Trades, (MBO) | ≤ 3 min | 3 | 3 | Borderline |
| S05 Stacked imbalance | Footprint | ≤ 10 min | 2 | 5 | Borderline |
| S06 Initiative / responsive | Trades, bars | ≤ 60 min | 2 | 5 | No |
| S07 Sweep follow | Trades, MBO | ≤ 30 s | 3 | 2 | Yes |
| S08 POC migration | Footprint | ≤ 30 min | 2 | 5 | Thin |
| S09 Unfinished auction | Footprint | ≤ 60 min | 2 | 5 | Thin |
| S10 Volume nodes | Trades | ≤ 15 min | 3 | 4 | No (needs profile history) |
| S11 VWAP + delta | Trades | ≤ 45 min | 1 | 5 | No |
| S12 Queue imbalance passive | MBO | Seconds | 5 | 1 | Yes (many events), but the fill model dominates |
| S13 Pulled-wall fade | MBO | ≤ 2 min | 4 | 2 | Yes |
| S14 Wall-eaten breakout | MBO, trades | ≤ 3 min | 4 | 3 | Borderline |
| S15 Queue depletion | MBO | ≤ 5 s | 5 | 1 | Yes |
| S16 Iceberg defence | Events, MBO | ≤ 5 min | 3 | 3 | Borderline |
| S17 Cancel/add regime | MBO | Filter | 3 | 3 | — |
| S18 Depth pressure | MBO | Context | 2 | 3 | Measured (weak) |
| S19 Absorption event | Events | ≤ 5 min | 2 | 3 | Thin |
| S20 Macro release | Calendar (missing) | ≤ 15 min | 3 | 2 | No (blocked) |
| B1–B4 Baselines | Bars | Various | 1 | 5 | Yes (as benchmarks) |
| H1–H3, R1 Hybrids | Mixed | Various | 2–4 | 3–5 | Depends on components |

### Staged build order

| Stage | Build | Depends on | Effort (person-days) |
|---|---|---|---|
| 0 | Shared library: data, session, per-second clock, footprint, event-driven backtest, metrics, validation, tests, plus S01 as a template | — | **Done** |
| 1 | Event-level MBO export (TS): Parquet of book features per event/second, add/cancel/fill rates, `OFI`, wall lifecycle. Python and TS book cross-check. | Stage 0 | 4 |
| 2 | Trades-only family: S02, S04 (trades version), S05, S07, S08, S09, plus baselines B1–B4; one shared multiple-comparison family | Stage 0 | 6 |
| 3 | Queue-position fill model (MBO), latency sweep | Stage 1 | 4 |
| 4 | Book family: S13, S14, S16, S19, S17 as a filter, hybrids H1–H2 | Stages 1, 3 | 6 |
| 5 | Sub-second research-only: S12, S15 | Stage 3 | 5 |
| 6 | **More data**: backfill trades-only history (about 11 MB a day) for 6–12 months, so S03, S06, S10, S11 and the regime filters can be tested; plus a macro calendar for S20 | — | 2 plus backfill cost |
| 7 | Paper-trading harness (live feed, OCO orders, monitoring, kill switches) for anything that survives | All | 8 |

---

## 5. Measured so far (reference template S01, 9 days, RTH)

| Run | Trades | Gross ticks per trade | Net $ per trade | Win rate | Profit factor | Net $ |
|---|---|---|---|---|---|---|
| Fixed parameters | 527 | −2.33 | −16.13 | 41.6% | 0.48 | −8,502 |
| Walk-forward (6 test days) | 325 | −2.40 | −16.52 | 41.2% | 0.47 | −5,368 |
| Sign shuffle (same times, random direction) | — | null mean −2.58 | — | — | — | p = 0.24 |

**Reading:**
- About 2 ticks of each trade's loss is slippage (1 tick in, 1 tick out on stops); targets are 8 ticks.
- Direction beat random by about 0.25 ticks, which is not significant.
- Walk-forward always picked the most selective setting (z = 3.5), and that setting still loses.
- **S01 as specified has no edge on this sample.** That's consistent with our earlier finding that executions predict the next trade side only weakly (AUC about 0.53) and the mid direction not at all.
- The template works end-to-end and reports a failure honestly.

---

## 6. Open questions and data gaps

1. **Events schema.** Is the v3 file only iceberg and absorption detections? A per-field definition is needed: `remaining.atLeast`, `threshold`, `label` (observed or inferred), and how `ended` is decided. S20 needs a separate macro calendar (CPI, NFP, FOMC times).
2. **History length.** 9 days can reject large effects but can't confirm small ones, and can't test slow strategies. Decide on a backfill: trades only (cheap) or MBO (about 0.8 GB a day).
3. **Timestamps.** Confirm that `ts_recv` (the capture time) is the one used in the CSVs, and whether `ts_event` and `sequence` are kept in the trades export. Split-print grouping (S07) needs `ts_event`.
4. **Costs.** Your actual commission and fee schedule, and whether you trade NQ or MNQ. MNQ costs about 10× more per point in commission terms, which changes which strategies are viable.
5. **Execution venue and feed.** Rithmic, CQG or Databento Live, and whether order ids are available live. This decides whether S12–S17 can ever leave research.
