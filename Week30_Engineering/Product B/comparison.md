# Tool discovery comparison and experiment limits

## Requirement

This prototype responds to the public request [github/github-mcp-server#2996](https://github.com/github/github-mcp-server/issues/2996), which asks for a repeatable, hand-labelled natural-language benchmark for tool search. The request's author reports their own 49-query/115-tool prototype; those measurements are not reproduced here. See `real_client_requirement.md` for the acceptance mapping and evidence limits.

## Corpus and separation

The runner evaluates the full catalog of 25 approved mock descriptions. The 20 `DEVELOPMENT_QUERIES` are the earlier cases used to inspect errors and adjust lexical ranking. They are reported as development results only. Ten non-overlapping requests live in `HELD_OUT_QUERIES` and are evaluated separately; they include paraphrases of workflows described in the public issue. The ranking code and synonym table are not modified based on their scores.

The held-out list is disjoint from the development list, but this project author wrote it. It is not independently authored or externally reviewed, so it is a basic leakage control, not a fully independent benchmark. Labels are checked against the real catalog by the benchmark runner.

## Compared methods

- Raw baseline: plain Jaccard overlap.
- Refined lexical retrieval: stop-word filtering, a curated query-synonym map, and a high-risk write-tool penalty for lookup language.
- Dynamic exposure: return at most the refined ranker's top three candidates. The `direct_all_top1_accuracy` and `dynamic_top1_accuracy` metrics measure whether the same lexical ranker's first result is retained; they are not a model's choice experiment and are not an independent ranking comparison.

For each dataset, `benchmark.json` contains query-level rankings, Top-1 accuracy, Recall@3, and total description-word estimates for full versus top-three exposure. Word count is a rough prompt-size proxy; it is not tokenizer tokens. Because the same ranking selects the first candidate in both all-tools and top-three modes, Top-1 equality is expected by construction. The meaningful observed differences here are candidate-list size and expected-target coverage, not an observed LLM selection improvement.

## Results

Run from `Week30_Engineering`:

    python "Product B/client_demo.py"

This regenerates `benchmark.json` with separate `development` and `held_out` sections. Do not copy previous benchmark figures into a result claim after the catalog changed. No live model was called; actual model choice, tokenizer token counts, model latency and dangerous-choice rate remain unmeasured. BM25 is also not implemented, so the public issue's BM25 comparison is not complete.

## Acceptance evidence

The public requirement, implementation mapping, and outstanding acceptance gaps are recorded in `real_client_requirement.md`. There is no client acceptance or maintainer sign-off. The experiment is a local deterministic prototype over mock tools, not evidence of upstream adoption or production effectiveness.
