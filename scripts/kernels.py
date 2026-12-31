#!/usr/bin/env python3
"""Writes lib/tensor/kernels.blood: the inner loops of the product, one function for each shape.

The compiler keeps separate names in registers, and an array of registers not: that was 88 in place of 150 GFLOPS.
"""
import pathlib

SHAPES = [(6, 1), (4, 1), (3, 2), (2, 3), (1, 6), (1, 1)]
V = "std.simd.f32x8"
out = ["""/// Made by scripts/kernels.py. The inner loops of the product: `rows` x (`panels` * 16) numbers of the answer at once.
namespace tensor
"""]
for rows, panels in SHAPES:
    names = [f"s{r}_{h}" for r in range(rows) for h in range(panels * 2)]
    o = [f"""@inline(never)
@overflow(wrap)
priv fn kernel_{rows}x{panels}(k: u64, a: [f32], a0: u64, lda: u64, b: [f32], b0: u64, apart: u64, mut c: [f32], c0: u64, ldc: u64, more: bool) {{
    let z = {V}.splat(0.0)"""]
    for r in range(rows):
        row = [n for n in names if n.startswith(f"s{r}_")]
        o.append(f"    let ({', '.join(row)}) = ({', '.join(['z'] * len(row))})")
    for r in range(rows):
        o.append(f"    let r{r} = a[a0 + {r} * lda..a0 + {r} * lda + k]")
    for p in range(panels):
        o.append(f"    let p{p} = b[b0 + {p} * apart..b0 + {p} * apart + k * 16]")
    o.append("    for i in 0..k {")
    if rows > 1:
        for p in range(panels):
            o.append(f"        let x{2 * p} = {V}.load_slice(p{p}, i * 16)")
            o.append(f"        let x{2 * p + 1} = {V}.load_slice(p{p}, i * 16 + 8)")
    for r in range(rows):
        o.append(f"        let t{r} = {V}.splat(r{r}[i])")
        for h in range(panels * 2):
            x = f"x{h}" if rows > 1 else f"{V}.load_slice(p{h // 2}, i * 16{' + 8' if h % 2 else ''})"
            o.append(f"        s{r}_{h} = {V}.fma(t{r}, {x}, s{r}_{h})")
    o.append("    }")
    for r in range(rows):
        for p in range(panels):
            o.append(f"    put(s{r}_{2 * p}, s{r}_{2 * p + 1}, mut c, c0 + {r} * ldc + {p * 16}, more)")
    o.append("}\n")
    out.append("\n".join(o))
out.append("""@inline(always)
priv fn put(p: simd<f32, 8>, q: simd<f32, 8>, mut c: [f32], at: u64, more: bool) {
    let (p, q) = if more { (p + std.simd.f32x8.load_slice(c, at), q + std.simd.f32x8.load_slice(c, at + 8)) } else { (p, q) }
    std.simd.f32x8.store_slice(p, mut c, at)
    std.simd.f32x8.store_slice(q, mut c, at + 8)
}
""")

# ---- numbers of 8 bits
for rows, panels in [(6, 1), (3, 2), (2, 3), (1, 6), (1, 1)]:
    o = [f"""/// Two columns of `a` go together: each number of `a` holds both, 16 bits each. `k` counts such pairs.
@inline(never)
@overflow(wrap)
priv fn small_{rows}x{panels}(k: u64, a: [i32], a0: u64, lda: u64, b: [u8], b0: u64, apart: u64, by: [f32], col: u64, mut c: [f32], c0: u64, ldc: u64) {{
    let z = std.simd.i32x8.splat(0)"""]
    for r in range(rows):
        row = [f"s{r}_{h}" for h in range(panels * 2)]
        o.append(f"    let ({', '.join(row)}) = ({', '.join(['z'] * len(row))})")
    for r in range(rows):
        o.append(f"    let r{r} = a[a0 + {r} * lda..a0 + {r} * lda + k]")
    for p in range(panels):
        o.append(f"    let p{p} = b[b0 + {p} * apart..b0 + {p} * apart + k * 32]")
    o.append("    for i in 0..k {")
    for p in range(panels):
        o.append(f"        let x{2 * p} = std.simd.i16x16.widen_i8(std.simd.i8x16.load(p{p}, i * 32))")
        o.append(f"        let x{2 * p + 1} = std.simd.i16x16.widen_i8(std.simd.i8x16.load(p{p}, i * 32 + 16))")
    for r in range(rows):
        o.append(f"        let t{r} = pairs(r{r}[i])")
        for h in range(panels * 2):
            o.append(f"        s{r}_{h} = s{r}_{h} + std.simd.i16x16.madd(t{r}, x{h})")
    o.append("    }")
    for r in range(rows):
        for p in range(panels):
            o.append(f"    put_small(s{r}_{2 * p}, s{r}_{2 * p + 1}, by, col + {p * 16}, mut c, c0 + {r} * ldc + {p * 16})")
    o.append("}\n")
    out.append("\n".join(o))
out.append("""@inline(always)
priv fn pairs(x: i32) -> simd<i16, 16> {
    let room: [u8; 32] = std.simd.u8x32.to_array(std.simd.u8x32.splat(0))
    std.simd.i32x8.store(std.simd.i32x8.splat(x), mut room, 0)
    std.simd.i16x16.load(room, 0)
}

/// The sums times the factor of their column.
@inline(always)
priv fn put_small(p: simd<i32, 8>, q: simd<i32, 8>, by: [f32], col: u64, mut c: [f32], at: u64) {
    std.simd.f32x8.store_slice(std.simd.i32x8.to_f32(p) * std.simd.f32x8.load_slice(by, col), mut c, at)
    std.simd.f32x8.store_slice(std.simd.i32x8.to_f32(q) * std.simd.f32x8.load_slice(by, col + 8), mut c, at + 8)
}
""")
pathlib.Path(__file__).parent.parent.joinpath("lib/tensor/kernels.blood").write_text("\n".join(out))
