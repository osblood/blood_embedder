"""The screens (happs2/embedder) on the service that runs here: every page opened, and each way of the playground used.
Needs hnav and blood_navigator.

    screens.py [FOLDER]     FOLDER: where pictures go
"""
import os, sys
from argparse import Namespace
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{HERE}/../blood_navigator/examples/test")
from screen import happ
from tour_test import Ui, views, visit

HNAV = os.path.expanduser("~/hero/bin/hnav")
HAPP = f"{HERE}/services/hero_provider_embedder/happs2/embedder"
PICTURES = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else ""


def way(name, answer, find):
    def go(s):
        if name != "Embed": s.click(rf'^(\w+)\s+\w[\w ]* "{name}"')
        s.click(r'^(\w+)\s+button "Run"')
        s.wait(r"model: bekko", find="model:")
        s.wait(answer, find=find)
    return name, go


USES = [way("Embed", r"384 dimensions", "dimensions"), way("Compare", r'text "similar"', "similar"), way("Classify", r"\d %", "%"), way("Keywords", r"\d %", "%")]


def use(one):
    name, how = one
    try:
        with Ui() as ui: happ(ui, HNAV, HAPP, "test_embedder_" + name.lower(), "playground", lambda s: (how(s), s.picture("used")), PICTURES)
    except Exception as e: return [f"{name}: {str(e)[:1500]}"]
    return []


def main():
    if PICTURES: os.makedirs(PICTURES, exist_ok=True)
    a = Namespace(hnav=HNAV, pictures=PICTURES)
    with ThreadPoolExecutor(3) as pool:
        seen = list(pool.map(lambda page: visit(HAPP, page, "", a), views(HAPP)))
    faults = [f"{page}: {f}" for _, page, fs in seen for f in fs] + sum(map(use, USES), [])
    for f in faults: print(f)
    print(f"{'FAILED' if faults else 'ok'}: {len(seen)} pages opened, {len(USES)} used, {len(faults)} faults")
    return 1 if faults else 0


if __name__ == "__main__": sys.exit(main())
