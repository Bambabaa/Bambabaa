# NQ / MNQ Market Structure and Order Book Characteristics (CME Globex)

Access note: direct fetches of cmegroup.com and databento.com were blocked (DNS/proxy refusal). All findings below come from web-search result snippets (summaries of the linked pages), not full-page reads. Items marked [spec, not fetched] are standard published contract terms that could not be re-verified in this session against the live page; verify before relying on them.

## 1. Contract specs, volume, and NQ-MNQ relationship

### Takeaway
NQ ($20 x index, 0.25 pt tick = $5) and MNQ ($2 x index, 0.25 pt tick = $0.50) are the same exposure at a 10:1 size ratio. By contract count, MNQ trades more than NQ (around 1.6-1.8M contracts/day in 2025 versus around 0.5-0.7M for NQ), but NQ trades far more notional.

### Cited Findings
- NQ multiplier $20 x Nasdaq-100; min tick 0.25 index pt = $5.00. MNQ multiplier $2; tick 0.25 = $0.50. Globex hours Sun-Fri 5:00 pm-4:00 pm CT, with a 60-min daily break from 4:00 to 5:00 pm CT. Quarterly H/M/U/Z cycle; trading ends 9:30 am ET on the 3rd Friday of the contract month; cash-settled to the Special Opening Quotation [spec, not fetched] — [CME NQ contract specs](https://www.cmegroup.com/markets/equities/nasdaq/e-mini-nasdaq-100.contractSpecs.html); [CME MNQ page](https://www.cmegroup.com/misc/iframes/activetrader/tradovate/products/microeminis/micro-e-mini-nasdaq-100-mnq.html)
- Roll: liquidity typically migrates to the next quarterly about 8 days before expiry (the Thursday of roll week) [spec/convention, not fetched] — [CME NQ calendar](https://www.cmegroup.com/markets/equities/nasdaq/e-mini-nasdaq-100.calendar.html)
- MNQ 2025 ADV reached a record 1.8M contracts, 53% of Micro E-mini suite ADV (Q2 2025 recap). The Q3 recap gives 1.6M, probably a different YTD window — [CME Q2 2025 Equity Index Recap](https://www.cmegroup.com/newsletters/quarterly-equity-index-recap/2025-q2-equity-index-recap.html); [CME Oct 2025 recap](https://www.cmegroup.com/newsletters/quarterly-equity-index-recap/2025-october-equity-index-recap.html)
- MNQ single-day volume record: 3.5M contracts on April 7, 2025 (tariff selloff) — [CME July 2025 recap](https://www.cmegroup.com/newsletters/quarterly-equity-index-recap/2025-july-equity-index-recap.html)
- Sources disagree on full-year 2025 MNQ ADV. CME's annual release text was summarised as both 1.8M (+41% YoY) and 1.6M — [CME 2025 annual release](https://www.cmegroup.com/media-room/press-releases/2026/1/05/cme_group_reportsrecordannualadvof281millioncontractsin2025up6ye.html); [CME IR](https://investor.cmegroup.com/node/54821)
- NQ November 2025 ADV: 682,000 contracts (+28% YoY) — [CME Dec 2, 2025 release](https://www.cmegroup.com/media-room/press-releases/2025/12/02/cme_group_hits_second-highestmonthlyvolumeever.html)
- Nasdaq-100 futures+options suite ADV was >2.5M contracts YTD in July 2025 (+22% YoY). NQ has traded >2.8B contracts since its 1999 launch — [Nasdaq/CME license release](https://www.nasdaq.com/articles/assets-and-liquidity-nasdaq-100-ecosystem)
- NQ open interest: an undated TradingView snapshot shows about 178K, and Barchart shows about 241K for NQM25 (undated) — [TradingView](https://tradingview.com/symbols/cme_mini-nq1!); [Barchart NQM25](https://barchart.com/stocks/quotes/NQM25)
- CME cites about $239B average daily notional for NQ (period unstated) — [CME NQ page](https://cmegroup.com/markets/equities/nasdaq/e-mini-nasdaq-100.html)

### Inferences
- At about 1.7M MNQ contracts/day, MNQ equals roughly 170K NQ-equivalents. That is around 20-25% of combined notional, even though MNQ is more than 70% of contract count.
- The two contracts track the same index with identical tick increments in points. Cross-product arbitrage (MNQ vs NQ, and NQ vs QQQ/Nasdaq-100 cash) keeps prices aligned, usually within a tick. No CME source found quantifies this.

### Gaps
- Clean full-year 2025 NQ ADV and current OI could not be confirmed (CME volume pages were not fetchable).
- No source found on whether Globex offers an inter-commodity NQ/MNQ spread, or on arbitrage-linkage statistics.

## 2. Matching algorithm, order types, messaging limits

### Takeaway
Equity index futures on Globex, NQ and MNQ included, use pure FIFO (algorithm code "F"), with implied pricing between outrights and calendar spreads. Self-match prevention, display-quantity (iceberg) orders and the Messaging Efficiency Program are available or apply.

### Cited Findings
- CME stock index futures outrights, spreads and options trade FIFO. CME moved remaining index products to FIFO so the whole suite uses one algorithm (older advisory) — [CME SER-7120](https://cmegroup.com/tools-information/lookups/advisories/ser/SER-7120.html)
- The Globex algorithm matrix lists "F = FIFO"; a 2026 CFTC filing for new E-mini S&P factor futures lists algorithm F — [CME Globex Matching Algorithms wiki](https://cmegroupclientsite.atlassian.net/wiki/spaces/EPICSANDBOX/pages/46731917); [CFTC filing](https://www.cftc.gov/filings/ptc/ptc09032623465.pdf)
- FIFO explainer: resting orders fill strictly by time priority at each price — [Databento blog](https://databento.com/blog/cme-matching-algorithms-explained); [ATAS (2017)](https://atas.net/blog/cme-order-matching-algorithms-part-1/)
- 2026: CME changed how equity-index calendar spreads are implied on Globex (a new implied-spread subtype) — [CME FAQ 2026](https://www.cmegroup.com/news/2026/faq-globex-implied-equity-index-calendar-spreads.html)
- Self-Match Prevention is optional and set via tag 7928 (iLink 2) or tag 2362 (iLink 3). If no SMP instruction is given, the default cancels the resting order. SMP cancels carry weight 3 in MEP — [CME SMP FAQ](https://www.cmegroup.com/solutions/market-access/globex/trade-on-globex/faq-self-match.html)
- Display Quantity (iceberg) orders use tag 210 MaxShow (iLink 2) or tag 1138 DisplayQty (iLink 3). Since 2020, resting DQ orders cannot be modified to or from non-DQ. A later change consolidated DQ refill execution reports without changing priority — [CME Globex notice Sep 28, 2020](https://www.cmegroup.com/notices/electronic-trading/2020/09/20200928.html); [Consolidated fills FAQ](https://www.cmegroup.com/solutions/market-access/globex/trade-on-globex/faq-cf2.html)
- The Messaging Efficiency Program scores messaging against volume ratios across ETH and RTH combined. Revisions took effect Oct 1, 2024 — [CME MEP](https://cmegroup.com/globex/trade-on-cme-globex/messaging-efficiency-program.html); [2024 revised MEP PDF](https://cmegroup.com/globex/files/2024-revised-mep.pdf)

### Inferences
- Under pure FIFO, queue position at a price is the main determinant of passive fills. This is why MBO data and speed matter so much in NQ.
- Iceberg refills on CME typically lose time priority (the refill goes to the back of the queue), but this was not confirmed from a source here.

### Gaps
- Specific MEP benchmark ratios for the equity product group, and per-session message throttles (messages/sec per iLink session) were not retrieved.
- Stop-order specifics (Globex stop-limit; protection points on stop/market orders) were not sourced.

## 3. Typical book profile

### Takeaway
No public source quantified NQ top-of-book size or depth. CME exposes these numbers through its Liquidity Tool (login required). Qualitatively, NQ is usually 1 tick wide with far thinner displayed size than ES.

### Cited Findings
- The CME Liquidity Tool reconstructs the book from Globex messages to 10 levels. Since Apr 1, 2024 it computes spread for levels 1-10 on every update, time-weighted per second, plus depth and Cost-to-Trade by lot size. Its datasets include NQ — [CME Liquidity Tool methodology](https://www.cmegroup.com/education/articles-and-reports/understanding-the-cme-liquidity-tool-methodology.html); [Liquidity Tool datasets](https://cmegroupclientsite.atlassian.net/wiki/spaces/EPICSANDBOX/pages/457223773/CME+Liquidity+Tool+Datasets)
- CME argues that low resting volume at the top of book doesn't necessarily mean a lack of liquidity, and that depth and spread alone are incomplete measures — [CME 2025 "Reassessing liquidity beyond order book depth"](https://www.cmegroup.com/articles/2025/reassessing-liquidity-beyond-order-book-depth.html); [Alternative Liquidity Measures](https://www.cmegroup.com/education/articles-and-reports/alternative-liquidity-measures.html)

### Inferences
- NQ's tick is 0.25 pt on an index near 20,000+, so a tick is about 1.2 bp. ES's tick on about 6,000 is about 4 bp. A much finer relative tick means NQ queues are short (often single-digit to low tens of lots at the touch in RTH, per practitioner experience; unsourced), quotes flicker frequently, and the book is "thin" versus ES, where touch size is often hundreds to thousands of lots. Treat these magnitudes as unsourced.
- Depth is thinnest during Asia hours and around scheduled releases (CPI, NFP, FOMC), when liquidity providers pull quotes.

### Gaps
- No sourced numbers for NQ top-of-book size, average spread in ticks, depth by level, or session profiles. The best route is the CME Liquidity Tool or computing these from Databento MBP-10/MBO samples.

## 4. Market data: MDP 3.0, MBO vs MBP

### Takeaway
CME MDP 3.0 publishes both an MBP feed (aggregated, 10 levels for outrights) and an MBO feed (every order with an ID). Databento redistributes these as the GLBX.MDP3 dataset (schemas: mbo, mbp-10, mbp-1/tbbo, bbo, trades, ohlcv).

### Cited Findings
- CME says MBO shows individual queue position, full depth, and individual order sizes per level. CME also cautions that queue position and order sizes cannot always be determined with high accuracy. Book sorting should use PriorityID; OrderID is constant for an order's life, but PriorityID can change on modify or refresh — [CME MBO FAQ](https://www.cmegroup.com/articles/faqs/market-by-order-mbo.html); [CME MBO education](https://www.cmegroup.com/education/market-by-order-mbo.html)
- Databento's MBO schema gives every book event keyed by order ID and allows exact queue-position tracking. MBP-10 covers the top 10 levels and can only estimate queue position. MBP-10 can be built from MBO — [Databento queue position example](https://databento.com/docs/examples/order-book/queue-position); [Databento MBP-10](https://databento.com/docs/schemas-and-data-formats/mbp-10)
- Databento does not expose tag 37707 MDOrderPriority. MBO events in CME send order may therefore not reflect correct priority; Databento's daily MBO snapshots preserve FIFO priority — [Databento GLBX.MDP3 docs](https://databento.com/docs/venues-and-datasets/glbx-mdp3.md)
- Analysis against MBO ground truth found that cancels are mostly pulled from the back of the queue, which matters for L2 queue models — [Databento blog](https://databento.com/blog/getting-queue-position-from-l2-and-order-book-data)
- NQ is available in the Databento catalog — [Databento NQ catalog](https://databento.com/catalog/cme/GLBX.MDP3/futures/NQ); [Bookmap on CME MBO](https://bookmap.com/blog/cme-futures-mbo-data)

### Inferences
- MBP-10 shows level sizes but not the number of orders, the order of orders, or individual cancels and modifies. MBO reveals adds, cancels, modifications, fills per order ID, and iceberg refill patterns (though not hidden size itself).

### Gaps
- MDP 3.0 multicast channel details, A/B feeds, and latency figures (Aurora co-location) were not fetched.

## 5. Participants

### Takeaway
No current, sourced HFT share for NQ was found.

### Cited Findings
- None retrieved for NQ-specific HFT or market-maker volume share, or for CME equity market-maker programs.

### Inferences
- The CFTC's older (2014-2015) automated-trading studies are a likely source for E-mini figures, but they were not accessed.

### Gaps
- HFT/market-maker share, CME LMM/incentive program terms for NQ/MNQ, and the retail share of MNQ were not sourced.

## 6. Regulatory: spoofing and enforcement

### Takeaway
Dodd-Frank added CEA §4c(a)(5)(C), which bans spoofing (bidding or offering with intent to cancel before execution). CME Rule 575 prohibits disruptive practices on its exchanges. NQ has featured in several major spoofing cases.

### Cited Findings
- Tower Research (Nov 7, 2019): $67.4M total ($24.4M penalty, $10.5M disgorgement, $32.6M restitution), then the largest spoofing resolution. Spoofing ran Mar 2012-Dec 2013 in E-mini S&P, NQ and E-mini Dow, and used an "order splitter" to obscure large orders. A DOJ deferred prosecution agreement ran in parallel — [CFTC 8074-19](https://cftc.gov/PressRoom/PressReleases/8074-19); [DOJ](https://www.justice.gov/opa/pr/tower-research-capital-llc-agrees-pay-67-million-connection-commodities-fraud-scheme)
- Benjamin Cox (2019): $150K penalty plus trading suspension for spoofing ES and occasionally NQ — [CFTC 7988-19](https://www.cftc.gov/PressRoom/PressReleases/7988-19)
- Brett Falloon / Flatiron Futures Traders (2025 per Bloomberg Law): $200K penalty and 12-month trading ban for spoofing ES and NQ — [Bloomberg Law](https://news.bloomberglaw.com/banking-law/cftc-sanctions-colorado-trader-for-futures-spoofing-on-cme)
- Other E-mini spoofing matters include Oystacher/3Red — [Justia](https://docs.justia.com/cases/federal/district-courts/illinois/ilndce/1:2015cv09196/316889/195); [Paul Weiss 2019 review](https://www.paulweiss.com/insights/client-memos/anti-spoofing-enforcement-2019-year-in-review)

### Inferences
- Under FIFO with thin NQ touch sizes, large non-bona-fide orders a few levels deep can visibly skew displayed depth. This is the reason MBO-based imbalance signals should be treated cautiously.

### Gaps
- The text of CME Rule 575 (subsections A-D) was not fetched.
