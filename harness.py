"""
Experiment harness: Embeddings vs Grep retrieval cost for agent memory.

Runs the same set of questions through two agent configurations:
1. Grep arm: agent has grep_corpus + read_file tools
2. Embeddings arm: agent has semantic_search tool (TF-IDF backed)

Measures: tool calls, tokens ingested from tool results, total API tokens, correctness.
"""

import json
import os
import time
from dataclasses import dataclass, field

import anthropic
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from corpus import CORPUS, QUESTIONS

client = anthropic.Anthropic()
MODEL = "claude-sonnet-4-20250514"


# --- Retrieval backends ---

class GrepBackend:
    """Simulates grep + file read over the corpus directory."""

    def __init__(self, corpus):
        self.corpus = corpus
        self.files = {doc["filename"]: doc["content"] for doc in corpus}

    def grep(self, query: str) -> str:
        """Search corpus for lines matching query (case-insensitive)."""
        results = []
        for doc in self.corpus:
            lines = doc["content"].split("\n")
            for i, line in enumerate(lines):
                if query.lower() in line.lower():
                    results.append(f"{doc['filename']}:{i+1}: {line.strip()}")
        if not results:
            return "No matches found."
        return "\n".join(results[:30])  # cap at 30 matches

    def list_files(self) -> str:
        """List all files in the corpus."""
        return "\n".join(sorted(self.files.keys()))

    def read_file(self, filename: str) -> str:
        """Read the full content of a file."""
        if filename in self.files:
            return self.files[filename]
        return f"Error: file '{filename}' not found."


class EmbeddingBackend:
    """TF-IDF based semantic search over corpus chunks."""

    def __init__(self, corpus, chunk_size=200):
        self.corpus = corpus
        self.chunks = []
        self.chunk_sources = []

        # Chunk each document
        for doc in corpus:
            words = doc["content"].split()
            for i in range(0, len(words), chunk_size):
                chunk_text = " ".join(words[i:i + chunk_size])
                self.chunks.append(chunk_text)
                self.chunk_sources.append(doc["filename"])

        # Build TF-IDF index
        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.tfidf_matrix = self.vectorizer.fit_transform(self.chunks)

    def search(self, query: str, top_k: int = 5) -> str:
        """Semantic search: return top-k relevant chunks."""
        query_vec = self.vectorizer.transform([query])
        scores = cosine_similarity(query_vec, self.tfidf_matrix).flatten()
        top_indices = np.argsort(scores)[-top_k:][::-1]

        results = []
        for idx in top_indices:
            if scores[idx] > 0.05:  # relevance threshold
                results.append(
                    f"[{self.chunk_sources[idx]}] (score: {scores[idx]:.3f})\n{self.chunks[idx]}"
                )

        if not results:
            return "No relevant results found."
        return "\n\n---\n\n".join(results)


# --- Tool definitions for Claude ---

GREP_TOOLS = [
    {
        "name": "grep_corpus",
        "description": "Search the memory corpus for lines containing the query string (case-insensitive). Returns matching lines with file and line number.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search string to grep for"
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "list_files",
        "description": "List all files in the memory corpus.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": []
        }
    },
    {
        "name": "read_file",
        "description": "Read the full contents of a file from the memory corpus.",
        "input_schema": {
            "type": "object",
            "properties": {
                "filename": {
                    "type": "string",
                    "description": "The filename to read"
                }
            },
            "required": ["filename"]
        }
    },
]

EMBEDDING_TOOLS = [
    {
        "name": "semantic_search",
        "description": "Search the memory corpus semantically. Returns the most relevant chunks of text from stored memories, ranked by relevance.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Natural language query to search for"
                },
                "top_k": {
                    "type": "integer",
                    "description": "Number of results to return (default 5)",
                    "default": 5
                }
            },
            "required": ["query"]
        }
    },
]


# --- Metrics tracking ---

@dataclass
class TrialMetrics:
    question_id: str = ""
    arm: str = ""  # "grep" or "embedding"
    tool_calls: int = 0
    tokens_from_tools: int = 0  # tokens in tool results returned to agent
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_tokens: int = 0
    wall_time_seconds: float = 0.0
    answer: str = ""
    tool_call_log: list = field(default_factory=list)


# --- Run a single trial ---

def run_trial(question: dict, arm: str, grep_backend: GrepBackend, embedding_backend: EmbeddingBackend) -> TrialMetrics:
    metrics = TrialMetrics(question_id=question["id"], arm=arm)
    tools = GREP_TOOLS if arm == "grep" else EMBEDDING_TOOLS

    system_prompt = (
        "You are an assistant that answers questions by searching a memory corpus. "
        "Use the available tools to find the information needed to answer the question. "
        "Once you have enough information, provide a concise answer. "
        "Do NOT make up information - only answer based on what you find in the corpus."
    )

    messages = [{"role": "user", "content": question["question"]}]

    start_time = time.time()

    # Agentic loop
    for _ in range(10):  # max 10 turns
        response = client.messages.create(
            model=MODEL,
            max_tokens=1024,
            system=system_prompt,
            tools=tools,
            messages=messages,
        )

        # Track token usage
        metrics.total_input_tokens += response.usage.input_tokens
        metrics.total_output_tokens += response.usage.output_tokens

        # Check if done (no tool use)
        if response.stop_reason == "end_turn":
            for block in response.content:
                if block.type == "text":
                    metrics.answer = block.text
            break

        # Process tool calls
        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                metrics.tool_calls += 1
                tool_name = block.name
                tool_input = block.input

                # Execute tool
                if tool_name == "grep_corpus":
                    result = grep_backend.grep(tool_input["query"])
                elif tool_name == "list_files":
                    result = grep_backend.list_files()
                elif tool_name == "read_file":
                    result = grep_backend.read_file(tool_input["filename"])
                elif tool_name == "semantic_search":
                    top_k = tool_input.get("top_k", 5)
                    result = embedding_backend.search(tool_input["query"], top_k)
                else:
                    result = f"Unknown tool: {tool_name}"

                # Track tokens from tool results (approximate: 1 token ≈ 4 chars)
                metrics.tokens_from_tools += len(result) // 4
                metrics.tool_call_log.append({
                    "tool": tool_name,
                    "input": tool_input,
                    "result_chars": len(result)
                })

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result,
                })

        # Add assistant message and tool results to conversation
        messages.append({"role": "assistant", "content": response.content})
        messages.append({"role": "user", "content": tool_results})

    metrics.wall_time_seconds = time.time() - start_time
    metrics.total_tokens = metrics.total_input_tokens + metrics.total_output_tokens
    return metrics


