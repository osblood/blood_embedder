"""The service as it runs on this Hero: its command line, a stop, a restart and a kill, many callers at the same time with
all models, and what it refuses. The texts are invented."""
import http.client, json, math, os, pathlib, signal, socket, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

HERO = pathlib.Path.home() / "hero"
BIN = str(pathlib.Path(os.environ.get("PATH_BIN", HERO / "bin")) / "hembed")
SOCKETS = HERO / "var/sockets/local"
SOCKET = SOCKETS / "blood_embedder/rpc_bin.sock"
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "compatibility_test"))
import texts


def run(*words, code=0):
    r = subprocess.run([BIN, *words], capture_output=True, text=True, timeout=60)
    assert r.returncode == code, f"hembed {' '.join(words)}: code {r.returncode}, not {code}: {r.stdout}{r.stderr}"
    return r.stdout.strip()


class Router(http.client.HTTPConnection):
    def __init__(self):
        super().__init__("x")

    def connect(self, to="hero_router/rpc.sock"):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(60)
        self.sock.connect(str(SOCKETS / to))

    def ask(self, domain, method, params, service="blood_embedder"):
        self.request("POST", f"/local/{service}/api/{domain}/rpc", json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}), {"content-type": "application/json"})
        return json.loads(self.getresponse().read())

    def call(self, domain, method, **request):
        a = self.ask(domain, method, {"request": request} if request else {})
        assert "result" in a, f"{method}: {a}"
        return a["result"]


def server_pid():
    out = subprocess.run(["pgrep", "-u", str(os.getuid()), "-f", r"(^|/)hembed --server"], capture_output=True, text=True).stdout.split()
    out = [p for p in out if os.readlink(f"/proc/{p}/ns/pid") == os.readlink("/proc/self/ns/pid")]  # not those in containers
    assert len(out) == 1, f"one server, not {out}"
    return int(out[0])


def until(what, test, seconds=30):
    end = time.time() + seconds
    while time.time() < end:
        try:
            if test():
                return
        except (AssertionError, OSError, http.client.HTTPException, ValueError):
            pass
        time.sleep(0.05)
    raise AssertionError(f"not in {seconds} s: {what}")


def works():
    v = Router().call("embed", "embed", texts=["a test"])["embeddings"][0]["values"]
    return len(v) == 384 and abs(math.sqrt(sum(x * x for x in v)) - 1) < 1e-4


def command_line():
    run("--status")
    assert "blood_embedder" in run("--health") or "ok" in run("--health")
    run("--nonsense", code=2)
    assert "similarity TEXT TEXT" in run("--help")
    assert len(json.loads(run("embed", "a test"))) == 384
    assert run("language", "Good morning to all of you, how are you today?").startswith("en")


def stop_and_start():
    run("--restart")
    until("it answers after a restart", works)
    run("--stop")
    assert not SOCKET.exists(), "a stopped server left its socket"
    run("--status", code=3)
    run("--start")
    until("it answers after a start", works)


def killed():
    old = server_pid()
    os.kill(old, signal.SIGKILL)
    until("hero_proc starts it again", lambda: server_pid() != old and works() and web("GET", "/v1/models")[0] == 200)


def many():
    """32 callers with all models at the same time: each answer is that of the same call alone."""
    some = texts.SENTENCES[:12]
    calls = [("embed", "embed", {"texts": some[k % 5:k % 5 + 4], "quality": k % 6 + 1}) for k in range(12)]
    calls += [("embed", "embed_long", {"texts": some[:2]}), ("embed", "rerank", {"query": some[0], "docs": [{"id": str(i), "text": t} for i, t in enumerate(some)]})]
    alone = [Router().call(d, m, **q) for d, m, q in calls]
    names = Router().ask("entities", "extract_entities", {"text": "Ann Example lives in Ghent and works for the Red Cross."})
    assert names["result"]["entities"], names

    def work(who):
        r = Router()
        for i in range(30):
            k = (who * 7 + i) % len(calls)
            d, m, q = calls[k]
            assert r.call(d, m, **q) == alone[k], f"another answer for call {k} beside others"
        return 30

    before = memory()
    with ThreadPoolExecutor(32) as pool:
        n = sum(pool.map(work, range(32)))
    first = memory()
    with ThreadPoolExecutor(32) as pool:
        n += sum(pool.map(work, range(32)))
    print(f"   {n} calls; memory {before} MB before, {first} MB after the first half, {memory()} MB after the second")
    assert memory() < first * 1.15 + 20, "the memory goes on growing"


def memory():
    return int([l for l in open(f"/proc/{server_pid()}/status") if l.startswith("VmRSS")][0].split()[1]) // 1024


