# Product B — Public Tool Discovery Benchmark

Product B is scoped to the public engineering request in `real_client_requirement.md`, GitHub MCP Server issue #2996. It is not a real client engagement: no organization commissioned, reviewed or accepted this prototype. The public issue asks for a repeatable natural-language tool-search benchmark as inventories grow.

Product B reuses Product A's complete catalog of 25 approved mock tool descriptions. Its benchmark reports the original development set and a separate disjoint held-out set, comparing raw Jaccard, the refined lexical ranker, and a top-three candidate list. It records Top-1, Recall@3 and a description-word proxy for full versus filtered exposure. The held-out items were written for this project and are not independently authored or externally validated.

Run from `Week30_Engineering`:

    python "Product B/client_demo.py"

All scores are deterministic keyword-ranking results, not live LLM tool choices. No model latency, tokenizer token count, dangerous model selection rate, or BM25 comparison is claimed. All tools are mock handlers; no public MCP server or GitHub service is contacted. `comparison.md` records experiment limits and acceptance evidence. See `benchmark_status.md` for the current run status.
