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

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(60)
        self.sock.connect(str(SOCKETS / "hero_router/rpc.sock"))

    def ask(self, domain, method, params):
        self.request("POST", f"/local/blood_embedder/api/{domain}/rpc", json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}), {"content-type": "application/json"})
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
    until("hero_proc starts it again", lambda: server_pid() != old and works())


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


def main():
    until("it answers", works)
    for part in (command_line, refused, many, stop_and_start, killed):
        t = time.time()
        part()
        print(f"ok {part.__name__} ({time.time() - t:.1f} s)", flush=True)
    log = subprocess.run([BIN, "--logs"], capture_output=True, text=True, timeout=60).stdout
    assert "trap" not in log, log[-2000:]


main()
