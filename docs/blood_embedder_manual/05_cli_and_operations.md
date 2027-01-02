# CLI, Endpoints & Service Operations

Blood Embedder ships as a single binary (`hembed`) that serves both as the managed background daemon and as a fast command-line client.

## Command-Line Reference

### Standard Lifecycle Commands

| Command | Action |
|---|---|
| `hembed --server` | Run the daemon in the foreground (used by `hero_proc`) |
| `hembed --start` | Start the service through `hero_proc` |
| `hembed --stop` | Stop the running service cleanly |
| `hembed --restart` | Restart the service |
| `hembed --status` | Check health (exit code `0` = running, `3` = stopped) |
| `hembed --logs -n 100` | Print the last `100` log lines |
| `hembed --info` | Display embedded service metadata and build commit |

### Text-Understanding CLI Subcommands

Each subcommand connects to the local running `blood_embedder` daemon over its binary socket:

```bash
hembed embed TEXT [TEXT ...]          # One JSON vector line per input text
hembed similarity TEXT_A TEXT_B       # Cosine similarity score in [-1, 1]
hembed rank QUESTION DOC [DOC ...]    # Tab-separated "score\tdoc", best first
hembed entities TEXT                  # Tab-separated "label\ttext\tconfidence"
hembed language TEXT                  # Tab-separated "iso_code\tconfidence"
```

## Sockets and Network Endpoints

Blood Embedder listens on one Unix domain socket, `~/hero/var/sockets/local/blood_embedder/rpc_bin.sock`. It speaks no HTTP itself: `hero_router` and `hproxy` do that for it.

<!-- mdbooklet:avoid-break-start -->
| Interface | Address | Protocol & Consumers |
|---|---|---|
| Binary RPC | `~/hero/var/sockets/local/blood_embedder/rpc_bin.sock` | Native Hero binary RPC for Blood/Rust services and `hembed` CLI |
| Hero Router JSON-RPC | `http://127.0.0.1:9988/local/blood_embedder/api/<domain>/rpc` | JSON-RPC 2.0 over `hero_router` for all 7 domains |
| OpenAI web addresses | a name that `hproxy` opens, such as `https://embedder.example.org` | `POST /v1/embeddings`, `POST /v1/rerank`, `GET /v1/models`, `GET /health.json` |
<!-- mdbooklet:avoid-break-end -->

To wire `hero_router`'s AI provider layer (`ai_embed` and `ai_rerank`) to Blood Embedder, configure an AI connection with endpoint **`service:blood_embedder/rpc_bin`** and protocol **`openai`**.

### Example: Calling JSON-RPC via `hero_router`

```bash
curl -s http://127.0.0.1:9988/local/blood_embedder/api/similarity/rpc \
  -H 'Content-Type: application/json' \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "similarity",
    "params": {
      "request": { "a": "a small boat", "b": "een kleine boot", "quality": 6 }
    }
  }'
```

### Example: Calling the OpenAI addresses through `hproxy`

```bash
hproxy open embedder.example.org blood_embedder

curl -s https://embedder.example.org/v1/embeddings \
  -H 'Content-Type: application/json' \
  -d '{"model": "bekko-a8m", "input": ["Hello world"]}'
```

## Once for All Heroes of a Machine

The embedder keeps nothing of its callers: texts come in, vectors go out. On its disk are only the models, which are the same for everybody. So one can serve all Heroes of a machine. That saves each of them 3.3 GB of models, and the memory to run them.

Started with **`HERO_SHARED=on`** it works for callers of whom it cannot know who they are:

- **Who reaches the socket may use it.** It asks no router who is calling.
- **Nobody is an administrator.** `admin.status` and everything else for administrators is refused; `admin.health` answers.
- **A call is at most 4 MB**, and has a greatest number of texts.
- **No use is counted**, and the daily limits below do not hold. There is no limit for each Hero yet.