def refused():
    r = Router()
    for q in ({"texts": ["x"] * 257}, {"texts": ["x"], "quality": 9}, {"texts": ["x" * 500_001]}):
        assert r.ask("embed", "embed", {"request": q})["error"]["code"] == -32602
    assert "error" in r.ask("embed", "no_such_method", {})
    assert works()


def web(verb, path, body=None, **headers):
    """A request of the web as a call: this service speaks no HTTP."""
    head = [{"name": k.replace("_", "-"), "value": v} for k, v in {"content_type": "application/json", **headers}.items()]
    a = Router().ask("http", "http_request", {"req": {"method": verb, "path": path, "headers": head, "body": list(b"" if body is None else json.dumps(body).encode())}})
    assert "result" in a, a
    return a["result"]["status"], json.loads(bytes(a["result"]["body"]) or "null")


def near(rows, got):
    return all(abs(a - b) < 1e-6 for x, y in zip(rows, got["data"], strict=True) for a, b in zip(x["values"], y["embedding"], strict=True))


def web_addresses():
    """The web addresses are the same models, also while a long call runs."""
    some = texts.SENTENCES[:4]
    status, got = web("POST", "/v1/embeddings", {"input": some})
    assert status == 200 and near(Router().call("embed", "embed", texts=some)["embeddings"], got)
    assert web("POST", "/v1/embeddings", {"input": "a"}, content_type="text/plain")[0] == 415
    assert not SOCKET.with_name("rest.sock").exists(), "there is a socket for HTTP"
    with ThreadPoolExecutor(33) as pool:
        long = [pool.submit(web, "POST", "/v1/rerank", {"query": some[0], "documents": texts.SENTENCES * 3}) for _ in range(8)]
        t = time.time()
        assert web("GET", "/health.json")[0] == 200 and time.time() - t < 0.5, "a long call holds up the others"
        same = list(pool.map(lambda _: web("POST", "/v1/embeddings", {"input": some}), range(200)))
        assert all(a == (200, got) for a in same) and all(f.result()[0] == 200 for f in long)


def through_a_door():
    """hero_proxy speaks HTTP for it: a visitor gets the vectors, within the limits of a stranger, and never our rights."""
    name, some = "test-blood-embedder.localhost", texts.SENTENCES[:4]
    hproxy = lambda *w: subprocess.run([str(pathlib.Path(BIN).with_name("hproxy")), *w], capture_output=True, text=True, timeout=60, check=True).stdout
    with socket.socket() as free:  # a listener of the test itself, that only this machine can reach
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    away = lambda listed, what, gone: [hproxy(gone, l.strip("* ").split()[0]) for l in hproxy(listed).splitlines() if what in l]

    def visit(verb, path, body=None, **headers):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
        c.request(verb, path, body if body is None else json.dumps(body), {"host": name, "content-type": "application/json", **{k.replace("_", "-"): v for k, v in headers.items()}})
        r = c.getresponse()
        return r.status, json.loads(r.read() or "null")

    try:
        hproxy("listen", f"127.0.0.1:{port}")
        hproxy("open", name, "blood_embedder")
        until("the door is open", lambda: visit("GET", "/health.json")[0] == 200)
        status, got = visit("POST", "/v1/embeddings", {"input": some})
        assert status == 200 and near(Router().call("embed", "embed", texts=some)["embeddings"], got), got
        status, r = visit("POST", "/v1/rerank", {"query": some[2], "documents": some})
        assert status == 200 and r["results"][0]["index"] == 2, r
        assert visit("GET", "/v1/models")[0] == 200 and visit("GET", "/nothing")[0] == 404 and visit("GET", "/v1/rerank")[0] == 405
        # A visitor who says to be somebody still has the limits of a stranger.
        big = {"input": ["x" * 3000] * 100}
        assert web("POST", "/v1/embeddings", big)[0] == 200
        for lie in ({}, {"x_hero_person": "ab" * 20}, {"x_hero_peer": "ab" * 32}):
            assert visit("POST", "/v1/embeddings", big, **lie)[0] == 429
    finally:
        away("doors", name, "close")
        away("listeners", f"127.0.0.1:{port}", "unlisten")
    assert name not in hproxy("doors")


def main():
    until("it answers", works)
    for part in (command_line, refused, web_addresses, through_a_door, many, stop_and_start, killed):
        t = time.time()
        part()
        print(f"ok {part.__name__} ({time.time() - t:.1f} s)", flush=True)
    log = subprocess.run([BIN, "--logs"], capture_output=True, text=True, timeout=60).stdout
    assert "trap" not in log, log[-2000:]


main()
