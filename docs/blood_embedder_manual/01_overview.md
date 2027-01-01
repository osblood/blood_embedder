# Overview & Capabilities

**`hembed` turns a text into numbers by what it means, so that a computer can see that a parka is a warm coat.** It does that on your own machine, with small AI models.

> **Part of Hero OS.** [Hero OS](https://bloodos.twin.tf/hero-os/) is all our apps together: one place to work for people and agents, on a machine that is yours. `hembed` is one of them.

## Why we made it

A computer compares letters. You search for "warm coat", and the page about a parka does not come up: it has no word in common with your question.

An AI model can help. It gives each text a place, as on a map: two texts about winter clothes lie side by side, and a tax form lies far away. That place is a row of some hundreds of numbers. The row is called a **vector**, and making it is called **embedding**. Our service in Rust needs ONNX Runtime, a library that you have to install. This one needs no library, and your texts do not have to go to a company.

## What it does

- **Search by meaning.** You ask in your own words, and find the page that answers it.
- **Put the best on top.** A second model reads your question beside each page that was found, and sorts them again.
- **Compare.** How much do these two texts say the same?
- **Sort into boxes.** Is this letter a complaint, a question or an order?
- **Make heaps.** Put a thousand answers together by subject, and find what is there twice.
- **Pull out names, private data and the words that matter most.**
- **See the language** of a text.

The window **Embedder** shows how it is doing, and has a place to play with your own texts:

<!-- mdbooklet:image width="100%" align="center" caption="Blood Embedder Status dashboard in Hero Navigator showing healthy readiness, 7 model files on disk, active loaded embedder, and memory usage" -->
![Blood Embedder Status dashboard](./img/01_status.png)

## How it fits together

<!-- mdbooklet:image width="100%" align="center" caption="A text goes in, numbers come back, and the models are on your own disk" -->
![Services, a window and apps made for OpenAI send a text to hembed, which reads AI models from disk and gives numbers back](svg/parts.svg)

1. Services and the command `hembed` ask it straight, over a socket. Agents and the window come through the router.
2. Apps that were made for the embeddings of OpenAI come over the web, when you open a door for them in `hproxy`. They get an answer in the form that they know.
3. `hembed` opens the right model from your disk, calculates, and gives the numbers back. A model that nobody uses for five minutes leaves the memory again.
4. It writes down how much was used, and not what you sent.
5. **It does not keep the numbers.** Who asked puts them in a database such as [hdb](https://bloodos.twin.tf/apps/hdb/), which finds what is near.

There are ten models. The one that it uses by default is small, and knows many languages. The window shows them all, and [this table](04_architecture.md) says what each is for:

<!-- mdbooklet:image width="100%" align="center" caption="Models screen listing quality levels (loaded vs. unloaded), call counts, idle timers, and verified ONNX model files on disk" -->
![Blood Embedder Models screen](./img/02_models.png)

## What makes it different

- **Your texts stay on your machine.** The models run there. The internet is needed only to fetch them.
- **No library to install.** It is one app of 2.5 MB, with an engine of our own that reads the model files as they are.
- **The same numbers as our Rust service, for most models.** What you stored with one can be searched with the other. Level 5, the model for 70 languages, is the exception: store those texts again.
- **More questions in a second than the Rust one.** One caller got 677 answers in a second, and 439 in Rust. With 8 callers it was 1,606 and 500. We measured that on 31 December 2026, in containers on a Ryzen 7 7700, while other work ran. That work slowed the Rust one more.

**ONNX Runtime can do more.** It runs models of many kinds. Our engine knows the six forms that these ten models have, and a model of another kind needs new code. The arithmetic itself is about as fast in both.

## How far it is

- **It works:** all 21 methods are written. In a comparison of 1,267 calls with the Rust one, 57 had another answer, each for a reason that we know.
- **On Linux it needs a processor with AVX2,** a set of fast instructions. On a Mac with Apple silicon it passes its tests, but its speed was not measured there.
- **The first start fetches about 3 GB** of models. It answers with each model as soon as that is there.
- **With all ten models in use it takes about 2.5 GB of memory of its own,** and more when you count the parts of the files that Linux can take back.

## Where to go

| You want to | Read |
|---|---|
| start it, and try it in the window | [Getting Started](02_getting_started.md) |
| choose a model, and search | [Embeddings, Packed Vectors & Reranking](03_feature_guides/01_embeddings_and_reranking.md) |
| compare texts, or sort them into boxes | [Similarity, Classification & Language Detection](03_feature_guides/02_similarity_and_classification.md) |
| make heaps, find names and private data | [Clustering, Keywords & Entity Extraction](03_feature_guides/03_clustering_keywords_and_entities.md) |
| know how it works, all models and all numbers | [Architecture & Performance](04_architecture.md) |
| look up a command, set limits, repair it | [CLI, Endpoints & Service Operations](05_cli_and_operations.md) |

At the end of this manual each method is drawn from its schema.
