# Similarity, Classification & Language Detection

Instead of fetching raw vectors and writing cosine math in every client, you can delegate semantic scoring, zero-shot labeling, intent gating, and language identification directly to Blood Embedder's `similarity` and `classify` domains.

## Semantic Similarity (`similarity` Domain)

All four methods in `similarity` accept an optional `quality` level (`1`–`6`, default `6`) and return cosine similarity scores in `[-1, 1]` along with the `model` ID used:

<!-- mdbooklet:avoid-break-start -->
| Method | Inputs | Output | Typical Use |
|---|---|---|---|
| `similarity` | `a`, `b` | Single cosine `score` | Check whether two sentences mean the same thing |
| `nearest` | `query`, `candidates`, `top_k` | Ranked `[index, score]` list | Search an in-memory list of FAQs, titles, or tags |
| `similarity_matrix` | `texts` | Row-major N×N matrix of scores | Visualize pairwise relatedness or build custom graphs |
| `cache_match` | `query`, `cached`, `threshold` | `hit`, `index`, `score` | Semantic LLM response cache (e.g. `threshold = 0.90`) |
<!-- mdbooklet:avoid-break-end -->

### Practical Tip for `cache_match`

When caching expensive LLM prompts or support answers, store previous normalized queries in `cached` and call `cache_match` with a `threshold` between `0.88` and `0.93`. If `hit` is `true`, reuse the cached answer at `cached[index]` without calling an upstream language model.

## Zero-Shot Classification (`classify.classify`)

Classify any text into your own custom categories with **no model fine-tuning**. Each category is passed as a `Label` object:

- **`name`**: Label identifier returned in predictions (e.g. `"billing"`).
- **`description`**: Plain-language explanation of the category (e.g. `"Invoices, refunds, payment cards, and subscription charges"`).
- **`examples`**: Optional list of representative utterances. Blood Embedder embeds the description plus every example and averages them into a single class centroid — even two or three examples dramatically sharpen boundaries.

Choose between two scoring modes:

- **Single-label (`multi_label = false`)**: Applies softmax across all labels and returns only the single highest-scoring prediction (subject to `min_score`). Ideal for mutually exclusive buckets like ticket queues.
- **Multi-label (`multi_label = true`)**: Scores every label independently on `[0, 1]` and returns all labels meeting `min_score`, best-first. Ideal for tagging documents that can belong to multiple topics simultaneously.

## Margin-Gated Intent Routing (`classify.intent`)

When routing user requests to tools or services, guessing on an ambiguous prompt is worse than asking for clarification. `classify.intent` adds a **two-part acceptance gate** on top of zero-shot classification:

1. **`min_score`** (default `0.35`): The winning capability must meet this minimum confidence floor.
2. **`min_margin`** (default `0.05`): The lead of the #1 capability over the #2 runner-up must be at least this wide.

The response returns `accepted`, `capability` (empty string if rejected), `confidence`, `margin`, and the ordered `alternatives` list so your UI can offer a quick "Did you mean …?" picker whenever `accepted` is `false`.

## Fast Language Identification (`classify.detect_language`)

`detect_language(text)` uses a dedicated trigram language detector (modeled on `whatlang`) rather than loading an embedding checkpoint. It responds in microseconds, requires no GPU or model download, and returns:

- **`language`**: ISO 639-1 two-letter code (`"en"`, `"nl"`, `"fr"`, `"de"`, `"zh"`, …), or `""` when undetermined.
- **`confidence`**: Reliability score in `[0, 1]`.
- **`alternatives`**: Up to two runner-up language candidates.

Use `detect_language` ahead of your embedding or translation pipeline to decide whether a fast English model (`Q2`/`Q4`) suffices or whether to route the text to a multilingual encoder (`Q6` or `Q5`).
