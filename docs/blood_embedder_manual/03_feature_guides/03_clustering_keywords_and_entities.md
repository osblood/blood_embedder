# Clustering, Keywords & Entity Extraction

Beyond search and routing, Blood Embedder includes built-in workflows for organizing collections of documents (`cluster`), surfacing salient phrases (`keywords`), and spotting named entities or sensitive personal data (`entities`).

## Clustering Texts (`cluster.cluster`)

Pass a batch of strings to `cluster.cluster` to group semantically related items together. Every cluster returns its `member_indices` (positions into your input list), `size`, and up to **3 `representatives`** — the items closest to the cluster centroid, which make ideal samples when summarizing or naming each group.

Choose the algorithm that fits your dataset via `method`:

<!-- mdbooklet:avoid-break-start -->
| Algorithm | Tuning Parameters | Default Behavior | Best For |
|---|---|---|---|
| `kmeans` (default) | `k` (target cluster count) | `k = ceil(sqrt(N))` | Partitioning a batch into a known or balanced number of themes |
| `agglomerative` | `threshold` (cosine distance cut, `[0, 2]`) | `threshold = 0.5` | Natural topic groupings when you do not know how many clusters exist |
| `dbscan` | `eps` (radius `[0, 2]`), `min_pts` (core neighbors) | `eps = 0.3`, `min_pts = 2` | Finding dense clusters while isolating outliers in the `noise` array |
<!-- mdbooklet:avoid-break-end -->

## Near-Duplicate Detection (`cluster.deduplicate`)

`cluster.deduplicate` wraps agglomerative clustering behind a single intuitive knob: **`threshold`**, the minimum cosine similarity required to treat two texts as duplicates (for example `0.90` for paraphrases or `0.98` for near-identical copies).

The response separates your batch into:

- **`groups`**: Sets of 2 or more duplicates, each naming one centroid-nearest `representative` to keep alongside all `member_indices`.
- **`unique`**: Indices of singleton texts with no duplicates above `threshold`.

At `threshold = 1.0`, Blood Embedder cleanly groups all identical texts without floating-point misses.

## Keyphrase Extraction (`keywords.keywords`)

`keywords.keywords` implements KeyBERT-style phrase extraction using your selected quality level (default `6`):

1. Extracts candidate unigrams and multi-word n-grams up to `ngram_max` (default `2`, capped at `5`).
2. Embeds the full input text alongside every candidate phrase in one pass.
3. Ranks phrases using **Maximal Marginal Relevance (MMR)** controlled by `diversity` in `[0, 1]`:
   - `diversity = 0.0` favors pure relevance to the whole document (may return overlapping phrases).
   - `diversity = 0.5` (recommended) balances relevance and topic breadth.
   - `diversity = 1.0` maximizes phrase distinctness across sub-topics.
4. Returns up to `top_k` (default `10`) lowercased `ScoredKeyword` entries with cosine scores in `[0, 1]`.

## Named Entities & PII Detection (`entities.extract_entities`)

`entities.extract_entities(text)` runs two complementary token-classification models in one call and merges their spans in document order:

- **`bert-base-ner`** — identifies general named entities: `PERSON`, `ORG`, `LOCATION`, and `MISC`.
- **`deberta-ai4privacy`** — detects personally identifiable and financial information across 50+ privacy classes, normalized into clean Hero labels:
  - `PII_PERSON`, `PII_EMAIL`, `PII_PHONE`, `PII_ADDRESS`, `PII_CREDIT_CARD`, `PII_IP`, `PII_*`
  - `DATE`, `TIME`, and `MONEY`

Each `ExtractedEntity` includes the matched substring `text`, normalized `label`, `confidence` in `[0, 1]`, and exact **UTF-8 byte offsets `[start, end)`** into your original string — making it straightforward to highlight, mask, or redact sensitive spans before sending text to an external AI model or storing it in logs.

> **Graceful partial availability:** If only one of the two token-classification checkpoints has finished downloading, `extract_entities` still answers using the available model and reports which model(s) ran in the `model` field (e.g. `"bert-base-ner+deberta-ai4privacy"` when both are active).
