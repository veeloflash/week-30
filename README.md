# Week 30 Engineering — AI Tool Hub

I built a small local tool hub for the Week 30 plan. It has an approved catalog, ranked discovery, input checks, role policy, confirmation for high-impact demo calls and audit records. The same core supports an academic web demo and a public issue based engineering pilot. Product B is a prototype against a public open-source request; it is not a commissioned client delivery.

## Start here

- Week30_Engineering/Product A/README.md — run the web demo.
- Week30_Engineering/Product B/README.md — public requirement scope and benchmark.
- Week30_Engineering/Implementation 1 through Implementation 5 — the learning stages.
- Week30_Engineering/REPORT.md — design, results and limits.
- Week30_Engineering/SOURCE_HISTORY.md — what the supplied ZIP can and cannot prove about development history.

The project uses Python's standard library. From the repository root, run:

    cd Week30_Engineering
    python -m unittest discover -s tests -v
    python "Product B/client_demo.py"
    python "Product A/app.py"

Product A is at http://127.0.0.1:8030. All records and actions are demo data. The web demo uses one fixed, unauthenticated teacher demo identity; it does not provide user authentication or role administration and must not be exposed to a network.

