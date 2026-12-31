"""Runs in a container: sends the calls of calls.json to hero_router, and prints for each the answer and the time it took as
a line of JSON. Usage: driver.py SERVICE FOLDER"""
import http.client, json, os, socket, sys, time

service, folder = sys.argv[1:3]
router = os.path.expanduser("~/hero/var/sockets/local/hero_router/rpc.sock")


class Unix(http.client.HTTPConnection):
    def __init__(self, path):
        super().__init__("x")
        self.path = path

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(300)
        self.sock.connect(self.path)


line = Unix(router)
web = service != "blood_embedder" and Unix(router.replace("hero_router/rpc.sock", f"{service}/rest.sock"))


def call(domain, method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
    line.request("POST", f"/local/{service}/api/{domain}/rpc", body, {"content-type": "application/json"})
    got = line.getresponse()
    text = got.read().decode()
    if got.status != 200:  # the router itself refuses what is too large
        line.close()
        return {"http": got.status}
    answer = json.loads(text)
    return answer["result"] if "result" in answer else {"error": [answer["error"]["code"], answer["error"]["message"]]}


def visit(what, ask):
    """One of the web addresses: `what` is `GET /v1/models`, `ask` has a body, as an object or as text, and headers."""
    verb, path = what.split(" ")
    body = ask.get("body")
    if service == "blood_embedder":  # no HTTP: the same request as a call
        said = b"" if body is None else (body if isinstance(body, str) else json.dumps(body)).encode()
        upload = None
        while len(said) > 200_000:  # in parts: as JSON a byte takes up to four
            upload = call("http", "http_upload", {"part": {"data": list(said[:200_000]), **({"upload": upload} if upload else {})}})
            said = said[200_000:]
            if len(said) <= 200_000:
                upload, said = call("http", "http_upload", {"part": {"upload": upload, "data": list(said)}}), b""
        r = call("http", "http_request", {"req": {**({"upload": upload} if upload else {}), "method": verb, "path": path, "headers": [{"name": "content-type", "value": "application/json"}], "body": list(said)}})
        text, more = bytes(r["body"]), r.get("more")
        while more:
            part = call("http", "http_read", {"req": {"more": more, "offset": len(text)}})
            text, more = text + bytes(part["data"]), None if part["last"] else more
        return {"status": r["status"], "body": json.loads(text)}
    web.request(verb, path, body if body is None or isinstance(body, str) else json.dumps(body), {"content-type": "application/json", **ask.get("headers", {})})
    got = web.getresponse()
    text = got.read().decode()
    try:
        return {"status": got.status, "body": json.loads(text)}
    except ValueError:
        return {"status": got.status, "text": text}


for i in range(600):
    ready = call("admin", "health", {})
    if ready.get("models_ready"):
        break
    time.sleep(0.1)
for domain, method, params in json.load(open(f"{folder}/calls.json")):
    begin = time.monotonic()
    answer = visit(method, params) if domain == "web" else call(domain, method, params)
    print(json.dumps([answer, time.monotonic() - begin]))
