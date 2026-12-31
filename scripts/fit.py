"""The numbers of the polynomials in lib/tensor/curves.blood: erf and exp for 8 floats at a time.

Fits them (Chebyshev nodes, weighted least squares), rounds to f32 and prints the largest error in f32 arithmetic.
    target/py/bin/python scripts/fit.py
"""
import math
import numpy as np

F = np.float32


def nodes(a, b, n=4000):
    k = np.arange(n)
    return (a + b) / 2 + (b - a) / 2 * np.cos((2 * k + 1) * np.pi / (2 * n))


def horner(c, x):
    y = np.full_like(x, F(c[0]))
    for v in c[1:]:
        y = y * x + F(v)
    return y


def show(name, c):
    print(name, "[" + ", ".join(repr(float(F(v))) for v in c) + "]")


# exp(r) for |r| <= ln2/2
r = nodes(-math.log(2) / 2 * 1.01, math.log(2) / 2 * 1.01)
deg = 6
A = np.stack([r ** (i + 2) for i in range(deg - 1)], 1)
c = np.linalg.lstsq(A / np.exp(r)[:, None], (np.exp(r) - 1 - r) / np.exp(r), rcond=None)[0]
ce = list(c[::-1]) + [1, 1]
show("EXP", ce)


def exp32(x):
    x = np.clip(x, F(-87.3), F(88.0))
    n = np.rint(x * F(1.4426950408889634)).astype(np.float32)
    r = x - n * F(0.693359375) - n * F(-2.12194440e-4)
    return np.ldexp(horner(ce, r), n.astype(np.int32)).astype(np.float32)


x = np.linspace(-80, 80, 2000001).astype(np.float32)
print("exp: relative error", np.max(np.abs(exp32(x) / np.exp(x.astype(np.float64)) - 1)))

erf = np.vectorize(math.erf)
erfc = np.vectorize(math.erfc)
# erf(x) = x + x * p(x*x) below 1
CUT = 1.0
x = nodes(0.0, CUT)
s = x * x
A = np.stack([s ** i for i in range(8)], 1)
w = 1 / np.maximum(erf(x), 1e-9)
ys = erf(x) / np.maximum(x, 1e-12) - 1
c = np.linalg.lstsq(A, ys, rcond=None)[0]
cs = c[::-1]
show("ERF_SMALL", cs)
# erf(x) = 1 - exp(q(x)) from 1 to 4
x = nodes(CUT, 4.0)
A = np.stack([x ** i for i in range(9)], 1)
t = np.log(erfc(x))
w = erfc(x)
c = np.linalg.lstsq(A * w[:, None], t * w, rcond=None)[0]
cl = c[::-1]
show("ERF_LARGE", cl)


def erf32(x):
    a = np.minimum(np.abs(x), F(4.0))
    small = a + a * horner(cs, a * a)
    large = F(1) - exp32(horner(cl, a))
    return np.copysign(np.where(a < F(CUT), small, large), x)


x = np.linspace(-6, 6, 1200001).astype(np.float32)
print("erf: absolute error", np.max(np.abs(erf32(x) - erf(x.astype(np.float64)))))
