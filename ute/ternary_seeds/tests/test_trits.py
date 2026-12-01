import itertools
import random

import pytest

import trits as T

W = 4
WORDS = [tuple(w) for w in itertools.product(T.TRITS, repeat=W)]  # all 81 four-trit words
RNG = random.Random(20261201)
M18 = T.max_value(18)


def test_widths():
    assert T.max_value(4) == 40
    assert T.max_value(18) == 193710244
    assert len(WORDS) == 81


def test_round_trip_every_small_word():
    values = sorted(T.from_trits(w) for w in WORDS)
    assert values == list(range(-40, 41))  # each value exactly once
    for w in WORDS:
        assert T.to_trits(T.from_trits(w), W) == w
        assert T.from_str(T.to_str(w)) == w


@pytest.mark.parametrize("n", [0, 1, -1, M18, -M18] + [RNG.randint(-M18, M18) for _ in range(500)])
def test_round_trip_18(n):
    w = T.to_trits(n)
    assert len(w) == 18 and T.from_trits(w) == n


@pytest.mark.parametrize("n", [M18 + 1, -M18 - 1, 10**12])
def test_too_big_refused(n):
    with pytest.raises(OverflowError):
        T.to_trits(n)


def test_text_form():
    assert T.to_str(T.to_trits(2)) == "0" * 16 + "+-"
    assert T.to_str(T.to_trits(-4)) == "0" * 16 + "--"
    with pytest.raises(ValueError):
        T.from_str("0+x")


def test_negation_swaps_and_never_overflows():
    for w in WORDS:
        assert T.from_trits(T.neg(w)) == -T.from_trits(w)
        assert T.neg(T.neg(w)) == w
    assert T.from_trits(T.neg(T.to_trits(M18))) == -M18


def test_sign_is_leading_nonzero_trit():
    for w in WORDS:
        v = T.from_trits(w)
        assert T.sign(w) == (v > 0) - (v < 0)


def test_add_every_pair():
    for a, b in itertools.product(WORDS, WORDS):
        s, carry = T.add(a, b)
        va, vb = T.from_trits(a), T.from_trits(b)
        assert carry in (-1, 0, 1)
        assert T.from_trits(s) + carry * 3**W == va + vb
        assert (carry == 0) == (-40 <= va + vb <= 40)


def test_sub_every_pair():
    for a, b in itertools.product(WORDS, WORDS):
        d, carry = T.sub(a, b)
        assert T.from_trits(d) + carry * 3**W == T.from_trits(a) - T.from_trits(b)


def test_mul_every_pair():
    for a, b in itertools.product(WORDS, WORDS):
        lo, hi = T.mul(a, b)
        va, vb = T.from_trits(a), T.from_trits(b)
        assert T.from_trits(lo) + T.from_trits(hi) * 3**W == va * vb
        assert (not any(hi)) == (-40 <= va * vb <= 40)


def test_add_mul_18_random_and_edges():
    pairs = [(M18, 1), (-M18, -1), (M18, -M18), (M18, M18), (-M18, M18)]
    pairs += [(RNG.randint(-M18, M18), RNG.randint(-M18, M18)) for _ in range(300)]
    for x, y in pairs:
        a, b = T.to_trits(x), T.to_trits(y)
        s, c = T.add(a, b)
        assert T.from_trits(s) + c * 3**18 == x + y
        lo, hi = T.mul(a, b)
        assert T.from_trits(lo) + T.from_trits(hi) * 3**18 == x * y


def test_bad_words_refused():
    with pytest.raises(ValueError):
        T.check_word((0, 2, 0))
    with pytest.raises(ValueError):
        T.check_word((0, 0), 3)
    with pytest.raises(TypeError):
        T.check_word([0, 0])
    with pytest.raises(ValueError):
        T.add((0,), (0, 0))
