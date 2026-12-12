# Order-flow strategy research

The catalogue, implementation plan and roadmap are in `PLAN.md`.

To run the tests:

```
python3 -m pytest -q tests
```

To add the real-data checks, set the raw data directory first:

```
OF_RAW=<raw_dir> python3 -m pytest -q tests
```

To run the reference strategy:

```
python3 -I run_s01.py <raw_dir> <out_dir>
```

Raw data is never committed. `results/` holds summaries only.
