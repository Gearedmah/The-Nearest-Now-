"""Balanced-ternary words.

A trit is -1, 0 or +1. A word is a tuple of trits, least significant first,
so word[i] is the 3**i place. The value of a word of width w lies in
[-(3**w - 1)/2, +(3**w - 1)/2]; the range is symmetric, so negation never
overflows.

Written as text, a word is most significant trit first, with '-', '0', '+'.
"""

from __future__ import annotations

WIDTH = 18  # Setun's word: 18 trits
TRITS = (-1, 0, 1)
_CHAR = {-1: "-", 0: "0", 1: "+"}
_TRIT = {"-": -1, "0": 0, "+": 1}


def max_value(width: int = WIDTH) -> int:
    return (3**width - 1) // 2


def check_word(word, width: int | None = None) -> None:
    if not isinstance(word, tuple):
        raise TypeError("a word is a tuple of trits")
    if width is not None and len(word) != width:
        raise ValueError(f"word has {len(word)} trits, expected {width}")
    for t in word:
        if t not in TRITS or isinstance(t, bool):
            raise ValueError(f"not a trit: {t!r}")


def to_trits(n: int, width: int = WIDTH) -> tuple:
    if not isinstance(n, int) or isinstance(n, bool):
        raise TypeError("value must be an int")
    m = max_value(width)
    if not -m <= n <= m:
        raise OverflowError(f"{n} does not fit in {width} balanced trits (max {m})")
    out = []
    for _ in range(width):
        r = n % 3  # 0, 1 or 2
        if r == 2:
            r = -1
        out.append(r)
        n = (n - r) // 3
    return tuple(out)


def from_trits(word) -> int:
    total = 0
    for t in reversed(word):
        total = total * 3 + t
    return total


def zero(width: int = WIDTH) -> tuple:
    return (0,) * width


def neg(word) -> tuple:
    """Negate by swapping every + and -."""
    return tuple(-t for t in word)


def sign(word) -> int:
    """The sign of a balanced-ternary number is the sign of its leading nonzero trit."""
    for t in reversed(word):
        if t:
            return t
    return 0


def _full_add(a: int, b: int, c: int) -> tuple[int, int]:
    """Add three trits: returns (digit, carry), digit and carry both trits."""
    s = a + b + c  # -3 .. 3
    if s > 1:
        return s - 3, 1
    if s < -1:
        return s + 3, -1
    return s, 0


def add(a, b) -> tuple[tuple, int]:
    """Trit-by-trit addition. Returns (word, carry_out).

    value(word) + carry_out * 3**width == value(a) + value(b), and the word
    is the wrapped sum. carry_out is 0 exactly when the sum fits.
    """
    if len(a) != len(b):
        raise ValueError("words differ in width")
    carry = 0
    out = []
    for x, y in zip(a, b):
        d, carry = _full_add(x, y, carry)
        out.append(d)
    return tuple(out), carry


def sub(a, b) -> tuple[tuple, int]:
    return add(a, neg(b))


def mul(a, b) -> tuple[tuple, tuple]:
    """Shift-and-add multiplication. Returns (low, high), each of the input width.

    value(low) + value(high) * 3**width == value(a) * value(b).
    The product fits in the input width exactly when high is all zero.
    In balanced ternary each multiplier trit adds, subtracts or skips.
    """
    if len(a) != len(b):
        raise ValueError("words differ in width")
    w = len(a)
    acc = zero(2 * w)
    wide_a = tuple(a) + zero(w)
    for i, t in enumerate(b):
        if t == 0:
            continue
        shifted = zero(i) + wide_a[: 2 * w - i]
        acc, carry = add(acc, shifted if t == 1 else neg(shifted))
        if carry:  # cannot happen: |a*b| <= max_value(w)**2 < max_value(2w)
            raise ArithmeticError("double-width accumulator overflowed")
    return acc[:w], acc[w:]


def to_str(word) -> str:
    return "".join(_CHAR[t] for t in reversed(word))


def from_str(text: str) -> tuple:
    try:
        return tuple(_TRIT[ch] for ch in reversed(text))
    except KeyError as exc:
        raise ValueError(f"not a trit character: {exc.args[0]!r}") from None
