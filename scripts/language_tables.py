#!/usr/bin/env python3
"""Makes lib/language/tables.blood from the sources of the Rust crate whatlang.

Usage: scripts/language_tables.py <folder of the crate> <classify_impl.rs of the Rust service>"""
import re, sys
from pathlib import Path

crate, service = Path(sys.argv[1]) / "src", Path(sys.argv[2]).read_text()
codes = re.findall(r'Lang::(\w+) => "(\w+)"', service)
number = {lang: i for i, (lang, _) in enumerate(codes)}
unescape = lambda c: eval("'" + re.sub(r"\\u\{(\w+)\}", lambda m: "\\U" + m[1].zfill(8), c) + "'")

out = ["/// Made by scripts/language_tables.py from the Rust library `whatlang`. Do not change it by hand.", "namespace language", ""]


def table(name, kind, values, about):
    lines, line = [], "   "
    for v in values:
        s = f'"{v}"' if kind == "str" else str(v)
        if len(line) + len(s) > 148:
            lines.append(line)
            line = "   "
        line += f" {s},"
    lines.append(line)
    out.extend([f"/// {about}", f"priv const {name}: [{kind}; {len(values)}] = [", *lines, "]", ""])


table("CODES", "str", [c for _, c in codes], "The languages, by their two letters. Elsewhere a language is its place in this list.")

profiles = (crate / "trigrams/profiles.rs").read_text()
mapping = (crate / "scripts/lang_mapping.rs").read_text()
alphabets = {s: (crate / f"alphabets/{s.lower()}.rs").read_text() for s in ("LATIN", "CYRILLIC")}
for script in ("LATIN", "CYRILLIC", "ARABIC", "DEVANAGARI", "HEBREW"):
    part = profiles.split(f"pub static {script}_LANGS")[1].split("pub static")[0]
    langs, grams = [], []
    for piece in part.split("Lang::")[1:]:
        langs.append(number[re.match(r"\w+", piece)[0]])
        found = re.findall(r"Trigram\('((?:\\.[^']*|[^'\\]))', '((?:\\.[^']*|[^'\\]))', '((?:\\.[^']*|[^'\\]))'\)", piece)
        assert len(found) == piece.count("Trigram(") == 300, (script, len(found), piece.count("Trigram("))
        for t in found:
            a, b, c = (ord(unescape(x)) for x in t)
            grams.append(a << 42 | b << 21 | c)
    table(f"{script}_PROFILES", "u32", langs, "The languages of the profiles, in their order.")
    table(f"{script}_GRAMS", "u64", grams, "For each of them its 300 most used groups of three letters, 21 bits a letter.")
    order = [number[x] for x in re.findall(r"Lang::(\w+)", re.search(rf"const {script}_LANGS[^=]*=\s*\[(.*?)\]", mapping, re.S)[1])]
    assert sorted(order) == sorted(langs)
    table(f"{script}_LANGS", "u32", order, "The languages of the script, in the order in which equal ones come out.")
    if script in alphabets:
        text = alphabets[script]
        letters = dict(re.findall(r'const (\w{3}): &str =\s*"([^"]*)"', text))
        who = {}
        for lang, name in re.findall(r"\(Lang::(\w+), (\w+)\)", text):
            assert len(set(letters[name])) == len(letters[name]), name
            for c in letters[name]:
                who[ord(c)] = who.get(ord(c), 0) | 1 << order.index(number[lang])
        table(f"{script}_LETTERS", "u32", sorted(who), "The letters of all alphabets.")
        table(f"{script}_WHO", "u64", [who[c] for c in sorted(who)], "Which languages use the letter: a bit for each place in the list above.")

names = re.findall(r"\(Script::(\w+), chars::is_(\w+), 0\)", (crate / "scripts/detect.rs").read_text())
chars = (crate / "scripts/chars.rs").read_text()
one = {}
for left, lang in re.findall(r"((?:Script::\w+[ |]*)+) => One\(Lang::(\w+)\)", (crate / "scripts/grouping.rs").read_text()):
    for s in re.findall(r"Script::(\w+)", left):
        one[s] = number[lang]
first, last, which = [], [], []
for i, (_, f) in enumerate(names):
    body = re.search(rf"fn is_{f}\(ch: char\) -> bool \{{(.*?)\n\}}", chars, re.S)[1]
    if f == "latin":
        # Two letters are also Cyrillic; the code looks at those itself.
        body = body.replace(r"'\u{1D00}'..='\u{1D7F}'", r"'\u{1D00}'..='\u{1D2A}' | '\u{1D2C}'..='\u{1D77}' | '\u{1D79}'..='\u{1D7F}'")
    for a, b in re.findall(r"('[^']+')(?:\.\.=('[^']+'))?", body):
        a, b = (ord(unescape(x[1:-1])) for x in (a, b or a))
        first.append(a), last.append(b), which.append(i)
order = sorted(range(len(first)), key=first.__getitem__)
for x, y in zip(order, order[1:]):
    assert last[x] < first[y], "two scripts share a letter"
out += [f"priv const {n.upper()}: u64 = {i}" for i, (n, _) in enumerate(names) if n not in one or n in ("Hiragana", "Katakana")] + [""]
table("ONLY", "u32", [one.get(n, 999) for n, _ in names], "The language of a script that only one language has, by the number of the script. 999: more have it.")
table("SCRIPT_FROM", "u32", [first[i] for i in order], "The first letter of each run of letters of one script.")
table("SCRIPT_TO", "u32", [last[i] for i in order], "The last one.")
table("SCRIPT", "u32", [which[i] for i in order], "The number of the script.")
Path(__file__).parent.parent.joinpath("lib/language/tables.blood").write_text("\n".join(out).rstrip() + "\n")
