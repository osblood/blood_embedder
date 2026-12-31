"""Runs in a container: sends the calls of calls.json to hero_router, and prints for each the answer and the time it took as
a line of JSON. Usage: driver.py SERVICE FOLDER"""
import http.client, json, os, socket, sys, time

service, folder = sys.argv[1:3]
router = os.path.expanduser("~/hero/var/sockets/local/hero_router/rpc.sock")


class Unix(http.client.HTTPConnection):
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(300)
        self.sock.connect(router)


line = Unix("x")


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


for i in range(600):
    ready = call("admin", "health", {})
    if ready.get("models_ready"):
        break
    time.sleep(0.1)
for domain, method, params in json.load(open(f"{folder}/calls.json")):
    begin = time.monotonic()
    answer = call(domain, method, params)
    print(json.dumps([answer, time.monotonic() - begin]))
