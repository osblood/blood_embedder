"""Takes the pinned model files of the Rust service (its config.rs names them) into the data folder of this one.

For tests and development; the service itself downloads what it misses. Nothing is written that does not have the pinned size and sha256."""
import hashlib, os, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

ENGINE = os.path.join(os.path.dirname(__file__), "../../hero_provider_embedder/crates/hero_provider_embedder_server/src/engine")
ROOT = os.path.expanduser("~/hero/var/blood_embedder/models")

def pinned():
    bases = dict(re.findall(r'pub const (\w+): &str =\s*"([^"]+)"', open(f"{ENGINE}/constants.rs").read()))
    text = open(f"{ENGINE}/config.rs").read()
    names = {"LIGHT_DIR": "bekko-embedding-v1-a8m", "MULTILINGUAL_DIR": "gte-multilingual-base", "reranker.dir()": "gte-multilingual-reranker-base",
             "MODERNBERT_LONG_DIR": "modernbert-embed-long", "NER_DIR": "bert-base-ner", "PII_DIR": "deberta-pii"}
    of_base = {"BAAI_SMALL": "bge-small", "QDRANT_SMALL": "bge-small", "BAAI_BASE": "bge-base", "QDRANT_BASE": "bge-base", "BEKKO_EMBED": names["LIGHT_DIR"],
               "GTE_ML_EMBED": names["MULTILINGUAL_DIR"], "GTE_ML_RERANKER": names["reranker.dir()"], "NOMIC_MODERNBERT_EMBED": names["MODERNBERT_LONG_DIR"],
               "DSLIM_BERT_NER": names["NER_DIR"], "ISOTONIC_PII": names["PII_DIR"]}
    for base, path, name, sha, size in re.findall(r'pinned\(\s*(\w+),\s*"([^"]+)",\s*"([^"]+)",\s*"([0-9a-f]{64})",\s*([\d_]+)', text):
        base = "GTE_ML_RERANKER" if base == "base" else base
        yield f"{bases[base]}/{path}", of_base[base], name, sha, int(size.replace("_", ""))

def get(entry):
    url, folder, name, sha, size = entry
    at = f"{ROOT}/{folder}/{name}"
    if os.path.exists(at) and os.path.getsize(at) == size:
        return f"have {folder}/{name}"
    os.makedirs(os.path.dirname(at), exist_ok=True)
    h, n = hashlib.sha256(), 0
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "model-fetch"}), timeout=60) as r, open(at + ".part", "wb") as f:
        while block := r.read(1 << 20):
            h.update(block); f.write(block); n += len(block)
    if n != size or h.hexdigest() != sha:
        os.remove(at + ".part")
        return f"WRONG {folder}/{name}: {n} bytes, {h.hexdigest()}"
    os.replace(at + ".part", at)
    return f"got {folder}/{name}"

todo = [e for e in pinned() if not (e[2] == "model.onnx" and e[1].startswith("gte-"))]  # the FP32 of gte is only for old processors
with ThreadPoolExecutor(3) as pool:
    for line in pool.map(get, todo):
        print(line, flush=True)
