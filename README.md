# Blood Embedder

**Texts as numbers, by what they mean: vectors for search, reranking, similarity, classification, clusters, keywords, and names and private data in a text, all on this machine.** It is `hero_provider_embedder`, written again in the language Blood, with an engine of our own in place of ONNX Runtime. The program is `hembed`, the service is `blood_embedder`.

> **It runs beside the Rust `hero_provider_embedder`**, with a socket, a name and model files of its own. Its vectors are those of the Rust one, so what is stored with one can be searched with the other (see [What differs from Rust](#what-differs-from-rust) for level 5).

## Quick start

Linux with a processor that has AVX2, or a Mac with Apple silicon, where it builds and passes its tests but was not measured. And [blood_lib](https://forge.ourworld.tf/blood_code/blood_lib) next to this checkout.

```bash
make run                         # builds, installs ~/hero/bin/hembed, and starts it under hero_proc
hembed embed "a small boat"      # the vector
hembed similarity "a dog" "een hond"
hembed rank "how do I pay?" "By card or cash." "We open at nine."
hembed entities "Ann Example lives in Ghent."
hembed language "Goedemorgen allemaal"
hembed --status                  # exit code 0: it runs, 3: it does not
```

The first start downloads the models, about 3 GB, into `~/hero/var/blood_embedder/models`. Each file has a pinned address and sha256 (`lib/engine/pins.blood`, those of the Rust service). It answers at once with each model that is there. A model is opened at its first call, in 20 to 350 ms, and closed after 5 minutes without calls.

Programs call it through `hero_router` as JSON, `/local/blood_embedder/api/<domain>/rpc`, or on `rpc_bin.sock` with a client made from `services/hero_provider_embedder/oschemas`: the contract is that of `hero_provider_embedder`.

## What it has

All 21 methods of the seven domains: `admin`, `classify`, `cluster`, `embed`, `entities`, `keywords`, `similarity`.

| Level | Model | Numbers | For |
|---|---|--:|---|
| 1, 2 | bge-small, 16 and 32 bits | 384 | English, fast |
| 3, 4 | bge-base, 16 and 32 bits | 768 | English, better |
| 5 | gte-multilingual-base, 8 bits | 768 | 70 languages, best |
| **6** | bekko-a8m, 32 bits | 384 | many languages, small and fastest: the default |
| `embed_long` | modernbert-embed-long, 32 bits | 768 | texts of up to 8,192 tokens |
| `rerank` | gte-multilingual-reranker-base, 8 bits | a score | which passage answers the question |
| `extract_entities` | bert-base-NER and deberta-ai4privacy | labels | names, and private data |

## The web addresses

For programs that speak the API of OpenAI. **The service has no HTTP of its own:** the addresses are the domain `http` on `rpc_bin.sock`, and `hproxy` ([blood_proxy](https://forge.ourworld.tf/blood_code/blood_proxy)) speaks HTTP for it. One command gives them a name on the web:

```bash
hproxy open embedder.example.org blood_embedder
```

| | |
|---|---|
| `POST /v1/embeddings` | `model` (none: the default), `input` (a text or a list), `encoding_format` (`float` or `base64`), `dimensions` (only the model's own) |
| `POST /v1/rerank` | `query`, `documents` (texts, or objects with a `text`), `top_n` |
| `GET /v1/models` | the names, also `text-embedding-3-small` (level 2) and `text-embedding-3-large` (level 4) |
| `GET /health.json` | whether it runs |

**All visitors of a door are one stranger together:** 60 calls a minute, 5,000 texts a day and 256 KB a call (see the settings below), whatever they write in their headers. Without a door nobody from outside comes in. A program of this Hero has no limits.

An AI connection of `hero_router` uses them with the endpoint `service:blood_embedder/rpc_bin` and the protocol `openai`; its functions `ai_embed` and `ai_rerank` then come here. This needs a `blood_router` of 31 December 2026 or later.

## Screens

The program carries the happ `embedder`: status, models, and a playground for vectors, similarity, classification and keywords.

```bash
hnav --app blood_embedder/embedder                                    # from the running program
hnav --app services/hero_provider_embedder/happs2/embedder            # from this folder, while you change it
```

They came from `hero_provider_embedder` and are ours now: change them in `happs2`, then `make screens` copies them to `happs`, for the Rust Navigator. `make contract` leaves them alone.

## Settings

Secrets of the Hero in `hero_router`, the same as for the Rust service: `HERO_PROVIDER_EMBEDDER_DB_INDEX` (13), the database of `hero_db` for what was used, read at the start; and the limits for callers from outside, `HERO_LIMIT_EMBEDDER_TEXTS`, `_RPM` and `_MAX_BYTES_PER_CALL`, each also with `__GROUP_NAMED`, read every 2 seconds. This Hero and its admins have no limits.

When `hero_db` does not answer, the calls go on and what was used is not written down.

## How it is made

| Library | What |
|---|---|
| `lib/tokens` | from text to tokens as each `tokenizer.json` says: WordPiece, Unigram and BPE, with their normalizers |
| `lib/onnx_file` | reads the weights from the pinned model files, as they are (with `proto` of Blood) |
| `lib/tensor` | arithmetic: products of matrices in 32 and 8 bits, softmax, gelu, layer norm (with `std.simd`) |
| `lib/encoder` | the six forms of model, from tokens to a row of numbers for each |
| `lib/engine` | which models there are, their files, when they are in memory, what they answer. The service `Engine` is what the rest sees: another engine can stand behind it |
| `lib/meaning` | similarity, clusters, duplicates, keywords, small vectors: from vectors only |
| `lib/language` | which language a text is in (the trigrams of whatlang) |
| `lib/limits` | the limits for callers |
| `server/` | the 21 methods, the books of what was used, the command line |

### Why an engine of our own

- **No library to install.** The Rust service needs `libonnxruntime.so` on the machine. This is one program of 2.5 MB.
- **The same files, so the same vectors.** We read the weights out of the same ONNX files. Nothing is converted, and the sha256 of each stays the pinned one.
- **Six forms, not all of ONNX.** The ten model files are the same thing, a text encoder, in six forms. `lib/encoder` has these six, written by hand, with the steps joined that belong together. There is no general runner of ONNX graphs, and a model of another kind needs code.
- **Each text alone.** No text is filled up to the length of the longest beside it. The longest go first, one on each thread; when there are fewer texts than threads, all threads work on one text.

`gguf`, `blas` and `kmeans` of Blood were looked at and not used: our files are not GGUF, `blas` needs a library on the machine, and the clusters must be those of the Rust service.

**One file is not Blood:** `lib/tensor/quick.c`, 76 lines of C. The models of 8 bits need an instruction (AVX-512 VNNI) that Blood only makes in a program that runs on no other processor. The file has it in two functions, used when the processor can. Without them the same sums come from Blood code, about half as fast. A test holds both against each other.

`lib/tensor/kernels.blood` and the tables in `lib/tokens` and `lib/language` are written by the programs in `scripts/`. Change those.

## Tests

| | |
|---|---|
| `make check` | the unit tests and lint |
| `make test-screens` | every page opened, and each way of the playground used |
| `make test-integration` | the installed service: stop, restart, kill -9, 32 callers at once with all models, and whether memory goes on growing |
| `make test-compat` | 1,267 calls of all methods to the Rust one and ours, each in a container. It needs the Rust program, `lab_rust build . --release --package hero_provider_embedder_server` in `../hero_provider_embedder`, and `target/ort/libonnxruntime.so` 1.25.0 |
| `make performance` | both in turn, in containers |

## What differs from Rust

In the comparison of 31 December 2026: 1,267 calls, 57 with another answer, each for a reason below.

| Vectors, one text in one place each | Compared | Lowest cosine with Rust | Middle |
|---|--:|--:|--:|
| Levels 2, 4 and 6, and `embed_long` (32 bits) | 469 | 1.0000000 | 1.0000000 |
| Level 1 (16 bits) | 150 | 0.99995 | 0.99998 |
| Level 3 (16 bits) | 150 | 0.99982 | 0.99998 |
| **Level 5 (8 bits)** | 150 | **0.925** | 0.973 |

- **Level 5 and the reranker give somewhat other numbers.** These models round to 8 bits by the largest number in the call. Rust rounds all texts of a call together, so the same text gets another vector beside other texts (down to 0.956 with itself). Ours is always the same, and lies nearer to what ONNX Runtime gives for a text or pair alone. **What was stored at level 5 by the Rust service is best embedded again.**
- Levels 1 and 3: Rust calculates with 16 bits, we with the same weights in 32.
- `deduplicate` with the threshold 1.0 finds all equal texts. Rust misses some by a rounding.
- `detect_language`: when several languages fit equally badly (sure: 0), another one can come first.
- No separate worker processes: `mem_info` lists none. `ort_info` says that ONNX Runtime is not installed.
- What was used is written under the name `blood_embedder`, once a second.
- Names, private data and all error codes and texts were the same in every call.

## How fast it is

Measured on 31 December 2026 on a Ryzen 7 7700: each service in a container with `hero_router`, both on the processors 0-7, called in turn, the middle of four rounds of 3 seconds. No answer was wrong. **Other work ran on the machine** (load 7.1 at the start), and ONNX Runtime suffers more from that than we do, because its threads wait for each other.

`×8` is the number of callers. A question is one sentence, a passage six.

| Case × callers | a second: Rust | Blood | | p50 ms: Rust | Blood | p99 ms: Rust | Blood | CPU ms: Rust | Blood |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| A question, level 6 ×1 | 439.4 | 676.7 | 1.5× | 2.2 | 1.4 | 5.1 | 2.1 | 17.8 | 5.6 |
| A question, level 6 ×8 | 499.7 | 1,605.9 | 3.2× | 15.4 | 4.8 | 38.4 | 8.3 | 15.5 | 4.2 |
| A question, level 6 ×32 | 481.5 | 1,813.7 | 3.8× | 64.8 | 16.8 | 192.3 | 36.7 | 16.1 | 4.0 |
| 32 passages, level 6 ×1 | 5.4 | 17.3 | 3.2× | 177.8 | 56.2 | 231.0 | 68.2 | 1067.7 | 432.4 |
| 32 passages, level 6 ×8 | 5.3 | 17.2 | 3.3× | 1394.0 | 437.4 | 1586.5 | 769.2 | 1138.3 | 460.3 |
| 32 passages, level 1 ×1 | 3.8 | 5.4 | 1.4× | 272.0 | 182.0 | 303.1 | 218.7 | 2103.8 | 1425.9 |
| 32 passages, level 2 ×1 | 3.3 | 4.9 | 1.5× | 307.3 | 201.4 | 357.1 | 230.8 | 2425.5 | 1555.0 |
| 32 passages, level 3 ×1 | 0.8 | 1.3 | 1.7× | 1252.2 | 796.4 | 1486.7 | 837.4 | 10470.0 | 5912.5 |
| 32 passages, level 4 ×1 | 0.9 | 1.2 | 1.3× | 1105.6 | 832.1 | 1179.3 | 842.6 | 8600.0 | 6150.0 |
| 32 passages, level 5 ×1 | 2.4 | 3.4 | 1.5× | 416.0 | 291.5 | 454.2 | 313.5 | 3355.0 | 2240.5 |
| A question, level 5 ×1 | 170.3 | 171.2 | 1.0× | 5.6 | 5.6 | 10.8 | 8.5 | 46.3 | 24.4 |
| A text of about 3,000 tokens, long ×1 | 0.1 | 0.4 | 3.3× | 8939.6 | 2834.9 | 8939.6 | 2834.9 | 62405.0 | 20520.0 |
| Rank 20 passages ×1 | 6.1 | 7.8 | 1.3× | 161.4 | 126.9 | 188.9 | 160.7 | 1311.8 | 905.0 |
| Names and private data ×1 | 13.7 | 15.3 | 1.1× | 72.8 | 64.1 | 96.3 | 96.3 | 375.2 | 402.6 |
| Keywords ×1 | 5.4 | 66.6 | 12.4× | 184.0 | 14.8 | 290.3 | 20.3 | 1481.0 | 101.2 |
| Classify, 4 labels ×1 | 176.5 | 348.9 | 2.0× | 5.5 | 2.8 | 9.8 | 4.1 | 44.7 | 12.5 |

What makes the difference is mostly how the work is cut: Rust fills texts up to the longest beside them and lets one call at a time use a model. **The arithmetic itself is about as fast as that of ONNX Runtime**: one text at a time, without a service around it, takes from 0.7 to 1.2 times as long. We are the slower one there for texts of 77 to 200 tokens at level 3 (up to 18%) and in the long model (up to 14%). With fewer than 8 processors the Rust service becomes 2 to 3 times slower than in this table, for it always makes a thread for each core.

| Memory in MB | Rust, own | Blood, own | Rust, all | Blood, all |
|---|--:|--:|--:|--:|
| Just started | 5 | 1 | 22 | 5 |
| One question at level 6 | 274 | 60 | 315 | 111 |
| All ten models in memory | 4,373 | 2,491 | 4,533 | 3,273 |
| After the measurement | 6,035 | 2,953 | 6,206 | 4,658 |

"All" also counts the parts of the model files that are mapped, which Linux can take back at any time. The program is 2.5 MB; Rust 22.0 MB and `libonnxruntime.so`.

## Licence

Apache License 2.0, copyright 2026 Incubaid NV, Belgium: [LICENSE](LICENSE), [NOTICE](NOTICE). Parts follow whatlang (MIT) and the tokenizers of Hugging Face (Apache 2.0): see the notice too. The models are not in this repo, and each has its own licence.
