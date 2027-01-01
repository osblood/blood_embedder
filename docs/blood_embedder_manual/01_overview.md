# Overview & Capabilities

**Blood Embedder** turns text into numerical vectors and extracts structured meaning locally on your machine — with no cloud calls, no external runtime libraries, and full vector compatibility with Hero's Rust `hero_provider_embedder`.

> **Part of Hero OS.** [Hero OS](https://bloodos.twin.tf/hero-os/) is all our apps together: one place to work for people and agents, on a machine that is yours. `hembed` is one of them.

The service runs as **`blood_embedder`**, controlled by the single 2.5 MB executable **`hembed`**. It implements all **21 RPC methods across 7 domains**, **OpenAI-compatible web addresses** (through `hproxy`), a **command-line interface**, and an interactive **Hero Navigator (`hnav`) desktop app**.

<!-- mdbooklet:image width="100%" align="center" caption="Blood Embedder Status dashboard in Hero Navigator showing healthy readiness, 7 model files on disk, active loaded embedder, and memory usage" -->
![Blood Embedder Status dashboard](./img/01_status.png)

## Why Use Blood Embedder

- **100% local and private:** Every embedding, rerank, classification, keyword extraction, and PII scan runs on your own processor. No text leaves your Hero node.
- **Zero external runtime dependencies:** Unlike the Rust service (which requires `libonnxruntime.so`), `hembed` includes a purpose-built Blood inference engine that reads the exact same pinned ONNX model files directly.
- **Drop-in vector compatibility:** Vectors produced by quality levels 1, 2, 3, 4, 6, and `embed_long` match the Rust `hero_provider_embedder` service (cosine similarity 0.9998–1.0000), so indexes built with one can be queried by the other.
- **Fast on-demand memory management:** Models open lazily on first use in **20–350 ms** and automatically unload after **300 seconds** (5 minutes) of inactivity.
- **OpenAI API ready:** Any tool or `hero_router` AI connection that speaks `/v1/embeddings` or `/v1/rerank` can point directly at `service:blood_embedder/rpc_bin`.

## The Seven Service Domains

Blood Embedder organizes its 21 methods into seven clean domains, all sharing the `hero_provider_embedder` contract:

<!-- mdbooklet:avoid-break-start -->
| Domain | Methods | What It Solves |
|---|---|---|
| `embed` | `embed`, `embed_packed`, `embed_long`, `rerank` | Dense vectors, compact quantized vectors, 8,192-token long documents, and cross-encoder reranking |
| `similarity` | `similarity`, `nearest`, `similarity_matrix`, `cache_match` | Pairwise scoring, top-k retrieval, N×N similarity matrices, and semantic cache hits |
| `classify` | `classify`, `intent`, `detect_language` | Zero-shot multi-class labeling, margin-gated intent routing, and fast trigram language ID |
| `cluster` | `cluster`, `deduplicate` | K-means, agglomerative, and DBSCAN clustering plus near-duplicate grouping |
| `keywords` | `keywords` | KeyBERT-style salient keyphrase extraction with configurable n-grams and MMR diversity |
| `entities` | `extract_entities` | Named-entity recognition (NER) and personally identifiable information (PII) span detection |
| `admin` | `health`, `system_ping`, `models_list`, `status`, `mem_info`, `ort_info` | Health probes, download progress, model states, and memory inspection |
<!-- mdbooklet:avoid-break-end -->

<!-- mdbooklet:page-break -->

## Built-In Model Suite

Ten SHA-256-pinned ONNX models cover everything from ultra-fast multilingual search to 8,192-token long-context encoding and PII redaction. You can inspect every model's status and disk footprint directly in the **Models** view of the Embedder app.

<!-- mdbooklet:image width="100%" align="center" caption="Models screen listing quality levels (loaded vs. unloaded), call counts, idle timers, and verified ONNX model files on disk" -->
![Blood Embedder Models screen](./img/02_models.png)

<!-- mdbooklet:avoid-break-start -->
| Quality / Task | Model ID | Precision | Dims | Context | Best For |
|---|---|---|--:|--:|---|
| **6 (Default)** | `bekko-a8m` | FP32 | 384 | 1,024 | Fast multilingual embeddings and search |
| **1 (Fast)** | `bge-small-q1` | INT8/FP16 | 384 | 128 | Ultra-fast short English snippets |
| **2 (Balanced)** | `bge-small-q2` | FP32 | 384 | 256 | Balanced English (`text-embedding-3-small`) |
| **3 (Quality)** | `bge-base-q3` | INT8/FP16 | 768 | 256 | Higher-accuracy English retrieval |
| **4 (Best)** | `bge-base-q4` | FP32 | 768 | 512 | Best English (`text-embedding-3-large`) |
| **5 (Multilingual)** | `gte-multilingual-base` | INT8 | 768 | 1,024 | High-accuracy search across 70+ languages |
| `embed_long` | `modernbert-embed-long` | FP32 | 768 | 8,192 | Long articles, contracts, and manuals |
| `rerank` | `gte-multilingual-reranker-base` | INT8 | Score | 1,024 | Precision passage ranking for RAG |
| `extract_entities` | `bert-base-ner` + `deberta-ai4privacy` | FP32 | Labels | 512 | People, organizations, locations, and PII |
<!-- mdbooklet:avoid-break-end -->

## How to Read This Manual

- Start with [Getting Started & 5-Minute Walkthrough](./02_getting_started.md) to launch the service, open the interactive `hnav` Playground, and run your first calls.
- Explore the [Feature Guides](./03_feature_guides/01_embeddings_and_reranking.md) for practical recipes across all seven domains.
- Check [Architecture & Performance](./04_architecture.md) for internal design, Rust compatibility notes, and benchmark results.
- Keep [CLI, Endpoints & Service Operations](./05_cli_and_operations.md) handy for day-to-day commands, OpenAI REST wiring, and rate limits.
- Refer to **Service Schemas** at the end of this manual for automatically generated SVG diagrams of every RPC method and type.
