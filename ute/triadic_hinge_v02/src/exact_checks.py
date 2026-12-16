"""Exact checks in rational arithmetic (stand-in for v0.1's SymPy layer,
which cannot run in this session: ledger L-v2-001).

Each check evaluates an identity used in docs/derivations.md on many random
rational inputs with Python's Fraction type, so there is no rounding: the
identity either holds exactly or it does not. This checks identities on
samples; it does not prove them for all inputs (the proofs are by hand).
"""
from __future__ import annotations

import random
from fractions import Fraction as Fr

ONE3 = (Fr(1), Fr(1), Fr(1))
# rational unit vectors from Pythagorean quadruples (a^2 + b^2 + c^2 = d^2)
UNIT = [tuple(Fr(v, d) for v in t) for t, d in [((1, 2, 2), 3), ((2, 3, 6), 7), ((1, 4, 8), 9),
                                                   ((2, 6, 9), 11), ((4, 4, 7), 9), ((6, 6, 7), 11),
                                                   ((2, -1, 2), 3), ((-3, 2, 6), 7)]]
# rational (cos, sin) pairs from Pythagorean triples
CS = [(Fr(3, 5), Fr(4, 5)), (Fr(5, 13), Fr(12, 13)), (Fr(-8, 17), Fr(15, 17)), (Fr(7, 25), Fr(-24, 25))]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def scale(c, a):
    return tuple(c * x for x in a)


def matmul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def transpose(A):
    return [[A[j][i] for j in range(3)] for i in range(3)]


def det3(A):
    return (A[0][0] * (A[1][1] * A[2][2] - A[1][2] * A[2][1])
            - A[0][1] * (A[1][0] * A[2][2] - A[1][2] * A[2][0])
            + A[0][2] * (A[1][0] * A[2][1] - A[1][1] * A[2][0]))


def eye():
    return [[Fr(int(i == j)) for j in range(3)] for i in range(3)]


