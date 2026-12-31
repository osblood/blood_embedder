#!/usr/bin/env python3
"""hero_provider_embedder (Rust, with ONNX Runtime) beside blood_embedder: each in a container with hero_router, all on
the processors 0-7: the Rust server makes a thread for each of the 8 cores, and is much slower when it gets fewer. The same calls, one after the other in the order Rust, Blood, Blood,
Rust, and that twice: the middle of four rounds counts. Writes target/performance.json."""
import json, os, statistics, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "compatibility_test"))
from box import Box, REPO, RUST

SERVER, OTHERS, SECONDS = "0-7", "0-7", 3
E = lambda texts, sentences, level=6: {"kind": "embed", "texts": texts, "sentences": sentences, "level": level}
CASES = [
    ("A question, level 6", E(1, 1), 1), ("A question, level 6", E(1, 1), 8), ("A question, level 6", E(1, 1), 32),
    ("32 passages, level 6", E(32, 6), 1), ("32 passages, level 6", E(32, 6), 8),
    ("32 passages, level 1", E(32, 6, 1), 1), ("32 passages, level 2", E(32, 6, 2), 1), ("32 passages, level 3", E(32, 6, 3), 1),
    ("32 passages, level 4", E(32, 6, 4), 1), ("32 passages, level 5", E(32, 6, 5), 1), ("A question, level 5", E(1, 1, 5), 1),
    ("A text of about 3,000 tokens, long", {"kind": "long", "sentences": 200}, 1),
    ("Rank 20 passages", {"kind": "rerank"}, 1), ("Names and private data", {"kind": "entities"}, 1),
    ("Keywords", {"kind": "keywords"}, 1), ("Classify, 4 labels", {"kind": "classify"}, 1),
]


class Run(Box):
    def __init__(self, who):
        super().__init__(who, "performance", [HERE / "worker.py", REPO / "compatibility_test/texts.py"])

    def used(self):
        """Processor time in ms, and memory in MB, of the server and the processes that it started."""
        out = self.sh(f"for p in $(pgrep -f '^(/opt/box/)?{self.program} '); do sed 's/.*) //' /proc/$p/stat | cut -d' ' -f12,13; grep -E '^(Rss|Private_Dirty):' /proc/$p/smaps_rollup | awk '{{print $2}}' | tr '\\n' ' '; echo; done").split()
        n = [list(map(int, out[i:i + 4])) for i in range(0, len(out), 4)]
        return sum(a + b for a, b, _, _ in n) * 10, {"resident_mb": round(sum(r for _, _, r, _ in n) / 1024), "own_mb": round(sum(d for _, _, _, d in n) / 1024)}

    def begin(self):
        self.start(on=SERVER, router_on=OTHERS)
        self.memory = {"started": self.used()[1]}

    def case(self, case, callers, seconds=SECONDS):
        before = self.used()[0]
        r = json.loads(self.sh(f"taskset -c {OTHERS} python3 /opt/box/worker.py {self.service} '{json.dumps(case)}' {callers} {seconds}"))
        r["cpu_ms"] = (self.used()[0] - before) / r["calls"]
        if r["wrong"]: print("    WRONG", self.who, case, r["wrong"], r["sample"])
        return r


def main():
    began, boxes, cases = os.getloadavg()[0], {}, {}
    try:
        boxes = {w: Run(w) for w in ("rust", "blood")}
        for b in boxes.values():
            b.begin()
            for name, case, callers in CASES:  # opens the model
                t = time.time()
                b.case(case, callers, 0.1)
                if callers == 1: b.memory["after " + name] = b.used()[1]
            print(b.who, json.dumps(b.memory), flush=True)
        for who in ("rust", "blood", "blood", "rust") * 2:
            for name, case, callers in CASES: cases.setdefault(f"{name} ×{callers}", {}).setdefault(who, []).append(boxes[who].case(case, callers))
        for b in boxes.values(): b.memory["at the end"] = b.used()[1]
    finally:
        for b in boxes.values(): b.end()
    out = {"cases": cases, "memory": {w: b.memory for w, b in boxes.items()}, "load_of_the_machine": [round(began, 1), round(os.getloadavg()[0], 1)],
           "program_mb": {"rust": round(RUST.stat().st_size / 1e6, 1), "blood": round((REPO / "target/hembed").stat().st_size / 1e6, 1)}}
    (REPO / "target/performance.json").write_text(json.dumps(out, indent=1))
    middle = lambda rows, k: statistics.median(r[k] for r in rows)
    print("| Case × callers | a second: Rust | Blood | | p50 ms: Rust | Blood | p99 ms: Rust | Blood | CPU ms: Rust | Blood |\n|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|")
    for name, by in cases.items():
        n = {w: middle(by[w], "per_second") for w in boxes}
        print(f"| {name} | {n['rust']:,.1f} | {n['blood']:,.1f} | {n['blood'] / n['rust']:.1f}× | " + " | ".join(f"{middle(by[w], k):.1f}" for k in ("p50_ms", "p99_ms", "cpu_ms") for w in boxes) + " |")
    print(json.dumps({k: v for k, v in out.items() if k != "cases"}, indent=1))


if __name__ == "__main__": main()