You do not set this by hand. The flow `hero_share` of the System SAL starts it in a container of its own, and `hero_make` with `shared=["blood_embedder"]` puts its socket in a Hero at the usual place, `sockets/local/blood_embedder`. See *Heroes in containers* in the manual of blood_system_sal.

## Model Storage & Integrity Verification

All model checkpoints live in `~/hero/var/blood_embedder/models` (or `$PATH_VAR/blood_embedder/models` when `PATH_VAR` is set).

- **Pinned downloads:** Every `.onnx`, `tokenizer.json`, and `config.json` file is downloaded from a commit-pinned URL and verified against its SHA-256 digest before activation.
- **Fast startup checks:** Verified digests are cached beside each file (`<file>.sha256`) keyed by file size and modification timestamp so restarts do not re-hash gigabytes of weights.
- **Retry on transient failure:** If a download fails due to offline networking, the background fetcher retries every 10 minutes while already-downloaded models continue serving immediately.

<!-- mdbooklet:page-break -->

## Settings, Usage Accounting & Rate Limits

Configuration is read from `hero_router`'s encrypted secrets store (shared with `hero_provider_embedder`). On startup, `hembed` creates any missing secret rows with empty defaults so administrators can discover and edit them via `lab secrets`.

<!-- mdbooklet:avoid-break-start -->
| Secret Key | Default | Refresh | Purpose |
|---|---|---|---|
| `HERO_PROVIDER_EMBEDDER_DB_INDEX` | `13` | Startup | `hero_db` database index for usage counters |
| `HERO_LIMIT_EMBEDDER_TEXTS` | `5000,50000` | 2 s | Daily text quota for external callers (`per_caller,global`) |
| `HERO_LIMIT_EMBEDDER_TEXTS__GROUP_NAMED` | `100000,1000000` | 2 s | Daily text quota for known/authenticated Hero callers |
| `HERO_LIMIT_EMBEDDER_RPM` | `60` | 2 s | Requests per minute for external callers |
| `HERO_LIMIT_EMBEDDER_RPM__GROUP_NAMED` | `600` | 2 s | Requests per minute for known Hero callers |
| `HERO_LIMIT_EMBEDDER_MAX_BYTES_PER_CALL` | `262144` (256 KB) | 2 s | Max payload size per call for external callers |
| `HERO_LIMIT_EMBEDDER_MAX_BYTES_PER_CALL__GROUP_NAMED` | `4194304` (4 MB) | 2 s | Max payload size per call for known Hero callers |
<!-- mdbooklet:avoid-break-end -->

### Access Control & Concurrency Rules

- **Local Hero apps and admins** have no rate limits.
- **Relayed calls** carrying `x-hero-*` or `x-proxy-*` headers are never granted admin privileges, always enforce caller limits, and receive `401` if only `x-hero-source` is supplied.
- **Visitors of an `hproxy` door** count as one stranger together: they share one set of limits, whatever their headers say.
- **Resilience when `hero_db` is offline:** Inference calls continue normally; usage records are simply skipped until `hero_db` returns.

## Troubleshooting

<!-- mdbooklet:avoid-break-start -->
| Symptom | Likely Cause | Fix |
|---|---|---|
| `Embedder not available ... not on disk yet` (`-32001` / HTTP `503`) | Requested model is still downloading in the background | Check progress on the **Status** / **Models** screen or via `admin.status`, or switch to default `quality = 6` |
| `quality N is not a quality level` (`-32602`) | Passed a quality outside `1`–`6` | Use `1`..`6`, or omit `quality` to default to `6` |
| HTTP `415` on `/v1/...` | Missing `Content-Type: application/json` header | Add `-H 'Content-Type: application/json'` |
| HTTP `503` for callers from outside | The limits cannot be read from `hero_router`, or a `HERO_LIMIT_*` secret is invalid | Inspect `limits_errors` in `admin.status` and retry with backoff |
| `hembed --status` returns `3` | Daemon is not running | Run `hembed --start` or `make run`, then inspect `hembed --logs -n 100` |
<!-- mdbooklet:avoid-break-end -->
