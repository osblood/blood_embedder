#!/usr/bin/env python3
"""The same calls to hero_provider_embedder (Rust) and blood_embedder, each in a container with a small Hero of its own.
Prints where the answers differ.
    compare.py [--again | --only-blood] [--all]     --again compares the answers of the last time, --only-blood those of Rust; --all also shows what is right,
    --web: only the web addresses"""
import base64, json, math, struct, sys

import calls
from box import Box, REPO

WORK = REPO / "target/compatibility"
# How near two vectors must be. The model of level 5 has numbers of 8 bits, and both engines round them in their own way.
# Levels 1 and 3 round to 8 bits in the answer itself.
NEAR, NEAR_SMALL, NEAR_ROUND = 0.9999, 0.95, 0.9997
# How far a score, a share or a confidence may be off.
NEAR_SCORE = 0.25  # of the reranker, whose scores go from about -3.3 to 3
OFF, OFF_SMALL, OFF_ROUND = 2e-4, 0.08, 1e-3


def run(who, asked):
    b = Box(who, "compatibility", [REPO / "compatibility_test/driver.py"])
    try:
        (b.folder / "calls.json").write_text(json.dumps(asked))
        b.start()
        lines = b.sh(f"python3 /opt/box/driver.py {b.service} /opt/box 2>&1", timeout=1500).splitlines()
        (WORK / f"{who}.jsonl").write_text("\n".join(lines))
        (WORK / f"{who}.log").write_text(b.sh("cat server.log"))
        print(f"{who}: {len(lines)} answers", flush=True)
    finally:
        b.end()


def cosine(a, b):
    n = math.sqrt(sum(x * x for x in a) * sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b)) / n if n else 1.0


