# Book flow vs candle (research)

Tests ideas from arXiv 2211.13777 on NQ.

Features:
- volume grid of resting size at +/-20 ticks from the best bid and offer;
- order-flow imbalance (OFI) and depth changes;
- aggressor trade flow (footprint-like);
- candle close-location delta (the current TradingView reading).

Targets: next-trade side and mid direction at 1-300 s.

Method:
- leave-one-day-out CV on Dec 1-10;
- Dec 11 as the hold-out, scored once;
- models from `research/wall-model/model.py`.

No raw data is stored here.

## Book-only study

Scripts: `book.py` and `book_chart.py`.

It tests which book components carry information about the next 1-300 s:
- queue imbalance
- volume grid
- order-flow imbalance (OFI)
- depth change
- executions
- recent mid move

The candle features are not used.
