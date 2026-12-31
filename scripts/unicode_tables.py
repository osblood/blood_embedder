"""Writes lib/tokens/tables.blood: what the library `tokenizers` thinks of each character.

The classes come from the library itself (the Python package of the same version as in Rust), asked for one character at a
time, so that a newer Unicode in std or in Python makes no difference. Only the combining classes are read from the source
of the crate that it uses.
    target/py/bin/python scripts/unicode_tables.py
"""
import glob
import os
import re
from tokenizers import Regex, normalizers as N, pre_tokenizers as P

SPACE, CONTROL, PUNCT, MARK, LETTER, NUMBER, BLANK = 1, 2, 4, 8, 16, 32, 64
chars = [c for c in range(0x110000) if not 0xD800 <= c <= 0xDFFF]
clean = N.BertNormalizer(clean_text=True, handle_chinese_chars=False, strip_accents=False, lowercase=False)
accents = N.BertNormalizer(clean_text=False, handle_chinese_chars=False, strip_accents=True, lowercase=False)
lower, nfd, nfc = N.Lowercase(), N.NFD(), N.NFC()
bert, white = P.BertPreTokenizer(), P.WhitespaceSplit()
regex = [(LETTER, P.Split(Regex(r"\p{L}"), "removed")), (NUMBER, P.Split(Regex(r"\p{N}"), "removed")), (BLANK, P.Split(Regex(r"\s"), "removed"))]

flags, lowered, apart = {}, {}, {}
for c in chars:
    ch = chr(c)
    f = 0
    if clean.normalize_str("a" + ch + "a") == "aa":
        f |= CONTROL
    if len(white.pre_tokenize_str("a" + ch + "a")) == 2:
        f |= SPACE
    if len(bert.pre_tokenize_str("a" + ch + "a")) == 3:
        f |= PUNCT
    d = nfd.normalize_str(ch)
    if d != ch and not 0xAC00 <= c <= 0xD7A3:
        apart[c] = [ord(x) for x in d]
    if d == ch and accents.normalize_str("a" + ch) == "a":
        f |= MARK
    for bit, r in regex:
        if not r.pre_tokenize_str(ch):
            f |= bit
    if f:
        flags[c] = f
    l = lower.normalize_str(ch)
    if l != ch:
        lowered[c] = [ord(x) for x in l]

src = open(glob.glob(os.path.expanduser("~/hero/rust/cargo/registry/src/*/unicode-normalization-alignments-0.1.12/src/tables.rs"))[0]).read()
part = src[src.index("CANONICAL_COMBINING_CLASS_KV"):]
part = part[:part.index("];")]
ccc = {v >> 8: v & 255 for v in (int(x, 16) for x in re.findall(r"0x[0-9a-fA-F]+", part[part.index("["):])) if v & 255}

together = {}
for c, d in apart.items():
    # The two-part form: a character that decomposes in two steps is put together from its first step.
    if nfc.normalize_str("".join(map(chr, d))) == chr(c) and len(d) > 1:
        first = nfc.normalize_str("".join(map(chr, d[:-1])))
        if len(first) == 1:
            together[(ord(first), d[-1])] = c

starts = []
last = None
for c in chars:
    v = (flags.get(c, 0), ccc.get(c, 0))
    if v != last:
        starts.append((c, *v))
        last = v


def table(name, kind, xs, doc):
    rows, line = [], "   "
    for x in xs:
        if len(line) + len(str(x)) > 150:
            rows.append(line)
            line = "   "
        line += f" {x},"
    rows.append(line)
    return f"/// {doc}\npriv const {name}: [{kind}; {len(xs)}] = [\n" + "\n".join(rows) + "\n]\n"


longest = max(len(v) for v in apart.values()), max(len(v) for v in lowered.values())
out = f"""/// Made by scripts/unicode_tables.py from the library `tokenizers`. Do not change it by hand.
namespace tokens

const SPACE: u32 = {SPACE}
const CONTROL: u32 = {CONTROL}
const PUNCT: u32 = {PUNCT}
const MARK: u32 = {MARK}
const LETTER: u32 = {LETTER}
const NUMBER: u32 = {NUMBER}
const BLANK: u32 = {BLANK}

"""
out += table("CLASS_FROM", "u32", [s[0] for s in starts], "Where each run of characters of the same class begins.") + "\n"
out += table("CLASS_IS", "u16", [s[1] | s[2] << 8 for s in starts], "The class of each run: the bits above, and from bit 8 the combining class.") + "\n"
out += table("APART", "u32", [x for c, d in sorted(apart.items()) for x in [c] + (d + [0] * 4)[:4]], "NFD: a character, and the at most four that it falls apart in.") + "\n"
out += table("TOGETHER", "u32", [x for (a, b), c in sorted(together.items()) for x in (a, b, c)], "NFC: two characters and the one that they make.") + "\n"
out += table("LOWER", "u32", [x for c, d in sorted(lowered.items()) for x in [c] + (d + [0] * 2)[:2]], "The small letter of a character, at most two.")
print("runs", len(starts), "apart", len(apart), "together", len(together), "lower", len(lowered), "longest", longest, "ccc", len(ccc))
assert longest[0] <= 4 and longest[1] <= 2
open(os.path.join(os.path.dirname(__file__), "../lib/tokens/tables.blood"), "w").write(out)
