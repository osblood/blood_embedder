# Embeddings, Packed Vectors & Reranking

The `embed` domain converts arbitrary text into dense or compact semantic vectors and scores candidate passages against a query. Every method is stateless and safe to call concurrently.

## Choosing a Quality Level

Most methods accept an optional `quality` parameter from `1` to `6`. If omitted, Blood Embedder uses **quality `6` (`bekko-a8m`)**, which delivers the best balance of speed, small memory footprint, and multilingual coverage.

<!-- mdbooklet:avoid-break-start -->
| Level | Model ID | Output Precision | Dims | Context | Recommended Use Case |
|---|---|---|--:|--:|---|
| `6` | `bekko-a8m` | `fp32` | 384 | 1,024 | **Default.** Multilingual search, chat memory, classification, and Matryoshka truncation |
| `1` | `bge-small-q1` | `int8` (+ `scale`) | 384 | 128 | High-throughput short English titles, tags, or queries |
| `2` | `bge-small-q2` | `fp32` | 384 | 256 | Everyday English search; alias `text-embedding-3-small` |
| `3` | `bge-base-q3` | `int8` (+ `scale`) | 768 | 256 | Higher-precision English indexing with smaller output payloads |
| `4` | `bge-base-q4` | `fp32` | 768 | 512 | Best English vector quality; alias `text-embedding-3-large` |
| `5` | `gte-multilingual-base` | `fp32` (8-bit weights) | 768 | 1,024 | Highest-accuracy cross-lingual retrieval across 70+ languages |
<!-- mdbooklet:avoid-break-end -->

> **Important:** Compare vectors only against other vectors produced by the **same quality level**. Vector spaces differ between models.

For `int8` responses (levels `1` and `3`), reconstruct floating-point values as `value * scale / 127`. If any input text exceeds a model's token limit, `embed` truncates the tail and reports the count of affected inputs in `truncated`.

## Compact Storage with `embed_packed`

When storing millions of vectors in a database or shipping large batches over the network, `embed_packed` quantizes normalized vectors into a tight, headerless binary stream encoded as base64.

| Parameter | Values | Default | Notes |
|---|---|---|---|
| `format` | `"int8"`, `"int4"`, `"int2"`, `"bit"` | `"int4"` | Low bits first; `bit` stores 1 bit per dimension (`1` = positive) |
| `dimensions` | Multiple of `8`, up to model width | Full width | Truncate leading dimensions (Matryoshka-trained on `quality = 6`) |
| `quality` | `1`..`6` | `6` | Quality level of the underlying encoder |

With `quality = 6` (384 dimensions) and `format = "int4"`, each vector occupies just **192 bytes** instead of 1,536 bytes of `fp32` — an **8× storage reduction**. With `format = "bit"`, each vector drops to **48 bytes** (32× smaller). Because packing preserves direction only, normalize reconstructed vectors back to unit length before computing dot products.

## Long-Context Documents with `embed_long`

Standard embedding models cap input length at 128–1,024 tokens. For full technical specs, legal contracts, or long emails, call `embed_long`, powered by **ModernBERT (`modernbert-embed-long`)** with a **768-dimensional** output and up to **8,192 tokens** of context:

- **`max_length`**: Token limit up to `8192` (`0` uses the full 8,192-token window).
- **`chunking`**:
  - `"truncate"` (default) — encodes the first `max_length` tokens in a single pass.
  - `"mean"` — splits longer texts into windows and mean-pools their embeddings so the end of the document still contributes to the final vector.

## Precision Ranking with `rerank`

Bi-encoder embeddings excel at fast recall across thousands of documents, while a **cross-encoder reranker** reads the query and each candidate passage jointly to judge true relevance.

Call `embed.rerank` with a `query`, a list of `{id, text}` `docs`, and `top_k` (default `10`). Blood Embedder runs **`gte-multilingual-reranker-base`** and returns the top passages sorted best-first by relevance score.

**Recommended two-stage RAG pattern:**

1. Use `embed` or `similarity.nearest` (quality `6` or `5`) to retrieve the top 20–50 candidate chunks in milliseconds.
2. Pass those candidates to `embed.rerank` with `top_k = 5` to pick the exact passages that answer the user's question.

## OpenAI-Compatible REST Endpoints

The service speaks no HTTP itself: these addresses are the domain `http` on `rpc_bin.sock`. Applications built for OpenAI SDKs reach them through `hproxy`, after `hproxy open embedder.example.org blood_embedder`, or through `hero_router` using endpoint `service:blood_embedder/rpc_bin` with protocol `openai`:

- **`POST /v1/embeddings`**: Accepts `input` (string or array of strings), optional `model` (defaults to `bekko-a8m`; also accepts `text-embedding-3-small` for Q2 and `text-embedding-3-large` for Q4), `encoding_format` (`"float"` or `"base64"`), and `dimensions` (must match the chosen model's native width).
- **`POST /v1/rerank`**: Accepts `query`, `documents` (strings or `{text: ...}` objects), and optional `top_n`.
- **`GET /v1/models`**: Lists all served model IDs and OpenAI aliases.
