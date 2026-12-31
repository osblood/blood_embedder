"""A container with a small Hero in it: hero_router and one of the two embedders, with the models of this machine."""
import os, pathlib, subprocess

REPO = pathlib.Path(__file__).resolve().parent.parent
BIN = pathlib.Path(os.environ.get("PATH_BIN", pathlib.Path.home() / "hero/bin"))
MODELS = pathlib.Path(os.environ.get("PATH_VAR", pathlib.Path.home() / "hero/var")) / "blood_embedder/models"
# Built with: lab_rust build . --release --package hero_provider_embedder_server, in the repo hero_provider_embedder.
RUST = pathlib.Path(os.environ.get("RUST_EMBEDDER", pathlib.Path.home() / "hero/build/target/linux-x86_64/release/hero_provider_embedder"))
# libonnxruntime.so 1.25.0 of the NuGet package microsoft.ml.onnxruntime: what the Rust service installs for itself.
ORT = REPO / "target/ort/libonnxruntime.so"
IMAGE = "localhost/test_blood_proxy_python:1"
SERVERS = {
    "rust": ("hero_provider_embedder", "hero_provider_embedder", "/root/hero/var/embedder/models"),
    "blood": ("blood_embedder", "hembed", "/root/hero/var/blood_embedder/models"),
}


class Box:
    def __init__(self, who, name, extra=(), models=MODELS):
        self.who, self.name = who, f"test_blood_embedder_{name}_{who}"
        self.service, self.program, there = SERVERS[who]
        self.sockets = "/root/hero/var/sockets/local"
        self.folder = REPO / "target" / name / who
        self.end()
        self.folder.mkdir(parents=True, exist_ok=True)
        for f in [BIN / "hero_router"] + ([RUST, ORT] if who == "rust" else [REPO / "target/hembed"]) + list(extra):
            subprocess.run(["cp", str(f), str(self.folder / f.name)], check=True)
        # What is written in the folder of the models stays in the container.
        subprocess.run(["podman", "run", "-d", "--rm", "--init", "--name", self.name, "--network", "none", "--memory", "12g", "-v", f"{self.folder}:/opt/box:ro",
                        "-v", f"{models}:{there}:O", "--entrypoint", "sleep", IMAGE, "3600"], check=True, capture_output=True)

    def sh(self, script, ok=True, timeout=120):
        r = subprocess.run(["podman", "exec", self.name, "bash", "-c", "export HOME=/root PATH=/opt/box:$PATH; cd; " + script], capture_output=True, text=True, timeout=timeout)
        if ok and r.returncode:
            raise SystemExit(f"{self.who}: {script[:300]}\n{r.stdout[-2000:]}{r.stderr[-2000:]}")
        return r.stdout

    def start(self, on="0-7", router_on="0-15"):
        self.sh(f"taskset -c {router_on} setsid hero_router --server > router.log 2>&1 < /dev/null & for i in $(seq 200); do test -S {self.sockets}/hero_router/rpc.sock && exit 0; sleep 0.05; done; cat ~/router.log; exit 1")
        if self.who == "rust":
            self.sh("mkdir -p /usr/local/onnxruntime/lib && cp /opt/box/libonnxruntime.so /usr/local/onnxruntime/lib/")
        self.sh(f"taskset -c {on} setsid {self.program} --server > server.log 2>&1 < /dev/null & for i in $(seq 1200); do test -S {self.sockets}/{self.service}/rpc_bin.sock && exit 0; sleep 0.05; done; cat ~/server.log; exit 1")
        self.pid = self.sh(f"pgrep -o -f '^{self.program} --server'").strip()

    def end(self):
        subprocess.run(["podman", "rm", "-f", "-t", "0", self.name], capture_output=True)
