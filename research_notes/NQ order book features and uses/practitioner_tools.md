# Practitioner Order Book and Order Flow Tools on NQ/ES: What They Measure and How Reliable They Are

Scope note: descriptive and educational only. No trade entries, targets or recommendations. Research was done through web search plus result summaries. Most pages were not fetched in full, so details marked "per search summary" should be checked against the primary page. Most vendor material (Bookmap, ATAS, Jigsaw, TradingView scripts) is self-interested.

## Tools: what each measures and its data requirements (MBO vs MBP vs trades with aggressor; tick vs aggregated)

### Takeaway
Order flow tools fall into two families. The first is built from trades: footprint/cluster charts, cumulative delta, volume profile, time & sales, big-trade filters. These need tick-level trades with the exchange aggressor flag. The second is built from the resting book: DOM, heatmaps, iceberg and large-lot trackers, liquidity-pulling tools. These need depth data, and the more forensic tools need MBO (Level 3). Many of the "detectors" are inferences, not exchange-reported facts.

### Cited Findings
- **Aggressor flag source.** CME MDP 3.0 carries AggressorSide (tag 5797) on trade summaries: 1 = buy, 2 = sell, 0 = no aggressor. Trades against implied orders can lack a defined aggressor. Trades involving only implied orders are not published as a Trade Summary. — [CME MDP 3.0 Trade Summary](https://cmegroupclientsite.atlassian.net/wiki/spaces/EPICSANDBOX/pages/457418925/MDP+3.0+-+Trade+Summary); [CME Trade Summary Order Level Detail](https://cmegroupclientsite.atlassian.net/wiki/spaces/EPICSANDBOX/pages/457225774/MDP+3.0+-+Trade+Summary+Order+Level+Detail)
- **Aggressor order detail.** When an aggressor is defined, the first Order Detail entry is the aggressor. Any quantity not reported in the order detail represents implied participation. — [CME Trade Summary Order Level Detail](https://cmegroupclientsite.atlassian.net/wiki/spaces/EPICSANDBOX/pages/457225774/MDP+3.0+-+Trade+Summary+Order+Level+Detail)
- **Databento normalisation.** Databento sets side = None on implied trades with no aggressing side. — [Databento GLBX.MDP3](https://databento.com/docs/datasets/glbx-mdp3)
- **MBO vs MBP-10.** MBO (L3) is the full order-level book, and FIFO priority can be inferred from message order. MBP-10 (L2) is depth aggregated at the top 10 price levels. Databento calls MBP-10 a convenience that can be built from MBO. CME's MBP feed has 10 real levels plus 2 implied levels. — [Databento GLBX.MDP3](https://databento.com/docs/datasets/glbx-mdp3); [Databento MBP-10 schema](https://databento.com/docs/schemas-and-data-formats/mbp-10)
- **Footprint / Numbers Bars (Sierra Chart).** Shows ask vs bid volume, their difference, total volume or trade count at each price inside a bar. Sierra Chart says a trade at the bid means a seller-aggressor and a trade at the ask means a buyer-aggressor. It recommends a feed that identifies the aggressor (its own Exchange Data Feed) and advises against Barchart for Numbers Bars. Historical bid/ask volume requires historical tick pullback. — [Optimus Futures on Sierra Numbers Bars](https://optimusfutures.com/blog/setting-numbers-bars-sierra-chart/); [Sierra Chart support board](https://www.sierrachart.com/SupportBoard.php?ThreadID=39642) (login-gated; per search summary)
- **Time & sales and trade splitting.** CME reports one aggressive order as many trade messages, one per counterparty or price level. In Linnsoft's example, one transaction arrives as 45 small trades. — [Linnsoft consolidated tape](https://www.linnsoft.com/videos/consolidated-tape); [CME Time & Sales](https://www.cmegroup.com/trading/about-time-sales.html)
- **Jigsaw Reconstructed Tape.** Re-aggregates the split prints, for example 12 fills shown as "800 contracts bought, buy aggressor." CMESplit is the default mode. — [Jigsaw Lesson 6](https://www.jigsawtrading.com/?p=2808); [NexusFi Jigsaw article](https://nexusfi.com/a/platforms/jigsaw-daytradr)
- **Sierra Chart equivalent.** Chart Settings > Advanced Settings 3 > "Combine Trades into Original Summary Trade." — [Sierra Chart support board](https://www.sierrachart.com/SupportBoard.php?ThreadID=23587) (per search summary)
- **Limits of reconstruction.** A forum trader says full reconstruction is "not 100% possible." — [Elite Trader thread](https://www.elitetrader.com/et/threads/time-and-sales-trade-aggregation-question.315861) (anecdotal)
- **Bookmap heatmap and Large Lot Tracker.** The heatmap shows resting liquidity over time. The Large Lot Tracker approximates the largest single resting order at a price. To qualify, the order must be at least 20% of the size at that level and at least 10% of the width of the largest pending-orders bar. The thinkorswim docs say the data is "simulated by a proprietary mechanism," "not provided by an exchange," and does not guarantee 100% accuracy. — [Bookmap LLT KB](https://www.bookmap.com/knowledgebase/docs/KB-Indicators-LLT); [thinkorswim Bookmap COB](https://toslc.thinkorswim.com/center/howToTos/thinkManual/Bookmap/Ladder-and-Columns/Current-Order-Book-(COB).html)
- **Bookmap Liquidity Tracker Pro.** Uses MBO data to track order additions, pulling/cancellations and layered depth. It can filter orders by size. — [Bookmap LT Pro](https://bookmap.com/knowledgebase/docs/Addons-LT-Pro); [Bookmap Liquidity Tracker](https://bookmap.com/addons/lt)
- **Bookmap iceberg tracker.** The "Native" algorithm needs MBO data with an untouched event sequence. Bookmap states that any iceberg tracker is an estimation and that the hidden size cannot be detected. Its MBO bundle's Stops & Icebergs sub-chart requires the Rithmic feed plus CME data. — [Bookmap Iceberg Orders Tracker](https://bookmap.com/knowledgebase/docs/KB-Bookmap-Wiki-Iceberg-Orders-Tracker); [Bookmap blog, MBO sub-chart](https://bookmap.com/es/blog/bookmaps-stop-iceberg-sub-chart-with-mbo-data/)
- **Cumulative delta.** On true tick data, cumulative delta is the running sum of ask-aggressor minus bid-aggressor volume (see the Sierra Chart and CME rows above). On TradingView it is estimated (see the platform section).

### Inferences
- Rough data hierarchy:
  - Trades with aggressor flag: enough for footprint, delta, profile, time & sales and big-trade filters.
  - MBP-10: enough for a DOM and a basic heatmap.
  - Full-depth MBO with an unaltered event sequence: needed for order-level icebergs, queue position and cancel/add attribution.
- "Big trades" filters are sensitive to whether prints are re-aggregated. On the same data, a split tape and a reconstructed tape give different counts and sizes.

### Gaps
- I could not fetch official Sierra Chart documentation pages; the support board is login-gated.
- No official ATAS or Bookmap specification of the "big trades" aggregation rules was retrieved.
- Volume profile was not separately sourced. It is standard volume-at-price and needs no aggressor flag.

## Concepts: absorption, exhaustion, stacked imbalances, pulling/stacking, spoofing, walls, delta divergence (operational definitions and misreadings)

### Takeaway
Definitions are platform-specific and threshold-driven. ATAS alone uses 2x in its education material and a 5x default in a marketplace indicator for the same "imbalance" concept. Book-based concepts (walls, pulling) are exposed to spoofing and to HFT behaviour that imitates icebergs.

### Cited Findings
- **Imbalance.** ATAS defines it as a diagonal comparison: the ask volume at one price vs the bid volume one tick below. Its educational rule is a ratio of at least 2x. — [ATAS Learn: imbalances](https://learn.atas.net/volume-basics/volume-analysis/imbalances)
- **Stacked imbalance.** Several imbalances in a row. The ATAS Imbalance Levels indicator defaults to a 5x ratio across at least 3 consecutive levels. — [ATAS blog](https://atas.net/blog/imbalance-why-the-size-matters/); [ATAS Imbalance Levels](https://marketplace.atas.net/product/imbalance-levels)
- **Third-party imbalance thresholds.** LuxAlgo cites about 3:1 as a common default, with 250–400% as the usual range. It recommends a minimum-volume filter so tiny prints do not trigger flags. — [LuxAlgo bid/ask imbalance](https://www.luxalgo.com/library/concept/bid-ask-imbalance.md)
- **Absorption.** ATAS documents an absorption indicator. — [ATAS absorption article](https://atas-ltd.freshdesk.com/en/support/solutions/articles/72000641183-absorption) (not fetched; I could not confirm its exact operational definition)
- **Icebergs vs imitation.** Bookmap notes that HFT firms can imitate iceberg behaviour with ordinary limit orders. It also says the old CME tell no longer works: a trade larger than the displayed size used to reveal hidden quantity, but the market-data event sequence has changed. — [Bookmap Iceberg Orders Tracker](https://bookmap.com/knowledgebase/docs/KB-Bookmap-Wiki-Iceberg-Orders-Tracker)
- **Spoofing and "walls": Sarao.** Sarao's algorithm placed 4–6 very large E-mini S&P sell orders, layered one tick apart and usually 3–4+ levels from the best ask. The orders were designed to look like real supply with little risk of execution. It ran for 4h25m on 6 May 2010. — [CFTC v. Sarao complaint](https://wp-vip.law.columbia.edu/wp-content/uploads/sites/2/2015/04/cftc-v-navinder-singh-sarao-and-nav-sarao-futures-limited-plc.pdf)
- **Spoofing: other cases.** Oystacher/3Red spoofed in E-mini S&P. A "Back-of-Book" tool (Thakkar/Edge) kept spoof orders behind other participants' orders. The 2019 Cox order covered spoof orders mainly in ES and occasionally in E-mini Nasdaq-100. — [CFTC v. Oystacher ruling](https://docs.justia.com/cases/federal/district-courts/illinois/ilndce/1:2015cv09196/316889/195); [CFTC 7687-18](https://www.cftc.gov/PressRoom/PressReleases/7687-18); [CFTC 7988-19](https://cftc.gov/node/218666)
- **Pulling/stacking.** Bookmap LT Pro defines this as tracking adds, cancels and the depth of layering in MBO. — [Bookmap LT Pro](https://bookmap.com/knowledgebase/docs/Addons-LT-Pro)

### Inferences
- A large visible "wall" on a heatmap is evidence of displayed intent, not commitment. The enforcement cases show that walls far from the touch, as Sarao's were, are exactly where non-bona-fide size has sat.
- The same footprint can show "stacked imbalances" or not, depending only on the user's settings for ratio, number of levels and minimum volume. Results are not comparable across platforms without those settings.
- Exhaustion and delta divergence had no authoritative definition in the sources retrieved. Practitioners usually describe them qualitatively, for example a new price extreme without matching delta.

### Gaps
- No primary-source operational definitions were found for exhaustion or delta divergence.
- No official ATAS absorption algorithm was retrieved.
- No CFTC case focused solely on NQ was found.

## Platform differences and data feed limits (TradingView, Sierra Chart, Bookmap, ATAS, Jigsaw, NinjaTrader; Rithmic, CQG, Databento)

### Takeaway
TradingView's standard delta is estimated from the direction of intrabar candles, not from exchange aggressor flags. Its newer request.footprint() is gated by plan, and its exact methodology was not verified here. Dedicated futures platforms read the aggressor flag from the feed, but they differ in depth (CQG roughly 10 levels on many connections, Rithmic deeper, with MBO) and in whether split prints are re-aggregated.

### Cited Findings
- **TradingView Volume Delta / CVD.** Splits each bar into intrabars and classifies each intrabar's volume as buying or selling from its direction. If an intrabar's close equals the previous close, it carries over the prior classification. Default intrabar timeframes: 1s for second charts, 1m for minute/hour charts, 5m for daily, 60m otherwise. Lower timeframes are more precise but cover fewer bars. — [TradingView Volume Delta help](https://in.tradingview.com/support/solutions/43000725057); [TradingView CVD help](https://ru.tradingview.com/support/solutions/43000725058/)
- **Community scripts.** Script authors call these figures estimates, and LuxAlgo offers several alternative delta methods. — [LuxAlgo Volume Delta Methods](https://tradingview.com/script/OhLE0vnH-Volume-Delta-Methods-Chart-LuxAlgo); [CVD chart script](https://www.tradingview.com/script/hFcy7CIq-CVD-Cumulative-Volume-Delta-Chart/)
- **request.footprint().** According to community script descriptions (not official docs):
  - It requires Premium/Ultimate.
  - It is not available on every symbol.
  - Only one unique footprint request is allowed per script.
  - Buy/sell can be derived from the footprint values as (V±D)/2.
  - Some scripts instead fall back to tick-rule reconstruction with request.security_lower_tf().
  — [FootprintKit library](https://www.tradingview.com/script/c7gwEeFB-FootprintKit/) (regional mirror); [Order Flow Footprint JOAT](https://cn.tradingview.com/script/3QFpGbCR-Order-Flow-Footprint-JOAT/)
- **Feed depth.** NinjaTrader staff say CQG connections have a hard limit of 10 levels. Users report 40+ levels per side on Rithmic, with a very high data rate. One thread reports 100+ levels for ES via CQG, so the limit is disputed. NinjaTrader's Market Depth Map is capped at 10 levels per side regardless of the MBO depth Rithmic supplies. — [NT forum: data feed and order flow](https://forum.ninjatrader.com/forum/ninjatrader-8/platform-technical-support-aa/1101490-data-feed-and-order-flow); [NT forum: depth map](https://forum.ninjatrader.com/forum/ninjatrader-8/platform-technical-support-aa/1091926-depth-map); [NT forum: CQG depth](https://forum.ninjatrader.com/forum/ninjatrader-8/platform-technical-support-aa/1151914-market-depth-via-cqg)
- **Bookmap requirements.** MBO-dependent add-ons require Rithmic plus CME data. Bookmap says MBP converted from MBO while keeping the exact event sequence performs almost as well as Native for its "Resistance" iceberg algorithm. — [Bookmap Iceberg Orders Tracker](https://bookmap.com/knowledgebase/docs/KB-Bookmap-Wiki-Iceberg-Orders-Tracker)
- **Databento.** Provides GLBX.MDP3 historical and live MBO, MBP-10 and trades with side, so analysis can be replicated outside retail platforms. — [Databento GLBX.MDP3](https://databento.com/docs/datasets/glbx-mdp3)

### Inferences
- For NQ/ES, TradingView-estimated delta and Sierra/ATAS/Bookmap delta from an aggressor-flagged feed can disagree on the same bar. Charts from the two sources should not be treated as interchangeable evidence.
- Platform caps on depth, such as NinjaTrader's 10 levels, mean a "heatmap" can show far less of the book than the feed supplies.

### Gaps
- The official TradingView Pine v6 reference for request.footprint() was not retrieved. I could not confirm whether it uses exchange aggressor data or classification.
- No official Rithmic or CQG documentation on depth or MBO was retrieved; all depth claims come from forums.
- ATAS feed-handling specifics were not sourced.

## Evidence and critiques (backtests, academic skepticism, visual readings vs verified book state)

### Takeaway
There is solid academic evidence that book-level order flow imbalance explains short-horizon price changes contemporaneously. Trade-sign classification on E-mini data is also reasonably, though imperfectly, accurate. I found no rigorous published backtest showing that discretionary footprint or heatmap reading is profitable. Experimental evidence suggests people extract little value from order flow displays.

### Cited Findings
- **Order flow imbalance (OFI).** Cont, Kukanov and Stoikov (J. Fin. Econometrics 2014) find that best-level OFI has a linear, contemporaneous relationship with short-interval price changes. The slope is inversely proportional to depth. The result is robust across time scales and stocks, and the volume-based relationship is noisier than the OFI-based one. The sample was 50 NYSE stocks (TAQ data), not futures. — [arXiv 1011.6402](https://arxiv.org/abs/1011.6402)
- **Classification accuracy on E-mini.** In Easley, López de Prado and O'Hara draft work, the tick rule correctly classifies about 86% of E-mini S&P trades (79% for oil, 67% for gold). Bulk volume classification (BVC) reaches about 91% of E-mini volume. These are draft figures. — [Bulk Classification of Trading Activity](https://www.academia.edu/20057247/Bulk_Classification_of_Trading_Activity)
- **Contested comparisons.** Chakrabarty, Pascual and Shkilko (2015) contest the BVC vs tick rule / Lee-Ready comparisons on equities. — [Chakrabarty et al. 2015](https://papers.ssrn.com/abstract=2182819) (abstract only, findings not retrieved)
- **Nasdaq equities benchmark.** Quote rule 76.4%, tick rule 77.66%, Lee-Ready 81.05%. — [JFQA, Nasdaq accuracy](https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/accuracy-of-trade-classification-rulesevidence-from-nasdaq/A2CAD2206B562784527548F5283A9ECB)
- **Experimental evidence.** In an online experiment, participants captured only 11.8% of a Bayesian trader's value from order flow data and reduced errors by 6.25%. — [mlquants substack summary](https://mlquants.substack.com/p/how-do-retail-investors-use-order) (secondary source; underlying paper not verified)
- **Retail order imbalance.** Retail imbalance predicts short-horizon equity returns, yet retail traders lose by trading. — [Barber/Odean et al.](https://faculty.haas.berkeley.edu/odean/Papers%20current%20versions/resolving_a_paradox_retail_trades_positively_predict_returns_but_are_not_profitable.pdf)
- **Educational material.** QuantInsti notes that its order flow example was chosen with hindsight and is not proof of predictability. — [QuantInsti](https://www.quantinsti.com/articles/order-flow-trading/)
- **Vendor material.** Optimus/DeepCharts frames footprint "backtesting" as replay practice, which is not a statistical test. — [Optimus Futures](https://optimusfutures.com/blog/backtest-order-flow-in-deepcharts-futurestrading/)
- **Gap between visual and verified book state.**
  - Large Lot Tracker values are "simulated" and not exchange-provided ([thinkorswim](https://toslc.thinkorswim.com/center/howToTos/thinkManual/Bookmap/Ladder-and-Columns/Current-Order-Book-(COB).html)).
  - Iceberg trackers are estimations ([Bookmap](https://bookmap.com/knowledgebase/docs/KB-Bookmap-Wiki-Iceberg-Orders-Tracker)).
  - Implied liquidity and implied trades are partly absent from, or unflagged in, the outright feed ([CME](https://cmegroupclientsite.atlassian.net/wiki/spaces/EPICSANDBOX/pages/457418925/MDP+3.0+-+Trade+Summary); [Databento](https://databento.com/docs/datasets/glbx-mdp3)).

### Inferences
- OFI's explanatory power is contemporaneous. It does not establish that a human reading a heatmap can predict prices after costs and latency.
- On CME futures with the native aggressor flag, classification error is mostly a problem for estimated sources such as TradingView intrabar delta or tick-rule fallbacks. It matters less for feed-based platforms, apart from implied trades and the handling of split prints.

### Gaps
- No peer-reviewed study was found that tests footprint, stacked imbalance or absorption patterns on NQ/ES specifically.
- No independent accuracy study of commercial iceberg or absorption detectors was found.
- No published critique of BVC on futures (for example, work critical of the ~91% claim) was retrieved here.

## Workflow uses as context rather than signals (execution quality, risk awareness, recognising pulled liquidity)

### Takeaway
The best-supported uses in the sources are descriptive: seeing displayed depth before placing orders, noticing when liquidity is added or pulled, and recognising that displayed size can be non-bona-fide. These match what the tools actually measure, better than predictive "signal" claims do.

### Cited Findings
- **Market impact and depth.** The OFI price-impact slope is inversely proportional to depth, which links visible depth to the expected market impact of aggressive flow. — [Cont et al.](https://arxiv.org/abs/1011.6402)
- **Pulling/stacking.** Bookmap LT Pro positions tracking additions and cancellations as showing how liquidity is changing, which a static resting-liquidity view cannot show. — [Bookmap LT Pro](https://bookmap.com/knowledgebase/docs/Addons-LT-Pro)
- **Dominant participants.** Bookmap says the LLT can help identify the presence of a dominant participant at a price, with the accuracy caveat above. — [Bookmap LLT](https://www.bookmap.com/knowledgebase/docs/KB-Indicators-LLT)
- **Reconstructed tape.** Supports reading the true size of aggressive orders rather than fragments. — [Jigsaw Lesson 6](https://www.jigsawtrading.com/?p=2808)
- **Spoofing awareness.** The spoofing record is a reason to treat sudden disappearance of large displayed size as possible non-bona-fide liquidity. — [CFTC v. Sarao](https://wp-vip.law.columbia.edu/wp-content/uploads/sites/2/2015/04/cftc-v-navinder-singh-sarao-and-nav-sarao-futures-limited-plc.pdf)
- **Replay.** Vendors present replay as practice for training perception. — [Optimus Futures](https://optimusfutures.com/blog/backtest-order-flow-in-deepcharts-futurestrading/)

### Inferences
- The tools' outputs are most defensible as measurements of market state: depth, how aggressive flow splits by side, and resting-size changes. They are less defensible as forecasts.

### Gaps
- No CME education page specifically on DOM or order flow workflow was retrieved.
- No study quantifying execution-quality gains (for example, slippage) from using these tools was found.