# --- Main experiment ---

def run_experiment(question_ids=None):
    grep_backend = GrepBackend(CORPUS)
    embedding_backend = EmbeddingBackend(CORPUS)

    questions = QUESTIONS
    if question_ids:
        questions = [q for q in QUESTIONS if q["id"] in question_ids]

    results = []

    for q in questions:
        print(f"\n{'='*60}")
        print(f"Question {q['id']}: {q['question'][:60]}...")

        # Run grep arm
        print(f"  Running GREP arm...")
        grep_metrics = run_trial(q, "grep", grep_backend, embedding_backend)
        print(f"    Tool calls: {grep_metrics.tool_calls}, Tokens from tools: {grep_metrics.tokens_from_tools}")
        results.append(grep_metrics)

        # Run embedding arm
        print(f"  Running EMBEDDING arm...")
        emb_metrics = run_trial(q, "embedding", grep_backend, embedding_backend)
        print(f"    Tool calls: {emb_metrics.tool_calls}, Tokens from tools: {emb_metrics.tokens_from_tools}")
        results.append(emb_metrics)

    return results


def print_summary(results):
    grep_results = [r for r in results if r.arm == "grep"]
    emb_results = [r for r in results if r.arm == "embedding"]

    print("\n" + "=" * 70)
    print("EXPERIMENT RESULTS SUMMARY")
    print("=" * 70)

    def avg(lst):
        return sum(lst) / len(lst) if lst else 0

    metrics = [
        ("Avg tool calls", "tool_calls"),
        ("Avg tokens from tool results", "tokens_from_tools"),
        ("Avg total input tokens", "total_input_tokens"),
        ("Avg total output tokens", "total_output_tokens"),
        ("Avg total tokens", "total_tokens"),
        ("Avg wall time (s)", "wall_time_seconds"),
    ]

    print(f"\n{'Metric':<35} {'Grep':>12} {'Embedding':>12} {'Δ':>10}")
    print("-" * 70)

    for label, attr in metrics:
        grep_val = avg([getattr(r, attr) for r in grep_results])
        emb_val = avg([getattr(r, attr) for r in emb_results])
        delta_pct = ((emb_val - grep_val) / grep_val * 100) if grep_val else 0
        print(f"{label:<35} {grep_val:>12.1f} {emb_val:>12.1f} {delta_pct:>+9.1f}%")

    # Cost estimate (Claude Sonnet pricing: $3/M input, $15/M output)
    grep_cost = avg([r.total_input_tokens * 3 / 1_000_000 + r.total_output_tokens * 15 / 1_000_000 for r in grep_results])
    emb_cost = avg([r.total_input_tokens * 3 / 1_000_000 + r.total_output_tokens * 15 / 1_000_000 for r in emb_results])
    delta_cost = ((emb_cost - grep_cost) / grep_cost * 100) if grep_cost else 0
    print(f"\n{'Avg cost per question ($)':<35} {grep_cost:>12.6f} {emb_cost:>12.6f} {delta_cost:>+9.1f}%")

    print("\n\nPER-QUESTION BREAKDOWN:")
    print(f"{'QID':<6} {'Grep Calls':>11} {'Emb Calls':>10} {'Grep TokTool':>13} {'Emb TokTool':>12}")
    print("-" * 55)
    for q in QUESTIONS:
        g = next((r for r in grep_results if r.question_id == q["id"]), None)
        e = next((r for r in emb_results if r.question_id == q["id"]), None)
        if g and e:
            print(f"{q['id']:<6} {g.tool_calls:>11} {e.tool_calls:>10} {g.tokens_from_tools:>13} {e.tokens_from_tools:>12}")

    return {"grep": grep_results, "embedding": emb_results}


def save_results(results, filename="results.json"):
    """Save raw results to JSON for later analysis."""
    data = []
    for r in results:
        data.append({
            "question_id": r.question_id,
            "arm": r.arm,
            "tool_calls": r.tool_calls,
            "tokens_from_tools": r.tokens_from_tools,
            "total_input_tokens": r.total_input_tokens,
            "total_output_tokens": r.total_output_tokens,
            "total_tokens": r.total_tokens,
            "wall_time_seconds": r.wall_time_seconds,
            "answer": r.answer,
            "tool_call_log": r.tool_call_log,
        })
    with open(filename, "w") as f:
        json.dump(data, f, indent=2)
    print(f"\nRaw results saved to {filename}")


if __name__ == "__main__":
    import sys

    # Allow running a subset: python harness.py q01 q02 q03
    question_ids = sys.argv[1:] if len(sys.argv) > 1 else None

    print("Embedding vs Grep Experiment")
    print(f"Model: {MODEL}")
    print(f"Questions: {len(question_ids) if question_ids else len(QUESTIONS)}")
    print(f"Corpus: {len(CORPUS)} documents")

    results = run_experiment(question_ids)
    print_summary(results)
    save_results(results)