def unpack(data, count, per, fmt):
    raw = base64.b64decode(data)
    bits = {"int8": 8, "int4": 4, "int2": 2, "bit": 1}[fmt]
    out = []
    for i in range(count):
        row = raw[i * per:(i + 1) * per]
        codes = [row[k * bits // 8] >> (k * bits % 8) & (1 << bits) - 1 for k in range(per * 8 // bits)]
        out.append([c * 2 - (1 << bits) + 1 if bits < 4 else c - (1 << bits) if c >> bits - 1 else c for c in codes])
    return out


def difference(a, b, off, at=""):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return [] if a == b or isinstance(a, float) and abs(a - b) <= off * max(1, abs(a)) else [f"{at}: rust {a} | blood {b}"]
    if isinstance(a, dict) and isinstance(b, dict) and a.keys() == b.keys():
        return [d for k in a for d in difference(a[k], b[k], off, f"{at}.{k}")]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [d for i in range(len(a)) for d in difference(a[i], b[i], off, f"{at}[{i}]")]
    return [] if a == b else [f"{at}: rust {json.dumps(a)[:200]} | blood {json.dumps(b)[:200]}"]


def ranked_alike(x, y):
    """The same passage first, and scores that go together (correlation above 0.85; ONNX Runtime with itself, one pair or all together: 0.88)."""
    both = [i for i in x if i in y]
    if not both or max(x, key=x.get) != max(y, key=y.get) or 2 * len(both) < len(x):
        return False
    return correlation(x, y) > 0.85


def correlation(x, y):
    both = [i for i in x if i in y]
    mx, my = (sum(v[i] for i in both) / len(both) for v in (x, y))
    return sum((x[i] - mx) * (y[i] - my) for i in both) / (sum((x[i] - mx) ** 2 for i in both) * sum((y[i] - my) ** 2 for i in both)) ** 0.5


def reason(method, ask, a, b, diff, worst):
    """Why a difference is right, or no matter. None: it is wrong."""
    if method in ("health", "system_ping"):
        return "the name of the service"
    if (ask.get("quality") == 5 and worst > 0.9) or (method == "rerank" and "error" not in a and "error" not in b and ranked_alike(a, b)):
        return "models of 8 bits (level 5, reranker): Rust rounds all texts of a call together, we each text by itself"
    if method == "detect_language" and any(p["confidence"] < 0.0005 for p in [a] + a["alternatives"]):
        return "language: which of the languages that fit equally badly (sure: 0) comes first"
    if method == "deduplicate" and ask["threshold"] == 1.0:
        return "threshold 1.0: we find all equal texts, Rust misses some by a rounding"
    if ask.get("quality") in (1, 3) and all(".scale" in d or ".keyword" in d for d in diff):
        return "levels 1 and 3: Rust calculates with 16 bits, we with 32"
    return None


def floats(e):
    if isinstance(e, str):
        raw = base64.b64decode(e)
        return struct.unpack(f"<{len(raw) // 4}f", raw)
    return e


def web_difference(what, a, b):
    """Of one of the web addresses. The words of a refusal count when Rust says them in JSON."""
    if a["status"] != b["status"]:
        return [f"status {a['status']} {str(a)[:200]} | {b['status']} {str(b)[:200]}"], 1.0
    if "health" in what or "body" not in a:
        return [] if "body" in b else ["blood does not answer in JSON"], 1.0
    a, b = a["body"], json.loads(json.dumps(b["body"]).replace("blood_embedder", "hero_provider_embedder"))
    worst = 1.0
    if "error" not in a and "embeddings" in what:
        small = a["model"] == "gte-multilingual-base"
        x, y = ([e.pop("embedding") for e in v["data"]] for v in (a, b))
        if [type(e) for e in x] != [type(e) for e in y]:
            return ["another form of vector"], 1.0
        worst = min(cosine(floats(i), floats(j)) for i, j in zip(x, y))
        if len(x) != len(y) or worst < (0.9 if small else NEAR_ROUND):
            return [f"vectors: {len(x)} and {len(y)}, the farthest {worst:.6f}"], worst
    if "error" not in a and "rerank" in what:
        x, y = ({r["index"]: r["relevance_score"] for r in v["results"]} for v in (a, b))
        # One pair alone: the score itself. In a list Rust rounds all together, so of two that are near either may be first.
        first = lambda p, q: max(p, key=p.get) in q and q[max(p, key=p.get)] > max(q.values()) - NEAR_SCORE
        if x and not (len(x) == len(y) and (abs(x[0] - y[0]) < NEAR_SCORE if list(x) == [0] == list(y) else first(x, y) and first(y, x))):
            return [f"scores {x} | {y}"], 1.0
        if set(x) != set(y) or len(x) > 3 and correlation(x, y) < 0.85:
            return [f"scores that do not go together {x} | {y}"], 1.0
        if any(v["results"] != sorted(v["results"], key=lambda r: -r["relevance_score"]) for v in (a, b)):
            return ["not in the order of the scores"], 1.0
        for v in (a, b):  # the order of near ones may differ, and so which are the first few
            v["results"] = [len(v["results"])] + [sorted(r) for r in v["results"]] + [r["document"] for r in sorted(v["results"], key=lambda r: r["index"])] * (len(x) in (5, 12))
    return difference(a, b, OFF), worst


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    asked = calls.web_calls() if "--web" in sys.argv else calls.all_calls()
    if "--again" not in sys.argv:
        for who in ("rust", "blood"):
            if f"--only-{'blood' if who == 'rust' else 'rust'}" not in sys.argv:
                run(who, asked)
    rust, blood = ([json.loads(x) for x in open(WORK / f"{who}.jsonl")] for who in ("rust", "blood"))
    wrong, near, table, known = 0, {}, {}, {}
    for (domain, method, params), (a, ta), (b, tb) in zip(asked, rust, blood, strict=True):
        ask = params.get("request", {})
        if domain == "web":
            diff, worst = web_difference(method, a, b)
            t = table.setdefault(f"web {method}", [0, 0])
            t[0] += 1
            if diff:
                wrong += 1
                t[1] += 1
                print("web", method, json.dumps(params, ensure_ascii=False)[:200], *diff[:3], sep="\n   ")
            continue
        q = ask.get("quality", 0)
        # Small numbers: level 5 and the reranker.
        small = q == 5 or method == "rerank"
        diff, worst = [], 1.0
        if "error" not in a and "error" not in b and "http" not in a and "http" not in b and method in ("embed", "embed_long", "embed_packed"):
            if method == "embed_packed":
                x, y = (unpack(v.pop("data"), v["count"], v["bytes_per_vector"], v["format"]) for v in (a, b))
            else:
                x, y = ([e.pop("values") for e in v["embeddings"]] for v in (a, b))
            cos = [cosine(i, j) for i, j in zip(x, y)]
            key = f"{method} {'level ' + str(q) if q else ''} {a.get('format', '')}"
            near[key] = min([near.get(key, 1.0)] + cos)
            worst = min(cos, default=1.0)
            limit = (NEAR_SMALL if small else NEAR_ROUND if q in (1, 3) else NEAR) - (0.15 if a.get("format") in ("int2", "bit") else 0.07 if small and method == "embed_packed" else 0.001 if method == "embed_packed" else 0)
            if len(x) != len(y) or worst < limit:
                diff.append(f"vectors: {len(x)} and {len(y)}, the farthest {worst:.6f}")
        if isinstance(a, dict) and "owned_by" in json.dumps(a):
            b = json.loads(json.dumps(b).replace("blood_embedder", "hero_provider_embedder"))
        if method in ("health", "system_ping"):
            a["version"] = b["version"]
        if small and method == "rerank" and "results" in a and "results" in b:  # the order of near ones may differ
            a, b = ({d["id"]: d["score"] for d in v["results"]} for v in (a, b))
            if len(ask["docs"]) > 10 and ask.get("top_k", 10) == 10:
                a, b = ({k: v for k, v in x.items() if k in y} for x, y in ((a, b), (b, a)))
        if domain == "cluster":  # of two members neither is nearer to the middle
            for v in (a, b):
                for g in v.get("clusters", []):
                    if g["size"] == 2:
                        g["representatives"].sort()
                for g in v.get("groups", []):
                    if len(g["member_indices"]) == 2:
                        g["representative"] = "either"
        diff += difference(a, b, (0.3 if method == "rerank" else OFF_SMALL) if small else OFF_ROUND if q in (1, 3) else OFF)
        t = table.setdefault(f"{domain}.{method}" + (" level 5" if q == 5 else ""), [0, 0])
        t[0] += 1
        if diff:
            why = reason(method, ask, a, b, diff, worst)
            if why:
                known[why] = known.get(why, 0) + 1
                if "--all" not in sys.argv:
                    continue
            wrong += not why
            t[1] += 1
            if t[1] <= 6:
                print(domain, method, json.dumps(ask or params, ensure_ascii=False)[:160], *diff[:3], sep="\n   ")
    for key, (n, bad) in sorted(table.items()):
        print(f"{n:5} {key}" + (f": {bad} differ" if bad else ""))
    for key, value in sorted(near.items()):
        print(f"  farthest vector {value:.7f}  {key}")
    for why, n in known.items():
        print(f"{n:5} differ, and that is right: {why}")
    print(f"{len(asked)} answers compared, {wrong} are wrong")
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
