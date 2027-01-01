# Getting Started & 5-Minute Walkthrough

You can build, start, and test Blood Embedder in under five minutes. Once the daemon is running, the built-in **Embedder** happ in Hero Navigator (`hnav`) lets you check model readiness and experiment with live text right away — nothing you test in the Playground is persisted.

## Prerequisites

- **Platform:** Linux with an AVX2-capable CPU (AVX-512 VNNI accelerates 8-bit models automatically when present). It also builds and passes its tests on a Mac with Apple silicon; its speed there was not measured.
- **Disk space:** Approximately **3 GB** under `~/hero/var/blood_embedder/models` for all ten SHA-256-pinned models.
- **Hero environment:** `hero_router` and `hero_proc` running locally, with `blood_lib` checked out beside `blood_embedder`.

## Step 1: Build and Start the Service

From the `blood_embedder` repository root, compile, install `~/hero/bin/hembed`, and launch it under `hero_proc`:

```bash
make run
hembed --status
```

Exit code `0` confirms the daemon is running (`3` means stopped). On first start, `hembed` downloads the default model (`bekko-a8m`) first so you can embed text almost immediately, then fetches the remaining pinned checkpoints in the background.

## Step 2: Open the Embedder App in `hnav`

Launch the graphical Embedder app directly from the running binary or from the source folder:

```bash
hnav --app blood_embedder/embedder
# Or while developing the screens locally:
hnav --app services/hero_provider_embedder/happs2/embedder
```

The sidebar gives you three focused views:

- **Status** — live health badge (`ok`), models on disk, currently loaded embedders, process memory, and the footer connection indicator (`ready`).
- **Models** — quality-level table (`loaded` / `unloaded` / `missing`), call counters, idle timers, and every verified `.onnx` file on disk.
- **Playground** — interactive sandbox supporting **Embed**, **Compare**, **Classify**, and **Keywords** with a quality selector (`6 light` through `5 multilingual`).

## Step 3: Generate Your First Embedding

Click **Playground** in the sidebar (or the red **Playground** button on the Status header). Leave the mode on **Embed** and quality on **6 light**, type any sentence, and click **Run**.

<!-- mdbooklet:image width="100%" align="center" caption="Playground in Embed mode computing a 384-dimensional bekko-a8m vector for 'The quick brown fox' and displaying its leading float values" -->
![Playground Embed mode](./img/03_playground_embed.png)

Blood Embedder returns the model name (`bekko-a8m`), vector dimensionality (`384 dimensions`), and a preview of the first eight coordinates. The first call to any unloaded quality level warms the model into memory in a fraction of a second; subsequent calls return in a few milliseconds.

## Step 4: Compare Two Texts by Meaning

Switch the segmented control to **Compare**. Enter two phrases in **Text A** and **Text B** — even if they share few words — and click **Run** to compute their cosine similarity percentage.

<!-- mdbooklet:image width="100%" align="center" caption="Playground in Compare mode scoring semantic similarity between 'The quick brown fox' and 'A fast auburn fox' at 70%" -->
![Playground Compare mode](./img/04_playground_compare.png)

Because `bekko-a8m` is multilingual, you can also compare sentences across languages (for example English against Dutch, French, or German) without translating first.

## Step 5: Run Zero-Shot Classification

Select **Classify**. Add or remove candidate labels in the **Labels** tag input (press **Enter** to add a new tag) and click **Run**. Blood Embedder scores your text against every label and ranks the best match with a visual confidence bar.

<!-- mdbooklet:image width="100%" align="center" caption="Playground in Classify mode assigning 'The quick brown fox' to the 'animal' label against 'vehicle' and 'food'" -->
![Playground Classify mode](./img/05_playground_classify.png)

## Step 6: Extract Salient Keyphrases

Select **Keywords** and click **Run**. Blood Embedder generates candidate n-grams from your text, embeds them alongside the full passage, and uses Maximal Marginal Relevance (MMR) to return the highest-signal phrases without redundancy.

<!-- mdbooklet:image width="100%" align="center" caption="Playground in Keywords mode extracting ranked single-word and two-word keyphrases with relevance scores" -->
![Playground Keywords mode](./img/06_playground_keywords.png)

## Step 7: Try the CLI for Reranking, Entities & Language

Features beyond the four Playground modes — including **reranking**, **entity/PII extraction**, and **language detection** — are available directly from the `hembed` command line or over RPC:

```bash
# Vector output (one JSON float array per line)
hembed embed "a small boat"

# Semantic similarity between two languages
hembed similarity "a dog" "een hond"

# Cross-encoder reranking: best passage first
hembed rank "how do I pay?" "By card or cash." "We open at nine."

# Named entities and PII spans (label, text, confidence)
hembed entities "Ann Example lives in Ghent."

# Fast trigram language detection (ISO 639-1 code and confidence)
hembed language "Goedemorgen allemaal"
```

Next, read the [Feature Guides](./03_feature_guides/01_embeddings_and_reranking.md) to tune quality levels, packed vectors, clustering, deduplication, and PII scanning for your own applications.
