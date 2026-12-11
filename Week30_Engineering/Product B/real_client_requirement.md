# Public engineering requirement and acceptance mapping

## Source

Public GitHub feature request: **“Benchmark and improve tool-search ranking with indexed BM25”**, issue #2996 in `github/github-mcp-server`.

## URL

https://github.com/github/github-mcp-server/issues/2996

## Date

Issue opened 2026-08-02; reviewed for this prototype on 2026-12-11.

## Original requirement (summary)

The issue says the server exposes tool discovery/search but lacks a repeatable benchmark to measure whether natural-language requests retrieve the intended tool as the inventory grows. It proposes hand-labelled natural-language cases and comparison of the current heuristic with indexed BM25. Its reported prototype covers 49 queries and 115 tools and reports Recall@1, Recall@3, MRR@10 and latency. These are the issue author's claims, not results from this project.

## Client problem

This is a public open-source engineering request, not a private or commissioned client requirement. The repository owner has not engaged with or accepted this prototype. The narrow problem addressed here is reproducible measurement of natural-language tool discovery over a catalog larger than the original 8-tool school demonstration.

## Required capabilities

1. Define a catalog with at least 25 approved tool descriptions.
2. Maintain labelled natural-language requests with expected tool names and validate labels against the catalog.
3. Compare a simple lexical baseline with the project's improved lexical ranker, reporting Top-1 and Recall@3 separately.
4. Compare exposing the complete catalog with dynamically returning at most three candidates; report description-word counts as an explicit proxy, not tokenizer tokens.
5. Keep a disjoint held-out query file separate from the development cases used during earlier ranker tuning.
6. Preserve case-level rankings and failures so the aggregate scores can be audited.

## Security constraints

- Discovery results do not authorize execution.
- The benchmark tools are local mocks; no GitHub account, repository, issue, pull request, workflow, secret or project is contacted or changed.
- Tool descriptions and requests are data, not executable instructions.
- Results must not be presented as live model choices or as production behavior.

## Acceptance criteria and evidence mapping

| Criterion | Evidence in this prototype | Status / limitation |
| --- | --- | --- |
| Catalog has at least 25 approved descriptions | `tool_hub/catalog.py`; `client_inventory.json` (25 entries) | Static inventory contains 25 tool contracts; all added capabilities are labeled mock examples. |
| Every expected label exists in the evaluated catalog | `client_demo.py`; benchmark rows in `benchmark.json` | Runner should fail on invalid labels; deterministic local evaluation only. |
| Report Top-1 and Recall@3 | `tool_hub/benchmark.py`; `benchmark.json` | Lexical ranking metrics, not model selection metrics. |
| Compare full-catalog exposure with dynamic top-three discovery | `tool_hub/benchmark.py` | Word counts approximate context size; no tokenizer measurement. |
| Avoid reusing the tuned development requests as the only evaluation set | `client_demo.py` `HELD_OUT_QUERIES` and separate report section | Disjoint case list, but authored within this project; independent external authorship is not established. |
| Demonstrate acceptance by a real client or issue maintainer | No client or maintainer sign-off exists | Not met and not claimed. |
| Compare indexed BM25 and real LLM tool selection | Not implemented | Not met; no model/API experiment is represented by the lexical benchmark. |

## Acceptance record

No external acceptance was requested or received. This document maps a public issue into a bounded coursework prototype; it is not evidence that the upstream project accepted the work.
