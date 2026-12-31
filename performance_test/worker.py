"""In the container: one case, by so many callers for so many seconds. Prints how many calls were good, and how long they took.

    worker.py SERVICE CASE CALLERS SECONDS
"""
import http.client, json, os, random, socket, sys, threading, time

sys.path.insert(0, "/opt/box")
import texts

SERVICE, CASE, CALLERS, SECONDS = sys.argv[1], json.loads(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])


class Line(http.client.HTTPConnection):
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(120)
        self.sock.connect("/root/hero/var/sockets/local/hero_router/rpc.sock")


def request(rng):
    """No two calls have the same text."""
    def text(n): return " ".join(rng.choice(texts.SENTENCES) for _ in range(n)) + f" {rng.randrange(10**6)}"
    kind, level = CASE["kind"], CASE.get("level", 6)
    if kind == "embed": return "embed", "embed", {"texts": [text(CASE["sentences"]) for _ in range(CASE["texts"])], "quality": level}
    if kind == "long": return "embed", "embed_long", {"texts": [text(CASE["sentences"])]}
    if kind == "rerank": return "embed", "rerank", {"query": text(1), "docs": [{"id": str(i), "text": text(3)} for i in range(20)]}
    if kind == "keywords": return "keywords", "keywords", {"text": text(6), "top_k": 8}
    if kind == "classify": return "classify", "classify", {"text": text(1), "labels": [{"name": n, "description": "", "examples": []} for n in ("money", "travel", "food", "health")]}
    if kind == "entities": return "entities", "extract_entities", text(4)


done, wrong, lock = [], [], threading.Lock()
end = time.perf_counter() + SECONDS


def caller(who):
    rng, line, mine = random.Random(who * 1000 + int(time.time())), Line("x"), []
    while time.perf_counter() < end:
        domain, method, q = request(rng)
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": {"text": q} if isinstance(q, str) else {"request": q}})
        t = time.perf_counter()
        line.request("POST", f"/local/{SERVICE}/api/{domain}/rpc", body, {"content-type": "application/json"})
        got = line.getresponse().read()
        mine.append(time.perf_counter() - t)
        if b'"result"' not in got[:4000] and b'"result"' not in got[-100:]: wrong.append(got[:300].decode())
    with lock: done.extend(mine)


began = time.perf_counter()
all_callers = [threading.Thread(target=caller, args=(i,)) for i in range(CALLERS)]
for t in all_callers: t.start()
for t in all_callers: t.join()
took = time.perf_counter() - began
done.sort()
print(json.dumps({"per_second": len(done) / took, "calls": len(done), "p50_ms": done[len(done) // 2] * 1000, "p99_ms": done[int(len(done) * 0.99)] * 1000, "wrong": len(wrong), "sample": wrong[:1]}))
