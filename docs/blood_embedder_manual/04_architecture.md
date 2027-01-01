# Architecture & Performance

Blood Embedder replaces the generic ONNX Runtime with a compact, single-binary Blood engine tailored specifically to the six transformer encoder architectures used across its ten models.

## System Structure

Every component lives inside one executable (`hembed`, 2.5 MB) with zero external shared libraries to install. Eight internal Blood libraries handle tokenization, model parsing, SIMD math, transformer forward passes, lifecycle management, and downstream NLP algorithms:

```mindmap
# Blood Embedder (hembed)
- Surfaces
  - Binary RPC (rpc_bin.sock)
  - Hero Router JSON-RPC
  - OpenAI web addresses (domain http, through hproxy)
  - CLI subcommands
  - Embedder happ (hnav)
- Inference Engine
  - lib/tokens (WordPiece, Unigram, BPE)
  - lib/onnx_file (Pinned ONNX weight reader)
  - lib/tensor (SIMD FP32 & INT8 kernels)
  - lib/encoder (6 hand-tuned encoder families)
  - lib/engine (Lazy load, 300s idle unload, SHA-256 pins)
- NLP & Service Logic
  - lib/meaning (Cosine, clusters, MMR keywords, packing)
  - lib/language (Whatlang trigram LID)
  - server/ (7 domains, 21 methods, usage & limits)
```

### The Seven Service Domains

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

### Built-In Model Suite

Ten SHA-256-pinned ONNX models, at the quality levels and for the tasks below.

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

### Why a Custom In-Process Engine

- **No `libonnxruntime.so` dependency:** One self-contained 2.5 MB binary replaces a 22 MB Rust binary plus ONNX Runtime shared libraries.
- **Unmodified, SHA-256-verified weights:** `lib/onnx_file` reads tensors straight from the exact same Hugging Face ONNX files pinned by `hero_provider_embedder`. No weight conversion is needed.
- **Per-text scheduling without padding waste:** Inputs in a batch are never padded out to the longest text beside them. Longest texts run first across available threads; when fewer texts than cores are present, threads cooperate on a single text.
- **One optional C acceleration file (`quick.c`):** 76 lines of x86-64 AVX-512 VNNI intrinsics accelerate 8-bit matrix multiplication when the CPU supports it, falling back seamlessly to exact Blood SIMD kernels on other processors.
- **In-process lifecycle:** Unlike the Rust daemon, Blood Embedder spawns no separate subprocess workers (`mem_info.models.workers` is empty and `ort_info.installed` is `false`). Models open lazily in 20–350 ms and release memory automatically after 300 seconds idle.

## Measured Throughput vs. Rust ONNX Runtime

Benchmarked on 31 December 2026 on a Ryzen 7 7700 (8 cores, both services in containers behind `hero_router`, median of four 3-second rounds): Blood Embedder consistently outperforms the Rust + ONNX Runtime service under both single-caller and concurrent workloads, especially for concurrent queries, batch passages, long documents, and keyword extraction.

```chart
type  = "bar"
title = "Throughput: Blood Embedder vs. Rust ONNX Runtime (calls/sec, higher is better)"
x     = ["Q6 Query x1", "Q6 Query x8", "Q6 Query x32", "Classify x1", "Keywords x1"]

[[series]]
name = "Rust (ONNX Runtime)"
data = [439.4, 499.7, 481.5, 176.5, 5.4]

[[series]]
name = "Blood Embedder"
data = [676.7, 1605.9, 1813.7, 348.9, 66.6]
```

Key speedups across the full benchmark suite:

<!-- mdbooklet:avoid-break-start -->
| Workload | Rust (calls/s) | Blood (calls/s) | Speedup | Blood p50 Latency |
|---|--:|--:|--:|--:|
| Single query, Q6 (`×1`) | 439.4 | 676.7 | **1.5×** | 1.4 ms |
| Single query, Q6 (`×8` concurrent) | 499.7 | 1,605.9 | **3.2×** | 4.8 ms |
| Single query, Q6 (`×32` concurrent) | 481.5 | 1,813.7 | **3.8×** | 16.8 ms |
| 32 passages, Q6 (`×1`) | 5.4 | 17.3 | **3.2×** | 56.2 ms |
| Long text (~3,000 tokens, `embed_long`) | 0.1 | 0.4 | **3.3×** | 2,835 ms |
| Rerank 20 passages (`×1`) | 6.1 | 7.8 | **1.3×** | 126.9 ms |
| Entities & PII (`×1`) | 13.7 | 15.3 | **1.1×** | 64.1 ms |
| Keywords (`×1`) | 5.4 | 66.6 | **12.4×** | 14.8 ms |
| Classify, 4 labels (`×1`) | 176.5 | 348.9 | **2.0×** | 2.8 ms |
<!-- mdbooklet:avoid-break-end -->

## Memory Footprint

Because models are memory-mapped without ONNX Runtime arena overhead or separate worker processes, private RSS stays roughly half that of the Rust service:

```chart
type  = "bar"
title = "Private Process Memory (RSS in MB, lower is better)"
x     = ["Just started", "1 Query (Q6)", "All 10 models", "After benchmark"]

[[series]]
name = "Rust (ONNX Runtime)"
data = [5, 274, 4373, 6035]

[[series]]
name = "Blood Embedder"
data = [1, 60, 2491, 2953]
```

## Compatibility Notes with Rust `hero_provider_embedder`

Across 1,267 compatibility test calls covering all 21 methods, error codes, entity spans, and vectors match closely, with a few deliberate improvements to note:

- **Levels 2, 4, 6, and `embed_long` (FP32):** Exact match (`1.0000000` cosine similarity across 469 tested pairs).
- **Levels 1 and 3 (16-bit weights):** Computed in FP32 from the exact same weights (`0.99982`–`0.99998` cosine).
- **Level 5 (`gte-multilingual-base`) and reranker (8-bit dynamic quantization):** Rust quantizes all texts in a batch together, so a text's vector shifts depending on its batch neighbors. Blood Embedder quantizes each text independently so a given text always yields the exact same vector (median `0.973`, minimum `0.925` cosine vs. Rust). **If you previously indexed documents at level 5 with the Rust service, re-embed them when migrating to Blood Embedder.**
- **Deduplication at `threshold = 1.0`:** Blood Embedder catches all identical duplicates without rounding misses.
- **Usage accounting:** Records metrics under the service name `blood_embedder` in `hero_db`.