def rot(k, c, s):
    """Rodrigues matrix about unit axis k with cos c, sin s (exact)."""
    kx = [[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]
    return [[c * (i == j) + s * kx[i][j] + (1 - c) * k[i] * k[j] for j in range(3)] for i in range(3)]


def rvec(rng, lo=-9, hi=9):
    return tuple(Fr(rng.randint(lo, hi), rng.randint(1, 7)) for _ in range(3))


def run_all(n: int = 300, seed: int = 20261129) -> dict:
    rng = random.Random(seed)
    out = {}

    # E-1 rotation matrices are exactly orthogonal with determinant 1
    ok = True
    for k in UNIT:
        for c, s in CS:
            R = rot(k, c, s)
            ok &= matmul(transpose(R), R) == eye() and det3(R) == 1
    out["E-1 Rodrigues rotation exactly orthogonal, det 1"] = ok

    # E-2 any axis: x . (n x x) = 0  (energy conserved by every skew coupling)
    out["E-2 x.(n x x) = 0"] = all(dot(x, cross(nv, x)) == 0
                                   for x, nv in ((rvec(rng), rvec(rng)) for _ in range(n)))

    # E-3 (1,1,1).(n x x) = x.((1,1,1) x n); zero for every x iff n is parallel to (1,1,1)
    ok3 = all(dot(ONE3, cross(nv, x)) == dot(x, cross(ONE3, nv))
              for x, nv in ((rvec(rng), rvec(rng)) for _ in range(n)))
    par = all(dot(ONE3, cross(scale(Fr(rng.randint(-9, 9), 7), ONE3), rvec(rng))) == 0 for _ in range(n))
    tilt_breaks = any(dot(ONE3, cross(add(ONE3, (Fr(1), 0, 0)), x)) != 0 for x in (rvec(rng) for _ in range(20)))
    out["E-3 sum rate = x.((1,1,1) x n); zero for n || (1,1,1); nonzero once n tilts"] = ok3 and par and tilt_breaks

    # E-4 matrix determinant lemma: det(I + a g^T) = 1 + g.a
    ok = True
    for _ in range(n):
        a, g = rvec(rng), rvec(rng)
        A = [[Fr(int(i == j)) + a[i] * g[j] for j in range(3)] for i in range(3)]
        ok &= det3(A) == 1 + dot(g, a)
    out["E-4 det(I + a g^T) = 1 + g.a"] = ok

    # E-5 kicked shear keeps area: g.(e x y) = 0 with g = kappa (e - u y), |y| = 1, u = y.e
    ok = True
    for e in UNIT:
        for y in UNIT:
            kap = Fr(rng.randint(1, 60), rng.randint(1, 9))
            u = dot(y, e)
            g = scale(kap, add(e, scale(-u, y)))
            ok &= dot(g, cross(e, y)) == 0
            # and the full Jacobian R_e (I + (e x y) g^T) has determinant exactly 1
            for c, s in CS[:2]:
                Re = rot(e, c, s)
                Mx = [[Fr(int(i == j)) + cross(e, y)[i] * g[j] for j in range(3)] for i in range(3)]
                ok &= det3(matmul(Re, Mx)) == 1
    out["E-5 kicked-shear Jacobian has det 1 (area kept)"] = ok

    # E-6 rotations about one axis commute; about two different axes they need not
    k = UNIT[0]
    R1, R2 = rot(k, *CS[0]), rot(k, *CS[1])
    S1 = rot(UNIT[1], *CS[1])
    out["E-6 same-axis rotations commute; different axes do not"] = (
        matmul(R1, R2) == matmul(R2, R1) and matmul(R1, S1) != matmul(S1, R1))

    # E-7 geometric clock: partial sums, total, gap (q = 136/137 and 4/5)
    ok = True
    for q in (Fr(136, 137), Fr(4, 5), Fr(1, 2)):
        s, qn = Fr(0), Fr(1)
        for N in range(1, 400):
            s += qn
            qn *= q
            ok &= s == (1 - qn) / (1 - q) and 1 / (1 - q) - s == qn / (1 - q)
    out["E-7 geometric partial sums exact; total 1/(1-q) (= 137 at q = 136/137)"] = ok and 1 / (1 - Fr(136, 137)) == 137

    # E-8 floored law never drops below its floor; partial sums >= N f
    f, q = Fr(1, 4), Fr(99, 100)
    s, qn, ok = Fr(0), Fr(1), True
    for N in range(1, 300):
        t = f + (1 - f) * qn
        ok &= t >= f
        s += t
        ok &= s >= N * f
        qn *= q
    out["E-8 floored ticks >= f; sums >= N f (no Zeno point)"] = ok

    # E-9 v0.1 generator: skew, annihilates (1,1,1)
    Mv = [[0, -1, 1], [1, 0, -1], [-1, 1, 0]]
    out["E-9 v0.1 generator skew, M (1,1,1) = 0"] = (
        all(Mv[i][j] == -Mv[j][i] for i in range(3) for j in range(3))
        and all(sum(Mv[i][j] for j in range(3)) == 0 for i in range(3)))

    # E-10 O2s: rhs = w(1 + beta u)(1,1,1) x x keeps both invariants (rational unit x)
    ok = True
    for x in UNIT:
        for e in UNIT:
            beta, w = Fr(rng.randint(-9, 9), 10), Fr(rng.randint(1, 9), 3)
            f_ = scale(w * (1 + beta * dot(x, e)), cross(ONE3, x))
            ok &= dot(ONE3, f_) == 0 and dot(x, f_) == 0
    out["E-10 rate-modulated carrier keeps a+h+b and a^2+h^2+b^2"] = ok

    # E-11 O5m: x . ((w(1,1,1) + kappa m) x x) = 0 for any memory m
    out["E-11 memory feedback keeps |x|^2 for any memory"] = all(
        dot(x, cross(add(scale(Fr(1, 2), ONE3), scale(Fr(3, 2), m)), x)) == 0
        for x, m in ((rvec(rng), rvec(rng)) for _ in range(n)))

    # E-12 aligned observer: twist about (1,1,1)/sqrt3 depends on (x.n)/|x|, which the
    # carrier keeps; with rational unit n-like axis UNIT[4] standing in, the twist
    # and carrier commute exactly (same axis)
    n4 = UNIT[4]
    Rc, Rt = rot(n4, *CS[2]), rot(n4, *CS[3])
    out["E-12 twist about the carrier axis commutes with the carrier"] = matmul(Rc, Rt) == matmul(Rt, Rc)

    out["all_pass"] = all(v for k_, v in out.items())
    return out


if __name__ == "__main__":
    for k_, v in run_all().items():
        print(("PASS " if v else "FAIL ") + k_)
