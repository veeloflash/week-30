# Benchmark run status

The source now defines a 25-approved-tool catalog, 20 development queries, and 10 disjoint held-out queries. No current metrics are included because this workspace does not have a usable Python interpreter: `python` resolves to an unavailable Windows Store executable and `py -3.12` reports that no Python installation is present.

Run the benchmark from `Week30_Engineering` on a machine with Python 3.10 or later:

    python "Product B/client_demo.py"

The command writes `Product B/benchmark.json` with separate development and held-out results. Until that is run, the current 25-tool accuracy, recall and word-count figures are unverified and must not be reported.
