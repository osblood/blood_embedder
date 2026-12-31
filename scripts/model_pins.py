"""Writes lib/engine/pins.blood: the files of all models with their address, size and sha256, from config.rs of the Rust service.
    python3 scripts/model_pins.py
"""
import os, re
src = open(os.path.join(os.path.dirname(__file__), "get_models.py")).read().split("def get(")[0]
ns = {"__file__": __file__}
exec(src, ns)
rows = [r for r in ns["pinned"]() if not (r[2] == "model.onnx" and r[1].startswith("gte-"))]
out = "/// Made by scripts/model_pins.py from config.rs of hero_provider_embedder. Do not change it by hand.\nnamespace engine\n\n"
out += "/// A file of a model. Only a file with this size and sha256 is used.\npub struct Pin { pub folder: str, pub name: str, pub url: str, pub sha256: str, pub size: u64 }\n\npub fn pins() -> Vec<Pin> {\n    [\n"
for url, folder, name, sha, size in rows:
    out += f'        Pin {{ folder: "{folder}", name: "{name}", url: "{url}", sha256: "{sha}", size: {size} }},\n'
out += "    ]\n}\n"
open(os.path.join(os.path.dirname(__file__), "../lib/engine/pins.blood"), "w").write(out)
print(len(rows), "files", sum(r[4] for r in rows) // 1000000, "MB")
