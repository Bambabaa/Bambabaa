# Wall outcome model (research, no trade signals)

Walls rebuilt from full-depth MBO data (see research/tv-vs-book). Features are taken at birth + 30 s.

- Training: Dec 1-10, with leave-one-day-out cross-validation.
- Hold-out: Dec 11, scored once.
- Models: numpy logistic regression and gradient boosting (depth 1 and depth 3).

To run:

```
python3 -I features.py <pilot> <raw> out
python3 -I model.py out
python3 -I report.py out
```

No raw data is stored here.
