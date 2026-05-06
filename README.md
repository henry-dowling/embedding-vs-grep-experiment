# Embeddings vs Grep: Agent Retrieval Cost Experiment

An empirical experiment comparing **semantic search** (embeddings) vs **grep-based filesystem search** as retrieval mechanisms for AI coding agents.

**Claim under test:** Embedding-based search is cheaper than grep because agents ingest fewer tokens and make fewer tool calls.

**Verdict:** Embeddings are ~35% cheaper, but *not* for the reason claimed. The savings come from fewer round-trips (each re-sends the full conversation), not from smaller retrieval results — embeddings actually return 3x more text per call.

## Results

| Metric | Grep | Embedding | Change |
|--------|------|-----------|--------|
| Avg tool calls / question | 4.3 | 1.5 | **-65%** |
| Avg tokens from tool results | 324 | 1,048 | +223% |
| Avg total input tokens | 4,962 | 3,072 | **-38%** |
| Avg cost / question | $0.022 | $0.014 | **-35%** |
| Avg wall time | 12.2s | 8.3s | **-32%** |

Open `experiment-summary.html` for interactive charts and the full write-up.

## How it works

Two agent configurations answer the same 20 questions over a shared corpus of 100 synthetic "agent memory" documents:

- **Grep arm:** Agent gets `grep_corpus`, `list_files`, and `read_file` tools (simulating filesystem search)
- **Embedding arm:** Agent gets a `semantic_search` tool backed by TF-IDF + cosine similarity

Both use Claude Sonnet with identical system prompts. The harness measures tool calls, token counts, API cost, and wall time per question.

## Reproduce

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-...

# Run all 20 questions (~$0.70, ~3 minutes)
python harness.py

# Or run a subset
python harness.py q01 q02 q03
```

Results are saved to `results.json`.

## Key insight

Each turn in an agentic loop re-sends the full conversation history — system prompt, tool definitions, and all prior messages. The grep agent needs 4–9 turns of grep→read→grep→read to triangulate an answer. The embedding agent gets there in 1–2 calls. The cost reduction is a structural property of agentic loops, not a property of the retrieval content itself.

## Limitations

- Uses TF-IDF as a proxy for real embeddings — captures the interaction pattern but not embedding infra costs
- Corpus is synthetic; real-world memory stores have different structure and noise
- Correctness not formally evaluated (both arms produced qualitatively similar answers on spot-checks)

## License

MIT
