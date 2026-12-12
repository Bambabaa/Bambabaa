# Academic evidence: information content of limit order book (LOB) features, horizons and effect sizes (emphasis ES/NQ)

Scope note: These notes are descriptive and educational. They contain no trade entries, targets or recommendations. Items marked **[verified]** were checked against arxiv.org abstracts or full-text pages in this session. Items marked **[recalled, unverified]** come from the researcher's prior knowledge of the literature and could not be re-checked within this session's tool budget, so the report writer should hedge them. Access limits: ar5iv.labs.arxiv.org was blocked (DNS not allowed). arXiv PDFs came back as binary and could not be parsed. SSRN and journal pages were not fetched.

## Queue/volume imbalance and the next mid-price move

### Takeaway
Best-level queue imbalance I = (Vb − Va)/(Vb + Va) is a statistically strong predictor of the *direction of the next mid-price change*. It is strongest for large-tick instruments, and ES is a canonical large-tick contract. The horizon is very short: the next one or a few price changes, typically seconds or less in liquid futures. The signal mostly sits inside the spread, which is why micro-price style "fair value" adjustments exist, rather than being directly tradable.

### Cited Findings
- Gould & Bonart (Nasdaq, 10 liquid stocks): there is a "strongly statistically significant relationship" between bid/ask queue imbalance and the direction of the next mid-price move. Logistic regression improves classification "substantially" over a null model for large-tick stocks and only "moderately" for small-tick stocks. Local logistic fits are slightly better but cost more to compute. The abstract gives no accuracy numbers. — [Gould & Bonart, arXiv:1512.03492](https://arxiv.org/abs/1512.03492) **[verified]**
- Stoikov's micro-price: defined as the limit of expected future mid-prices conditional on imbalance and spread. It is a martingale-like fair-value estimate that is a nonlinear function of imbalance, lying between the mid-price and the weighted mid. It was estimated on large-tick US equities and is described as predicting short-term prices better than the mid or weighted mid. — [Stoikov, "The micro-price", arXiv:1610.00261 / Quantitative Finance 2018](https://arxiv.org/abs/1610.00261) **[recalled, unverified]**
- Cartea, Donnelly & Jaimungal ("Enhancing trading strategies with order book signals") report volume imbalance as a predictor of the sign of the next market order arrival and of the next mid-price move. They use Nasdaq data and model imbalance as a Markov-chain regime that conditions market-order intensities. — [Cartea, Donnelly, Jaimungal, Applied Mathematical Finance 2018](https://doi.org/10.1080/1350486X.2018.1434009) **[recalled, unverified]**
- Lipton, Pesavento & Sotiropoulos model the bid/ask queues as a correlated random walk. The probability of an up-move is a function of the queue imbalance, close to (1+I)/2 in simple cases. They report that empirical up-move frequencies are monotone in imbalance. — [Lipton, Pesavento, Sotiropoulos, "Trade arrival dynamics and quote imbalance in a limit order book", arXiv:1312.0514](https://arxiv.org/abs/1312.0514) **[recalled, unverified]**

### Inferences
- ES has a very deep top-of-book relative to its tick, so the queue-depletion race is slow and imbalance is especially informative. NQ has a smaller tick-value-to-price ratio, thinner queues and more frequent tick changes, so it behaves closer to "small-tick" and best-level imbalance should be weaker there. This is an inference from the large-tick versus small-tick finding, not from an NQ-specific study found here.
- The predicted move is usually one tick of the mid, which is about half a spread for a one-tick-wide book. Exploiting it with marketable orders pays roughly the half-spread plus fees, so the predictive edge does not equal a cost-adjusted edge.

### Gaps
- No peer-reviewed paper with ES/NQ-specific queue-imbalance accuracy numbers was located in this session.
- Exact accuracy and AUC numbers for Gould–Bonart were not retrieved because the full text could not be parsed.

## Order flow imbalance (OFI), multi-level OFI, deep OFI, and price impact laws

### Takeaway
Over short intervals (seconds to minutes), contemporaneous price changes are approximately linear in OFI, with slope ∝ 1/depth. Adding deeper levels raises out-of-sample explanatory power. Order-flow-based deep models forecast mid-price returns, but the effective horizon is only about two average price changes. Aggregate (metaorder) impact follows a concave square-root law in executed size.

### Cited Findings
- Cont, Kukanov & Stoikov (50 US stocks, NYSE TAQ): over short intervals, price changes are "mainly driven by the order flow imbalance". The relation is linear, its slope is inversely proportional to market depth, and it is robust across stocks, time scales and intraday seasonality. Combined with a scaling argument, it yields the square-root price–volume relation. The price–volume (traded volume) relation is noisier and less robust than the OFI relation. — [Cont, Kukanov, Stoikov, arXiv:1011.6402 / J. Financial Econometrics 2014](https://arxiv.org/abs/1011.6402) **[verified]**
- The often-quoted effect size for that paper is an average in-sample R² of about 65% for 10-second intervals, versus a much lower R² for trade imbalance alone. — same source **[recalled, unverified: the PDF body could not be parsed]**
- Xu, Gould & Howison introduce multi-level OFI (MLOFI) on 6 liquid Nasdaq stocks. The out-of-sample goodness-of-fit of the linear MLOFI→contemporaneous mid-price-change relation "improves with each additional price level". — [Xu, Gould, Howison, arXiv:1907.06230](https://arxiv.org/abs/1907.06230) **[verified]**
- Cont, Cucuringu & Zhang ("Cross-impact of order flow imbalance"):
  - Integrating OFI from the top levels into one variable explains price impact better than best-level OFI alone.
  - Once that integration is done, contemporaneous cross-asset impact adds nothing.
  - Lagged cross-asset OFI does improve return forecasts, but this "mainly manifests at short-term horizons and decays rapidly in time".
  
  — [Cont, Cucuringu, Zhang, arXiv:2112.13213](https://arxiv.org/abs/2112.13213) **[verified]**
- Kolm, Turiel & Westray (115 Nasdaq stocks, nanosecond events, 2019-01-01 to 2020-01-31): models trained on *order flow* "significantly outperform most models trained directly on order books". The effective forecast horizon is approximately two average price changes. The forecasts are a term structure of mid-price returns over multiple horizons. — [Kolm, Turiel, Westray, Mathematical Finance 33(4) 2023, SSRN 3900141](https://papers.ssrn.com/abstract=3900141); [RePEc record](https://ideas.repec.org/a/bla/mathfi/v33y2023i4p1044-1081.html) **[verified via search abstract]**
- Square-root impact law: the average impact of a metaorder of size Q is approximately Y·σ·√(Q/V), where σ is daily volatility, V is daily volume and Y is of order 1. This is documented across equities, futures and options, and it is a central result of Bouchaud et al.'s book. The book also documents long-memory order-flow sign autocorrelation (decay exponent γ < 1) and a propagator/transient impact model. — [Bouchaud, Bonart, Donier, Gould, *Trades, Quotes and Prices*, CUP 2018](https://www.cambridge.org/core/books/trades-quotes-and-prices/029A7B8A4E8E2F0E4B3C1B3C9E5B9A6C) **[recalled, unverified; URL may not resolve exactly]**; see also [Tóth et al., "Anomalous price impact and the critical nature of liquidity", arXiv:1105.1694](https://arxiv.org/abs/1105.1694) **[recalled, unverified]**, which uses CFM's futures execution data.

### Inferences
- OFI results are mostly *contemporaneous* (explaining a move) rather than *predictive*. Lagged OFI predictability is much smaller and decays within a few price changes.
- For ES/NQ, the "about two price changes" horizon means sub-second to a few seconds in active sessions. That horizon is in event time, so it stretches in quiet periods.

### Gaps
- No ES/NQ-specific OFI regression study was retrieved. Futures replications of Cont–Kukanov–Stoikov exist in the practitioner and academic literature but were not verified here.
- Exact R² values for MLOFI per level were not retrieved.

## Deep learning on the LOB: horizons, decay, tradability

### Takeaway
Deep models find "ubiquitous" high-frequency predictability of mid-price direction, but it decays fast, typically within tens of order-book events. Results depend strongly on input representation and on the instrument's updates-per-price-change ratio. Most papers evaluate classification loss on the non-tradable mid-price and do not net out costs.

### Cited Findings
- Lucchese, Pakkanen & Veraart (10 Nasdaq stocks drawn from a universe of 115, 2019-01-02 to 2020-01-31, horizons of 10–1,000 events):
  - Predictability is "not just present, but ubiquitous".
  - For most stocks it is identifiable up to about 50 order-book events ahead at the 99% confidence level, using Model Confidence Sets.
  - How long predictability persists is linked to the average ratio of book updates to price changes (LILAK is an exception).
  - Performance depends strongly on the representation, and their "volume representation" is favoured.
  - Evaluation uses cross-entropy over down/flat/up classes, not trading P&L. The paper notes that the mid-price used for returns is not a tradable price and that the study targets no specific strategy.
  
  — [Lucchese et al., arXiv:2211.13777](https://arxiv.org/abs/2211.13777); [HTML v3](https://arxiv.org/html/2211.13777v3) **[verified]**
- DeepLOB (Zhang, Zohren, Roberts): a CNN+LSTM (inception module) model. It "outperforms all existing state-of-the-art algorithms" on the benchmark FI-2010 dataset, has stable out-of-sample accuracy, and transfers to instruments not in training. It was tested on one year of LSE cash-equity quotes. — [Zhang, Zohren, Roberts, arXiv:1808.03668](https://arxiv.org/abs/1808.03668) **[verified]**
- Reported DeepLOB F1 scores on FI-2010 are roughly 78–84% across k = 10/50/100-event horizons. — same source **[recalled, unverified]**
- Lucchese et al. and later benchmark studies argue that FI-2010 results overstate real-world predictability. — **[recalled, unverified]**
- Sirignano & Cont ("Universal features of price formation"), trained on billions of US-equity quotes and trades:
  - They find a "universal and stationary" price-formation mechanism.
  - A single pooled model beats asset-specific linear and nonlinear models, and it predicts well for stocks excluded from training.
  - Normalising by volatility, spread or tick did not help.
  - Longer order-flow histories improve forecasts, which indicates path-dependence.
  - The abstract gives no accuracy figure. The often-quoted figure is directional accuracy in the high-60s to low-70s %. **[recalled, unverified]**
  
  — [Sirignano & Cont, arXiv:1803.06917 / Quantitative Finance 2019](https://arxiv.org/abs/1803.06917) **[verified for the abstract claims]**
- Kolm et al. (above): order-flow inputs beat raw-book inputs, and the effective horizon is about two average price changes. — [SSRN 3900141](https://papers.ssrn.com/abstract=3900141) **[verified]**

### Inferences
- These studies agree that the information half-life is measured in events, not minutes. Predictability that is significant at 10–50 events largely disappears by hundreds to 1,000 events.
- ES has a high updates-per-price-change ratio, which by the Lucchese et al. link would suggest relatively longer event-horizon predictability. This is untested here.

### Gaps
- No deep-LOB study on CME ES/NQ data was verified in this session.
- Cost-adjusted P&L studies, beyond the papers' own caveats, were not found.

## Hidden/iceberg orders, cancellations/fleeting orders, spoofing

### Takeaway
On CME, native icebergs can be inferred from market-by-order (MBO) data and trade-size discrepancies. Synthetic icebergs (refilled by third-party tools) can be inferred from rapid replenishment after fills. Most limit orders are cancelled, and a large share are fleeting (cancelled within about 2 seconds). Spoofing detection relies on cancel-to-fill asymmetry and on layering patterns placed opposite to executed trades.

### Cited Findings
- Zotikov & Antonov, "CME Iceberg Order Detection and Prediction" (Quantitative Finance 21(11), 2021, 1977–1992):
  - Native icebergs are detected from discrepancies between displayed resting volume and actual trade size, and by tracking order modifications after trades.
  - Synthetic icebergs are detected from limit orders arriving within a short window after a trade.
  - Total iceberg size is predicted with a Kaplan–Meier-based model and validated out of sample.
  
  — [arXiv:1909.09495](https://arxiv.org/abs/1909.09495); [RePEc](https://ideas.repec.org/a/taf/quantf/v21y2021i11p1977-1992.html) **[verified via search summary; full text blocked]**
- A QB Research report (2016), "Hidden Liquidity in CME Futures", estimates direct and hidden liquidity and the volume executed against hidden liquidity across major CME products. It is hosted on Scribd, so its provenance is uncertain. — [Scribd copy](https://www.scribd.com/document/604710956/Hidden-Liquidity) **[not fetched]**
- Practitioner claim: on Globex, a native iceberg keeps its OrderID across refreshes, which makes it visible in MBO data, but detection remains probabilistic. — [NexusFi](https://nexusfi.com/a/market-structure/iceberg-orders-hidden-liquidity) (practitioner source, lower quality)
- Hasbrouck & Saar ("Technology and liquidity provision: the blurring of traditional definitions", J. Financial Markets 2009; Island ECN data): a large fraction of limit orders are cancelled within 2 seconds ("fleeting orders"), and over 1/3 of non-marketable limit orders in their sample were cancelled within 2 seconds. — **[recalled, unverified; no URL verified]**
- Spoofing/layering detection literature includes:
  - Cartea, Jaimungal & Wang, "Spoofing and price manipulation in order-driven markets" (Applied Math Finance 2020). They show spoofing is optimal when other traders react to imbalance. **[recalled, unverified]**
  - Supervised and anomaly-detection approaches based on cancel ratios, order lifetimes and the order-to-trade ratio.
  - CFTC enforcement cases on CME futures, e.g. Sarao (ES, 2010 Flash Crash context) and Coscia (first criminal spoofing conviction).
  
  — **[recalled, unverified]**

### Inferences
- Because displayed depth is partly fleeting and partly hidden, static book snapshots misrepresent true liquidity in both directions: icebergs understate it, and spoof or fleeting orders overstate it.

### Gaps
- ES/NQ-specific iceberg prevalence numbers (share of volume executed against icebergs) were not retrieved, because the full text of Zotikov & Antonov was blocked.
- A Christensen–Woodmansey iceberg study could not be located or verified. It may be misattributed.

## Queue position value and FIFO dynamics; adverse selection

### Takeaway
Under FIFO (CME ES/NQ outrights are largely FIFO), early queue position has economically significant value. It is comparable in magnitude to the half-spread for large-tick contracts, because it raises fill probability *before* adverse information arrives. Back-of-queue fills are disproportionately adversely selected.

### Cited Findings
- Moallemi & Yuan ("A model for queue position valuation in a limit order book") value queue position as the sum of a static component (spread capture minus adverse selection) and a dynamic component (option value of the position). They find that queue position value for large-tick US equities can be of the same order as the half-spread. — [Moallemi & Yuan, SSRN 2996221](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2996221) **[recalled, unverified]**
- Dahlström, Hagströmer & Nordén ("The determinants of limit order cancellations", Financial Review 2022) and related work show that queue position and imbalance drive cancellations. **[recalled, unverified]**
- Bouchaud et al. document that limit orders are filled preferentially when the price subsequently moves against them, i.e. adverse selection of resting orders. — [*Trades, Quotes and Prices*](https://www.cambridge.org/) **[recalled, unverified]**

### Inferences
- Queue imbalance and queue position interact. When the opposite queue is thin, a resting order near the back of a large queue is likely filled only if the price is about to move through it.

### Gaps
- No ES/NQ-specific queue-value estimates were verified.

## "Walls"/large resting orders as support/resistance; round-number clustering

### Takeaway
There is little rigorous evidence that large visible resting orders act as reliable support or resistance. The literature emphasises that large displayed orders are frequently cancelled or pulled as price approaches, and that they can be manipulative. Round-number clustering of limit orders and of stop orders is well documented, mainly in FX and equities.

### Cited Findings
- Osler ("Support for resistance: technical analysis and intraday exchange rates", FRBNY Economic Policy Review 2000; "Currency orders and exchange-rate dynamics", J. Finance 2003), using bank FX order data:
  - Take-profit orders cluster at round numbers, especially those ending in 00.
  - Trends tend to reverse at round numbers.
  - Stop-loss orders cluster just beyond round numbers, and trends tend to accelerate once those levels are crossed.
  
  — [Osler, J. Finance 2003](https://doi.org/10.1111/1540-6261.00594) **[recalled, unverified]**
- Bouchaud et al. and Cartea–Jaimungal–Penalva treat large displayed depth as information that other participants condition on, which creates incentives to spoof or layer it (see the Cartea, Jaimungal & Wang result above). — **[recalled, unverified]**

### Inferences
- Large visible depth in ES/NQ coexists with high cancellation rates, so its information content as "support" is ambiguous. A "pull" when price approaches is consistent with both genuine liquidity providers reducing adverse-selection risk and with spoofing.

### Gaps
- I found no peer-reviewed ES/NQ study measuring how often large resting orders hold or are pulled as price approaches.
- Round-number clustering evidence for index futures limit orders specifically was not verified.

## Known limits: non-stationarity, latency, costs

### Takeaway
LOB signals are short-lived and regime-dependent, and they are measured on the mid-price. After spread, fees and latency (queue position lost to faster participants), much of the measured predictability is not capturable by slower participants.

### Cited Findings
- Lucchese et al. note that the mid-price is not tradable and that their study targets no strategy. Predictability persistence varies by stock with the updates-to-price-change ratio. — [arXiv:2211.13777](https://arxiv.org/html/2211.13777v3) **[verified]**
- Kolm et al. report an effective horizon of about 2 average price changes, which is extremely short and latency-sensitive. — [SSRN 3900141](https://papers.ssrn.com/abstract=3900141) **[verified]**
- Cont–Cucuringu–Zhang find that lagged cross-asset OFI predictability decays rapidly. — [arXiv:2112.13213](https://arxiv.org/abs/2112.13213) **[verified]**
- Sirignano–Cont, by contrast, argue for a *stationary*, universal mechanism over time. This is in tension with the regime-dependence concerns, though the two claims concern different things: functional form versus exploitable edge. — [arXiv:1803.06917](https://arxiv.org/abs/1803.06917) **[verified]**

### Inferences
- The consistent picture: LOB features carry real but very short-horizon information (one to tens of events). They explain contemporaneous moves much better than they forecast. Their edge is largest for fast participants with good queue position on large-tick contracts such as ES.

### Gaps
- No verified study quantifies the latency decay of ES/NQ LOB signals in milliseconds.
- Access limits in this session: ar5iv was blocked, arXiv PDFs were unparseable, and SSRN, journal and Cambridge pages were not fetched.
